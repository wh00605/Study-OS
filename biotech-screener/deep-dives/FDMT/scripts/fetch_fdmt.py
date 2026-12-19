"""Stage 0: download FDMT source documents into deep-dives/FDMT/.

Adapted from biotech-screener/scripts/fetch_deep_dive.py (AURA run, branch
claude/kind-shannon-0y9lgq). Self-contained so it runs on a branch that does not
carry the screener package. SEC User-Agent comes from SEC_USER_AGENT (never
printed or committed).

Usage: python -I scripts/fetch_fdmt.py
"""
import hashlib
import json
import os
import re
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
OUT = Path(__file__).resolve().parent.parent
CTGOV = "https://clinicaltrials.gov/api/v2"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{nodash}/"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{:010d}.json"
EXHIBIT_KEYWORDS = re.compile(r"licen[cs]e|warrant|sales agreement|underwriting|at[- ]the[- ]market|"
                              r"loan|security agreement|Hercules|Otsuka|collaboration|exchange agreement", re.I)
TEXT_EXT = (".htm", ".html", ".txt", ".xml", ".json")

CIK = 1650648
NCT = ["NCT06864988"]
TENQS = {
    "0001193125-26-458477": "latest 10-Q (Q3 2026, period 2026-09-30)",
    "0001193125-26-349173": "prior 2026 10-Q (Q2 2026) for quarterly burn",
    "0001193125-26-211939": "prior 2026 10-Q (Q1 2026) for quarterly burn",
}
TENK = ("0001193125-26-114075", "latest 10-K (FY2025)")
EIGHTK_AFTER = "2026-09-30"
EXTRA = {
    "0001193125-26-503294": "S-3 shelf filed 2026-12-18 (new shelf; check for ATM prospectus)",
    "0001193125-26-212323": "S-3 shelf filed 2026-05-07 (effective 2026-05-13); check for ATM prospectus",
    "0001193125-26-286880": "8-K 2026-06-29 (Items 1.01, 2.03): Hercules loan and security agreement",
    "0001193125-25-259302": "8-K 2025-10-31 (Item 1.01): Otsuka licence agreement",
    "0001193125-25-267934": "8-K 2025-11-06 (Items 2.02, 8.01): offering launch",
    "0001193125-25-269700": "424B5 2025-11-06: final prospectus supplement, Nov 2025 offering (pre-funded warrants)",
    "0001193125-25-272286": "8-K 2025-11-07 (Items 8.01, 9.01): Nov 2025 offering closing / underwriting agreement",
    "0001193125-26-022559": "8-K 2026-01-26 (Items 3.02, 9.01): unregistered sale (pre-funded warrant exchange)",
    "0000950170-24-135381": "8-K 2024-12-11 (Items 3.02, 9.01): unregistered sale (pre-funded warrant exchange)",
    "0001193125-24-157521": "8-K 2024-06-07 (Items 1.01, 9.01): 2024 offering / sales agreement",
    "0001193125-26-403424": "8-K 2026-09-28 (Item 8.01): last 8-K before the 10-Q period end",
    "0001193125-26-308409": "8-K 2026-07-20 (Item 8.01)",
    "0001193125-25-314167": "8-K 2025-12-10 (Item 8.01)",
}


