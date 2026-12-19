import pytest
from screener import secenv


def test_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(secenv, "ROOT", tmp_path)
    with pytest.raises(secenv.MissingUserAgent):
        secenv.load_sec_user_agent()


def test_from_dotenv(monkeypatch, tmp_path):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setattr(secenv, "ROOT", tmp_path)
    (tmp_path / ".env").write_text('SEC_USER_AGENT="Research Bot ops@research-team.org"\n')
    assert secenv.load_sec_user_agent() == "Research Bot ops@research-team.org"


@pytest.mark.parametrize("bad", ["no-contact-here", "admin@example.com", "Name admin@example.com", "Your Name you@yourdomain.com"])
def test_rejects_bad(monkeypatch, bad):
    monkeypatch.setenv("SEC_USER_AGENT", bad)
    with pytest.raises(secenv.MissingUserAgent):
        secenv.load_sec_user_agent()
