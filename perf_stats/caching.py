"""Cache policy audit for static assets."""

import re
import requests
from .config import REQUEST_TIMEOUT
from .models import CachePolicyAudit, CachePolicyEntry, AssetBreakdown

# Cache duration thresholds
ONE_DAY = 86400
ONE_WEEK = 604800
ONE_YEAR = 31536000


def audit_cache_policy(assets: AssetBreakdown) -> CachePolicyAudit:
    """Audit cache headers on static assets.

    Args:
        assets: The asset breakdown containing discovered assets.

    Returns:
        CachePolicyAudit with cache policy per asset.
    """
    audit = CachePolicyAudit()

    for asset in assets.assets:
        # Skip non-cacheable asset types
        if asset.asset_type not in ("js", "css", "image", "font"):
            continue

        entry = _check_cache_headers(asset.url)
        audit.entries.append(entry)
        audit.total_checked += 1

        if entry.has_cache:
            audit.cached_count += 1
            if 0 <= entry.max_age_seconds < ONE_DAY:
                audit.short_cache_count += 1
        else:
            audit.uncached_count += 1

    return audit


def _check_cache_headers(url: str) -> CachePolicyEntry:
    """Check cache headers for a single resource."""
    entry = CachePolicyEntry(url=url)

    try:
        resp = requests.head(
            url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; perf-stats/0.1)",
            },
        )

        cache_control = resp.headers.get("Cache-Control", "")
        entry.cache_control = cache_control

        if cache_control:
            entry.has_cache = True

            # Parse max-age
            max_age_match = re.search(r'max-age=(\d+)', cache_control)
            if max_age_match:
                entry.max_age_seconds = int(max_age_match.group(1))

            # Check for immutable
            if "immutable" in cache_control.lower():
                entry.is_immutable = True

            # Check for no-cache / no-store
            if "no-store" in cache_control.lower() or "no-cache" in cache_control.lower():
                entry.has_cache = False
                entry.rating = "bad"
            elif entry.max_age_seconds >= ONE_YEAR:
                entry.rating = "good"
            elif entry.max_age_seconds >= ONE_WEEK:
                entry.rating = "good"
            elif entry.max_age_seconds >= ONE_DAY:
                entry.rating = "warn"
            elif entry.max_age_seconds >= 0:
                entry.rating = "bad"
            else:
                entry.rating = "warn"
        else:
            # No Cache-Control at all — check for Expires
            expires = resp.headers.get("Expires", "")
            if expires:
                entry.has_cache = True
                entry.cache_control = f"Expires: {expires}"
                entry.rating = "warn"
            else:
                entry.rating = "bad"

    except Exception:
        entry.rating = "bad"
        entry.cache_control = "failed to check"

    return entry
