import pytest
from screener.normalize import normalize, strip_descriptive


@pytest.mark.parametrize("raw,expected", [
    ("Arrowhead Pharmaceuticals", "arrowhead pharmaceuticals"),
    ("Annexon, Inc.", "annexon"),
    ("Belite Bio, Inc", "belite bio"),
    ("Novartis AG", "novartis"),
    ("Il-Yang Pharm. Co., Ltd.", "il yang pharm"),
    ("Haisco Pharmaceutical Group Co., Ltd.", "haisco pharmaceutical"),
    ("Dompé Farmaceutici S.p.A", "dompe farmaceutici spa"),
    ("Psicofarma, S.A. De C.V.", "psicofarma sa de cv"),
    ("Pharvaris Netherlands B.V.", "pharvaris netherlands bv"),
    ("Genomic Health®, Inc.", "genomic health"),
    ("  Revolution   Medicines,  Inc. ", "revolution medicines"),
    ("Group", "group"),
    ("Holdings Inc", "holdings"),
    ("", ""),
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_suffixes_only_stripped_at_end():
    assert normalize("Co Diagnostics, Inc.") == "co diagnostics"


def test_strip_descriptive_is_separate():
    assert normalize("Arrowhead Pharmaceuticals, Inc.") == "arrowhead pharmaceuticals"
    assert strip_descriptive("arrowhead pharmaceuticals") == "arrowhead"
    assert strip_descriptive("pharmaceuticals") == "pharmaceuticals"
