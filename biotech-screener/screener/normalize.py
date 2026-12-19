"""Company-name normalisation for sponsor-to-SEC matching.

Order, as specified: lowercase, strip punctuation, collapse whitespace,
remove legal suffixes. Descriptive words (therapeutics, pharmaceuticals,
biosciences, ...) are NOT removed here: a match that only works after
removing them goes to the needs-review table, so it lives in a separate
function used only to propose candidates.
"""
import re
import unicodedata

LEGAL_SUFFIXES = {"inc", "corp", "corporation", "ltd", "plc", "llc", "sa", "ag", "nv",
                  "gmbh", "co", "holdings", "group"}

DESCRIPTIVE_WORDS = {"therapeutics", "pharmaceuticals", "pharmaceutical", "pharma",
                     "biosciences", "bioscience", "biotherapeutics", "biopharma",
                     "biopharmaceuticals", "biotech", "biotechnology", "biologics",
                     "medicines", "oncology", "sciences", "labs", "laboratories"}


def _ascii(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def normalize(name):
    if not name:
        return ""
    s = _ascii(name).lower()
    # Join dotted single-letter abbreviations first ("s.a." -> "sa", "n.v." -> "nv"),
    # otherwise punctuation stripping turns them into "s a" and the suffix list misses them.
    s = re.sub(r"\b[a-z](?:\.[a-z])+\.?(?!\w)", lambda m: m.group(0).replace(".", "") + " ", s)
    s = re.sub(r"[^\w\s]", " ", s)           # strip punctuation (keeps letters, digits, _)
    s = s.replace("_", " ")
    s = re.sub(r"\s+", " ", s).strip()       # collapse whitespace
    words = s.split(" ")
    # Remove legal suffixes from the end only, repeatedly ("holdings inc" -> both go).
    # Never strip the whole name.
    while len(words) > 1 and words[-1] in LEGAL_SUFFIXES:
        words.pop()
    return " ".join(words)


def strip_descriptive(normalized):
    """Candidate-only form. Matches on this form always go to needs-review."""
    words = [w for w in normalized.split(" ") if w not in DESCRIPTIVE_WORDS]
    return " ".join(words) if words else normalized
