"""User-approved price source (2026-12-19): Yahoo Finance via yfinance.

Based on the user's script. Changes: as_of_date is the quote's own market time
(regularMarketTime), not the run date; audit columns record quote time, currency
and quote type; blank fields are noted, never filled with a guess.
"""
import csv
from datetime import datetime, timezone
from pathlib import Path

import yfinance as yf

OUT = Path(__file__).resolve().parent.parent / "output" / "stage2"

with open(OUT / "price_request.csv", newline="") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    info = yf.Ticker(row["ticker"]).info or {}
    row["price"] = info.get("currentPrice") or info.get("regularMarketPrice") or ""
    row["shares_outstanding"] = info.get("sharesOutstanding") or ""
    row["share_unit"] = "ordinary"
    ts = info.get("regularMarketTime")
    qt = datetime.fromtimestamp(ts, timezone.utc) if ts else None
    row["as_of_date"] = qt.date().isoformat() if qt else ""
    row["quote_time_utc"] = qt.isoformat() if qt else ""
    row["currency"] = info.get("currency") or ""
    row["quote_type"] = info.get("quoteType") or ""
    row["retrieved_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    row["note"] = "; ".join(f"no {k}" for k in ("price", "shares_outstanding", "as_of_date") if not row[k])

with open(OUT / "price_request_filled.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

missing = [r["ticker"] for r in rows if r["note"]]
print(f"Wrote {len(rows)} rows to price_request_filled.csv; incomplete: {missing or 'none'}")
