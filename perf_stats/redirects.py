"""Redirect chain detection."""

import time
import requests
from .config import REQUEST_TIMEOUT
from .models import RedirectChain, RedirectEntry


def detect_redirects(url: str) -> RedirectChain:
    """Follow redirects and record the full chain.

    Args:
        url: The starting URL.

    Returns:
        RedirectChain with each hop recorded.
    """
    chain = RedirectChain()

    try:
        start_time = time.monotonic()

        resp = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; perf-stats/0.1)",
            },
        )

        elapsed_ms = (time.monotonic() - start_time) * 1000

        # requests stores the redirect history
        for r in resp.history:
            chain.chain.append(RedirectEntry(
                url=r.url,
                status_code=r.status_code,
                location=r.headers.get("Location", ""),
            ))

        chain.total_redirects = len(resp.history)
        chain.final_url = resp.url

        # Estimate redirect overhead (total time minus what final request would take)
        if chain.total_redirects > 0:
            chain.total_redirect_time_ms = elapsed_ms

    except Exception:
        chain.final_url = url

    return chain
