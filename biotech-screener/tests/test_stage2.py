from datetime import date

import pytest

from screener import stage2 as s2

TODAY = date(2026, 12, 19)

# Synthetic SEC data: invented names and CIKs, no real companies.
TICKERS = [
    [101, "Alphaco Therapeutics, Inc.", "ALPH", "Nasdaq"],
    [102, "BETACORP INC / DE", "BETA", "NYSE"],
    [103, "Gammagen Holdings plc", "GAMM", "Nasdaq"],
    [104, "Deltaform & Co., Inc.", "DLTF", "NYSE"],
    [105, "Twinname Inc", "TWA", "Nasdaq"],
    [106, "Twinname Corp", "TWB", "OTC"],
    [107, "Rebrandco Inc", "RBC", "Nasdaq"],
    [108, "Oldrebrand Inc", "ORB", "Nasdaq"],
]
LOOKUP = [
    "ALPHACO THERAPEUTICS, INC.:0000000101:",
    "EPSILON BIO INC:0000000101:",          # old former name of 101
    "OMEGA PHARMA INC:0000000999:",         # registrant with no ticker
    "NEWNAME CO:0000000107:",               # recent former name of 107
    "VERYOLD NAME INC:0000000108:",         # old former name of 108
    "garbage line without cik",
]


def sub(form="10-Q", former=(), when="2026-11-01"):
    return {"name": "X", "formerNames": [{"name": n, "from": "2000-01-01T00:00:00.000Z",
                                          "to": t + "T00:00:00.000Z"} for n, t in former],
            "filings": {"recent": {"form": [form, "4"], "accessionNumber": ["0000000000-26-000001", "x"],
                                   "filingDate": [when, "2026-12-01"], "primaryDocument": ["d.htm", "f.xml"]}}}


SUBS = {101: sub(former=[("EPSILON BIO INC", "2015-01-01")]), 102: sub("20-F"), 103: sub(),
        104: sub(), 105: sub(), 106: sub(), 107: sub(former=[("NEWNAME CO", "2026-06-01")]),
        108: sub(former=[("VERYOLD NAME INC", "2010-01-01")]), 999: sub("S-1")}


@pytest.fixture
def idx():
    return s2.SecIndex(TICKERS, LOOKUP)


def res(name, idx, aliases=None):
    return s2.resolve(name, idx, SUBS.__getitem__, aliases or {}, TODAY)


def test_sec_state_tag_removed():
    assert s2.sec_name_clean("VERTEX PHARMACEUTICALS INC / MA") == "VERTEX PHARMACEUTICALS INC"
    assert s2.sec_name_clean("CELGENE CORP /DE/") == "CELGENE CORP"


def test_extended_form():
    assert s2.extended("vertex pharmaceuticals incorporated") == "vertex pharmaceuticals"
    assert s2.extended("novo nordisk a s") == "novo nordisk"
    assert s2.extended("organon and") == "organon"
    assert s2.extended("the united bio technology") == "united bio technology"


def test_tier1_exact_current(idx):
    r = res("Alphaco Therapeutics Inc", idx)
    assert (r["status"], r["tier"], r["cik"], r["ticker"]) == ("matched", 1, 101, "ALPH")
    assert r["latest_periodic_accession"] == "0000000000-26-000001"
    assert r["submissions_url"].endswith("CIK0000000101.json")


def test_tier1_ignores_state_tag(idx):
    assert res("Betacorp, Inc.", idx)["cik"] == 102


def test_old_former_name_passes(idx):
    r = res("Epsilon Bio", idx)
    assert (r["status"], r["tier"], r["cik"]) == ("matched", 2, 101)


def test_recent_rebrand_goes_to_review(idx):
    r = res("Newname Co.", idx)
    assert (r["status"], r["tier"]) == ("needs_review", 2)
    assert "rebrand" in r["reason"]


def test_extra_legal_word_goes_to_review(idx):
    r = res("Alphaco Therapeutics Incorporated", idx)
    assert (r["status"], r["tier"]) == ("needs_review", 3)


def test_descriptive_word_goes_to_review(idx):
    r = res("Alphaco", idx)
    assert (r["status"], r["tier"], r["cik"]) == ("needs_review", 4, 101)


def test_subsidiary_prefix_goes_to_review(idx):
    r = res("Gammagen Europe GmbH", idx)
    assert (r["status"], r["tier"], r["cik"]) == ("needs_review", 5, 103)


def test_named_parent_goes_to_review(idx):
    r = res("Smallco Inc., a Deltaform company", idx)
    assert (r["status"], r["tier"], r["cik"]) == ("needs_review", 5, 104)


def test_ambiguous_name_goes_to_review(idx):
    r = res("Twinname", idx)
    assert r["status"] == "needs_review" and "2 CIKs" in r["reason"]


def test_unlisted_registrant_goes_to_review(idx):
    r = res("Omega Pharma, Inc.", idx)
    assert (r["status"], r["tier"]) == ("needs_review", 6)
    assert "CIK 999" in r["proposed"] and "latest filing 4 2026-12-01" in r["evidence"]


def test_no_candidate_is_excluded(idx):
    r = res("Zeta Unknown Biologics Ltd", idx)
    assert (r["status"], r["tier"]) == ("excluded_no_sec_match", 0)


def test_alias_match_and_reject(idx):
    a = {"Omega Pharma, Inc.": {"action": "match", "cik": 103, "note": "user"},
         "Alphaco": {"action": "not_listed", "note": "user"}}
    r = res("Omega Pharma, Inc.", idx, a)
    assert (r["status"], r["tier"], r["cik"]) == ("matched", "alias", 103)
    assert res("Alphaco", idx, a)["status"] == "excluded_no_sec_match"


@pytest.mark.parametrize("form,expect", [("10-K", "domestic"), ("10-Q/A", "domestic"),
                                         ("20-F", "foreign"), ("40-F", "foreign"),
                                         ("S-1", "unknown")])
def test_filer_type(form, expect):
    assert s2.filer_profile(sub(form), TODAY)["filer_type"] == expect


def test_filer_type_uses_latest_periodic():
    s = sub("20-F", when="2024-03-01")
    rec = s["filings"]["recent"]
    rec["form"].append("10-K"); rec["accessionNumber"].append("a2"); rec["filingDate"].append("2026-03-01")
    rec["primaryDocument"].append("k.htm")
    p = s2.filer_profile(s, TODAY)
    assert (p["filer_type"], p["latest_periodic_accession"]) == ("domestic", "a2")


def test_foreign_only_6k_is_foreign():
    assert s2.filer_profile(sub("6-K"), TODAY)["filer_type"] == "foreign"


def test_alias_exclude_and_flag(idx):
    a = {"Omega Pharma, Inc.": {"action": "match", "cik": 103, "note": "user", "flag": "acquired"},
         "Alphaco": {"action": "exclude", "note": "user: private owner"}}
    assert res("Omega Pharma, Inc.", idx, a)["flags"] == "acquired"
    r = res("Alphaco", idx, a)
    assert r["status"] == "excluded_by_review" and "private owner" in r["reason"]


def test_alias_unknown_action_fails(idx):
    with pytest.raises(ValueError):
        res("Alphaco", idx, {"Alphaco": {"action": "maybe"}})
