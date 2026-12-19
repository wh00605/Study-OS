"""HTTP client with a throttle, retry with backoff, and a disk cache.

Every response body is cached under cache/<namespace>/<sha256 of URL+params>.json
so reruns don't refetch. Pass refresh=True to bypass the cache for a call.
"""
import hashlib
import json
import logging
import os
import time
from pathlib import Path

import requests

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache"

RETRY_STATUSES = {403, 429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    pass


class Client:
    def __init__(self, namespace, user_agent, min_interval=1.0, max_retries=5,
                 backoff_base=2.0, session=None, cache_dir=None, sleep=time.sleep):
        if not user_agent:
            raise ValueError("A User-Agent is required")
        self.namespace = namespace
        self.headers = {"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.session = session or requests.Session()
        self.cache_dir = Path(cache_dir or CACHE_DIR) / namespace
        self.sleep = sleep
        self._last = 0.0
        self.stats = {"network": 0, "cache_hits": 0, "retries": 0}

    def _key(self, url, params):
        raw = url + "?" + json.dumps(params or {}, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _throttle(self):
        wait = self.min_interval - (time.monotonic() - self._last)
        if wait > 0:
            self.sleep(wait)
        self._last = time.monotonic()

    def get_json(self, url, params=None, refresh=False):
        """Return (parsed_json, meta). meta has retrieved_at and from_cache."""
        return self._get(url, params, refresh, lambda r: r.json())

    def get_text(self, url, params=None, refresh=False):
        """Same as get_json but for plain-text bodies."""
        return self._get(url, params, refresh, lambda r: r.text)

    def _get(self, url, params, refresh, parse):
        path = self.cache_dir / (self._key(url, params) + ".json")
        if path.exists() and not refresh:
            self.stats["cache_hits"] += 1
            blob = json.loads(path.read_text())
            return blob["body"], {"retrieved_at": blob["retrieved_at"], "from_cache": True,
                                  "url": url, "params": params}
        for attempt in range(self.max_retries + 1):
            self._throttle()
            resp = self.session.get(url, params=params, headers=self.headers, timeout=60)
            self.stats["network"] += 1
            if resp.status_code == 200:
                body = parse(resp)
                retrieved_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps({"url": url, "params": params,
                                           "retrieved_at": retrieved_at, "body": body}))
                os.replace(tmp, path)
                return body, {"retrieved_at": retrieved_at, "from_cache": False,
                              "url": url, "params": params}
            if resp.status_code in RETRY_STATUSES and attempt < self.max_retries:
                delay = self.backoff_base ** (attempt + 1)
                self.stats["retries"] += 1
                log.warning("HTTP %s from %s, retry %d in %.0fs", resp.status_code, url,
                            attempt + 1, delay)
                self.sleep(delay)
                continue
            raise FetchError(f"HTTP {resp.status_code} from {url}: {resp.text[:300]}")
        raise FetchError(f"Gave up on {url}")
