"""Load the SEC User-Agent contact string without ever printing or committing it.

Source, in order: the SEC_USER_AGENT environment variable, then a line
SEC_USER_AGENT=... in biotech-screener/.env (gitignored).

Format per the user's reading of SEC guidance (2026-12-19): a declared
contact string, e.g. "Sample Company Name AdminContact@<sample company domain>.com".
Re-check against the SEC pages once they can be fetched with this header.
"""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAR = "SEC_USER_AGENT"


class MissingUserAgent(RuntimeError):
    pass


def load_sec_user_agent():
    ua = os.environ.get(VAR, "").strip()
    env = ROOT / ".env"
    if not ua and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith(VAR + "="):
                ua = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not ua:
        raise MissingUserAgent(f"{VAR} is not set in the environment or in {env}")
    # A name followed by an email-shaped contact. Reject obvious placeholders.
    if not re.search(r"\S+\s+\S+@\S+\.\S+", ua):
        raise MissingUserAgent(f"{VAR} must be '<name> <email>'")
    if re.search(r"@(example|sample|yourdomain)\.", ua, re.I):
        raise MissingUserAgent(f"{VAR} looks like a placeholder, not a real contact")
    return ua