class Client:
    def __init__(self, ua, min_interval):
        self.h = {"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}
        self.min_interval, self.last = min_interval, 0.0
        self.stats = {"network": 0, "retries": 0}

    def get(self, url):
        for attempt in range(6):
            wait = self.min_interval - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.monotonic()
            r = requests.get(url, headers=self.h, timeout=60)
            self.stats["network"] += 1
            if r.status_code == 200:
                return r
            if r.status_code in (403, 429, 500, 502, 503, 504) and attempt < 5:
                self.stats["retries"] += 1
                time.sleep(2 ** (attempt + 1))
                continue
            raise RuntimeError(f"HTTP {r.status_code} from {url}")


class Fetcher:
    def __init__(self):
        ua = os.environ.get("SEC_USER_AGENT", "").strip()
        if not re.search(r"\S+\s+\S+@\S+\.\S+", ua):
            sys.exit("SEC_USER_AGENT must be set to '<name> <email>'")
        self.sec = Client(ua, 0.2)
        self.ct = Client("biotech-screener (research script)", 1.0)
        self.manifest, self.seen = [], set()

    def save(self, rel, data, url, reason, acc="", form="", date=""):
        if url in self.seen and "clinicaltrials" not in url:
            return
        self.seen.add(url)
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        data = data.encode() if isinstance(data, str) else data
        p.write_bytes(data)
        self.manifest.append({"file": rel, "url": url, "reason": reason, "accession": acc, "form": form,
                              "filing_date": date, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})

    def ctgov(self):
        for nct in NCT:
            r = self.ct.get(f"{CTGOV}/studies/{nct}")
            ver = self.ct.get(f"{CTGOV}/version").json()
            body = {"retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "api_version": ver.get("apiVersion"), "api_data_timestamp": ver.get("dataTimestamp"),
                    "study": r.json()}
            self.save(f"ctgov/{nct}_full.json", json.dumps(body, indent=1), f"{CTGOV}/studies/{nct}",
                      "full study record, all fields")
            docs = (body["study"].get("documentSection", {}).get("largeDocumentModule", {}) or {}).get("largeDocs", [])
            self.save(f"ctgov/{nct}_study_documents.json", json.dumps(docs, indent=1), f"{CTGOV}/studies/{nct}",
                      f"documentSection.largeDocumentModule.largeDocs ({len(docs)} entries)")

    def filing(self, acc, reason, form, date, follow):
        base = ARCHIVE.format(cik=CIK, nodash=acc.replace("-", ""))
        idx = self.sec.get(base + "index.json").json()
        folder = f"sec/{date}_{form.replace('/', '-')}_{acc}"
        pages = []
        for item in idx["directory"]["item"]:
            name = item["name"]
            if not name.lower().endswith(TEXT_EXT) or name.startswith(acc) or (name.startswith("R") and name[1:2].isdigit()):
                continue
            if name.lower().endswith((".xml", ".json")) and "primary_doc" not in name:
                continue
            body = self.sec.get(base + name).content
            self.save(f"{folder}/{name}", body, base + name, reason, acc, form, date)
            pages.append((name, body))
        for name, body in pages:
            if follow and name.lower().endswith((".htm", ".html")):
                self.follow(body, base + name, acc)

    def follow(self, html, page_url, from_acc):
        soup = BeautifulSoup(html, "lxml")
        for a in soup.find_all("a", href=True):
            href = urljoin(page_url, a["href"])
            if "/Archives/edgar/data/" not in href or not href.lower().endswith((".htm", ".html", ".txt")):
                continue
            row = a.find_parent("tr")
            label = " ".join((row or a).get_text(" ").split())
            if not EXHIBIT_KEYWORDS.search(label) or href in self.seen:
                continue
            m = re.search(r"/data/\d+/(\d{18})/", href)
            acc = f"{m.group(1)[:10]}-{m.group(1)[10:12]}-{m.group(1)[12:]}" if m else ""
            try:
                body = self.sec.get(href).content
            except RuntimeError as e:
                print("skip", href, e)
                continue
            self.save(f"sec/referenced_exhibits/{acc}_{href.rsplit('/', 1)[1]}", body, href,
                      f"exhibit referenced from {from_acc}: {label[:200]}", acc)

    def edgar(self):
        url = SUBMISSIONS.format(CIK)
        sub = self.sec.get(url).json()
        self.save("sec/submissions.json", json.dumps(sub, indent=1), url, "EDGAR submissions record (filing index)")
        r = sub["filings"]["recent"]
        info = {a: (f, d) for f, d, a in zip(r["form"], r["filingDate"], r["accessionNumber"])}
        for acc, why in list(TENQS.items()) + [TENK]:
            f, d = info[acc]
            self.filing(acc, why, f, d, follow=True)
        for acc, why in EXTRA.items():
            f, d = info.get(acc, ("", ""))
            self.filing(acc, why, f, d, follow=f.startswith("8-K"))
        for f, d, a in zip(r["form"], r["filingDate"], r["accessionNumber"]):
            if f.startswith("8-K") and d > EIGHTK_AFTER and a not in EXTRA:
                self.filing(a, f"8-K filed after {EIGHTK_AFTER}", f, d, follow=True)

    def run(self):
        self.ctgov()
        self.edgar()
        self.manifest.sort(key=lambda m: m["file"])
        meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "notes": ["ClinicalTrials.gov record history: not available in the documented API v2; not fetched.",
                          "Study document files (PDFs) are not downloaded; metadata only."],
                "files": self.manifest, "http_stats": {"sec": self.sec.stats, "ctgov": self.ct.stats}}
        (OUT / "manifest.json").write_text(json.dumps(meta, indent=1))
        return meta


if __name__ == "__main__":
    m = Fetcher().run()
    for f in m["files"]:
        print(f"{f['bytes']:>9}  {f['file']}")
    print(len(m["files"]), "files;", m["http_stats"])
