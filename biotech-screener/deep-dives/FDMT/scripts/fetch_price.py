"""Stage 0: latest FDMT quote from Yahoo Finance via yfinance (same source the screener used
at Stage 3, user-approved 2026-12-19). Writes prices/FDMT_yfinance.json and appends it to
manifest.json with a sha256. as_of is the quote's own market time, not the run time."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import yfinance as yf

OUT = Path(__file__).resolve().parent.parent
t = yf.Ticker("FDMT")
info = t.info or {}
ts = info.get("regularMarketTime")
hist = t.history(period="1mo")
rec = {
    "source": "Yahoo Finance via yfinance " + yf.__version__,
    "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "quote_time_utc": datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None,
    "price": info.get("currentPrice") or info.get("regularMarketPrice"),
    "previous_close": info.get("previousClose"),
    "shares_outstanding_yahoo": info.get("sharesOutstanding"),
    "market_cap_yahoo": info.get("marketCap"),
    "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
    "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
    "currency": info.get("currency"),
    "screener_price_2026_12_18": 9.96,
    "daily_closes_last_month": {str(i.date()): round(float(r["Close"]), 4) for i, r in hist.iterrows()},
    "daily_volume_last_month": {str(i.date()): int(r["Volume"]) for i, r in hist.iterrows()},
}
rec["matches_screener_price"] = rec["price"] == rec["screener_price_2026_12_18"]
p = OUT / "prices" / "FDMT_yfinance.json"
p.parent.mkdir(exist_ok=True)
data = json.dumps(rec, indent=1).encode()
p.write_bytes(data)
m = json.loads((OUT / "manifest.json").read_text())
m["files"] = [f for f in m["files"] if f["file"] != "prices/FDMT_yfinance.json"]
m["files"].append({"file": "prices/FDMT_yfinance.json", "url": "https://finance.yahoo.com/quote/FDMT (yfinance Ticker.info, Ticker.history)",
                   "reason": "latest share price confirmation", "accession": "", "form": "", "filing_date": "",
                   "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
m["files"].sort(key=lambda f: f["file"])
(OUT / "manifest.json").write_text(json.dumps(m, indent=1))
print(json.dumps({k: rec[k] for k in ("quote_time_utc", "price", "previous_close", "matches_screener_price")}))
