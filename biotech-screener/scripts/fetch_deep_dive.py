"""Download source documents for one shortlisted name into deep-dives/<TICKER>/.

Usage: python scripts/fetch_deep_dive.py AURA

ClinicalTrials.gov: full study JSON from GET /api/v2/studies/{nctId} (all fields,
which include documentSection.largeDocumentModule, the study-document metadata).
The documented API v2 (OpenAPI spec 2.0.5) has no record-history endpoint, so
history is not fetched; the manifest says so.

SEC EDGAR (declared User-Agent, throttled, cached):
- the named 10-Q and the latest 10-K, with every exhibit filed in them;
- every 8-K filed after the given date, with its exhibits;
- named shelf / prospectus filings and offering 8-Ks, with their exhibits;
- exhibits incorporated by reference: links in the 10-K/10-Q/offering 8-K
  exhibit indexes whose row text matches EXHIBIT_KEYWORDS.
Every file is listed in manifest.json with URL, accession, reason, size, sha256.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from screener.http import Client  # noqa: E402
from screener.secenv import load_sec_user_agent  # noqa: E402

CTGOV = "https://clinicaltrials.gov/api/v2"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{nodash}/"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{:010d}.json"
EXHIBIT_KEYWORDS = re.compile(r"licen[cs]e|warrant|sales agreement|underwriting|at[- ]the[- ]market|"
                              r"supply agreement|collaboration|LI-COR|Rakuten|NIH|Inserm|CRADA", re.I)
TEXT_EXT = (".htm", ".html", ".txt", ".xml", ".json")

TARGETS = {
    "AURA": {
        "cik": 1501796,
        "nct": ["NCT06007690"],
        "tenq": "0001193125-26-452636",
        "eightk_after": "2026-09-30",
        "extra": {   # accession -> reason
            "0001193125-26-344699": "S-3 shelf filed 2026-08-11 (effective 2026-08-20); carries the 2026 Sales Agreement ATM prospectus",
            "0001193125-24-078268": "S-3 shelf filed 2024-03-27 (effective 2024-04-05); base for the May 2026 follow-on",
            "0001193125-26-202458": "424B5 preliminary prospectus supplement, May 2026 follow-on (pre-funded warrants)",
            "0001193125-26-204513": "424B5 final prospectus supplement, May 2026 follow-on (pre-funded warrants)",
            "0001193125-25-120252": "424B5 preliminary prospectus supplement, May 2025 follow-on (common and pre-funded warrants)",
            "0001193125-25-121280": "424B5 final prospectus supplement, May 2025 follow-on (common and pre-funded warrants)",
            "0001193125-26-204049": "8-K 2026-05-04 (Item 1.01): May 2026 offering agreement",
            "0001193125-26-206804": "8-K 2026-05-05 (Item 1.01): May 2026 offering",
        },
    },
}


class Fetcher:
    def __init__(self, ticker):
        self.cfg = TARGETS[ticker]
        self.out = ROOT / "deep-dives" / ticker
        self.client = Client("sec", load_sec_user_agent(), min_interval=0.2)
        self.ct = Client("ctgov", "biotech-screener (research script)", min_interval=1.0)
        self.manifest = []
        self.seen = set()

    def save(self, rel, body, url, reason, accession="", form="", date=""):
        if url in self.seen and not url.endswith("submissions.json") and "clinicaltrials" not in url:
            return
        self.seen.add(url)
        path = self.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = body.encode() if isinstance(body, str) else body
        path.write_bytes(data)
        self.manifest.append({"file": rel, "url": url, "reason": reason, "accession": accession, "form": form,
                              "filing_date": date, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})

    # ---- ClinicalTrials.gov
    def ctgov(self):
        for nct in self.cfg["nct"]:
            body, meta = self.ct.get_json(f"{CTGOV}/studies/{nct}", refresh=True)
            ver, _ = self.ct.get_json(f"{CTGOV}/version", refresh=True)
            body = {"retrieved_at": meta["retrieved_at"], "api_version": ver.get("apiVersion"),
                    "api_data_timestamp": ver.get("dataTimestamp"), "study": body}
            self.save(f"ctgov/{nct}_full.json", json.dumps(body, indent=1), f"{CTGOV}/studies/{nct}",
                      "full study record, all fields")
            docs = (body["study"].get("documentSection", {}).get("largeDocumentModule", {}) or {}).get("largeDocs", [])
            self.save(f"ctgov/{nct}_study_documents.json", json.dumps(docs, indent=1),
                      f"{CTGOV}/studies/{nct}", f"documentSection.largeDocumentModule.largeDocs ({len(docs)} entries)")

    # ---- EDGAR
    def filing(self, acc, reason, form="", date="", follow_links=False):
        cik = self.cfg["cik"]
        base = ARCHIVE.format(cik=cik, nodash=acc.replace("-", ""))
        idx, _ = self.client.get_json(base + "index.json")
        folder = f"sec/{date}_{form.replace('/', '-')}_{acc}" if form else f"sec/{acc}"
        pages = []
        for item in idx["directory"]["item"]:
            name = item["name"]
            if not name.lower().endswith(TEXT_EXT) or name.startswith(acc) or name.startswith("R") and name[1:2].isdigit():
                continue
            if name.lower().endswith((".xml", ".json")) and "primary_doc" not in name:
                continue
            body, _ = self.client.get_text(base + name)
            self.save(f"{folder}/{name}", body, base + name, reason, acc, form, date)
            pages.append((name, body))
        for name, body in pages:      # own files first, so referenced copies dedupe against them
            if follow_links and name.lower().endswith((".htm", ".html")):
                self.follow(body, base + name, acc)

    def follow(self, html, page_url, from_acc):
        soup = BeautifulSoup(html, "lxml")
        for a in soup.find_all("a", href=True):
            href = urljoin(page_url, a["href"])
            if "/Archives/edgar/data/" not in href or not href.lower().endswith((".htm", ".html", ".txt")):
                continue
            row = a.find_parent("tr")
            label = " ".join((row or a).get_text(" ").split())
            if not EXHIBIT_KEYWORDS.search(label):
                continue
            m = re.search(r"/data/\d+/(\d{18})/", href)
            acc = f"{m.group(1)[:10]}-{m.group(1)[10:12]}-{m.group(1)[12:]}" if m else ""
            body, _ = self.client.get_text(href)
            self.save(f"sec/referenced_exhibits/{acc}_{href.rsplit('/', 1)[1]}", body, href,
                      f"exhibit referenced from {from_acc}: {label[:200]}", acc)

    def edgar(self):
        sub, _ = self.client.get_json(SUBMISSIONS.format(self.cfg["cik"]), refresh=True)
        self.save("sec/submissions.json", json.dumps(sub, indent=1), SUBMISSIONS.format(self.cfg["cik"]),
                  "EDGAR submissions record (filing index)")
        r = sub["filings"]["recent"]
        rows = list(zip(r["form"], r["filingDate"], r["accessionNumber"]))
        info = {a: (f, d) for f, d, a in rows}
        tenk = next(a for f, d, a in rows if f == "10-K")
        for acc, why in self.cfg["extra"].items():
            f, d = info.get(acc, ("", ""))
            self.filing(acc, why, f, d, follow_links=f.startswith("8-K"))
        for acc, why in ((self.cfg["tenq"], "latest 10-Q"), (tenk, "latest 10-K")):
            f, d = info[acc]
            self.filing(acc, why, f, d, follow_links=True)
        for f, d, a in rows:
            if f.startswith("8-K") and d > self.cfg["eightk_after"]:
                self.filing(a, f"8-K filed after {self.cfg['eightk_after']}", f, d)

    def run(self):
        self.ctgov()
        self.edgar()
        self.manifest.sort(key=lambda m: m["file"])
        meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "notes": ["ClinicalTrials.gov record history: not available in the documented API v2 "
                          "(no history endpoint in the OpenAPI spec); not fetched.",
                          "Study document files themselves (PDFs) are not downloaded; metadata only."],
                "files": self.manifest, "http_stats": {"sec": self.client.stats, "ctgov": self.ct.stats}}
        (self.out / "manifest.json").write_text(json.dumps(meta, indent=1))
        return meta


if __name__ == "__main__":
    m = Fetcher(sys.argv[1] if len(sys.argv) > 1 else "AURA").run()
    for f in m["files"]:
        print(f"{f['bytes']:>9}  {f['file']}")
    print(len(m["files"]), "files;", m["http_stats"])
