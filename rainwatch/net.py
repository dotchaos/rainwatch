"""HTTP session with retries and a proper User-Agent (NWS requires one)."""
from __future__ import annotations

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT = 25
# A 429/503 may carry a Retry-After of many minutes (Open-Meteo did on 22 Dec 2026), which urllib3
# honours by sleeping and stalled the whole update past its time limit. Cap the wait so the request
# fails into the caller's existing WARN path instead.
MAX_RETRY_AFTER = 20


class CappedRetry(Retry):
    def get_retry_after(self, response):
        ra = super().get_retry_after(response)
        return None if ra is None else min(ra, MAX_RETRY_AFTER)


def session(contact: str) -> requests.Session:
    s = requests.Session()
    retry = CappedRetry(total=3, backoff_factor=1.5, status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=("GET", "POST"))
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = f"rainwatch/1.0 ({contact})"
    return s


def get_json(s: requests.Session, url: str, **params):
    r = s.get(url, params=params or None, timeout=TIMEOUT,
              headers={"Accept": "application/geo+json, application/json"})
    r.raise_for_status()
    return r.json()
