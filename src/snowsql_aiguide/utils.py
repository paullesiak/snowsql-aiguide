from __future__ import annotations

import hashlib
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING_PARAMS_PREFIXES = ("utm_", "ref", "source", "campaign")


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path
    if path.endswith("/") and path != "/":
        path = path.rstrip("/")
    query_params = []
    for key, value in parse_qsl(parsed.query, keep_blank_values=True):
        if key.startswith(TRACKING_PARAMS_PREFIXES):
            continue
        query_params.append((key, value))
    query = urlencode(sorted(query_params)) if query_params else ""
    normalized = parsed._replace(fragment="", query=query, path=path)
    return urlunparse(normalized)


def stable_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    text = text.lower()
    return re.findall(r"[a-z0-9_$.]+", text)
