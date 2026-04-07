"""Compression (gzip/brotli) audit."""

import requests
from urllib.parse import urlparse
from .config import REQUEST_TIMEOUT
from .models import CompressionAudit, CompressionInfo, AssetBreakdown


# Only check text-based resources where compression matters
COMPRESSIBLE_TYPES = {"js", "css"}


def audit_compression(url: str, response_headers: dict, assets: AssetBreakdown = None) -> CompressionAudit:
    """Audit compression on the page and its text assets.

    Args:
        url: The page URL.
        response_headers: Headers from the initial page request.
        assets: Optional asset breakdown to check individual resources.

    Returns:
        CompressionAudit with compression status per resource.
    """
    audit = CompressionAudit()

    # Check main page compression
    page_encoding = response_headers.get("Content-Encoding", "")
    audit.page_encoding = page_encoding if page_encoding else "none"

    if not page_encoding:
        audit.uncompressed_resources.append(CompressionInfo(
            url=url,
            content_encoding="none",
            is_compressed=False,
        ))
        audit.uncompressed_count += 1
    else:
        audit.compressed_count += 1

    audit.total_checked += 1

    # Check compressible assets
    if assets:
        for asset in assets.assets:
            if asset.asset_type not in COMPRESSIBLE_TYPES:
                continue

            encoding = _check_resource_compression(asset.url)
            audit.total_checked += 1

            if encoding:
                audit.compressed_count += 1
            else:
                audit.uncompressed_count += 1
                audit.uncompressed_resources.append(CompressionInfo(
                    url=asset.url,
                    content_encoding="none",
                    original_size=asset.size_bytes or 0,
                    is_compressed=False,
                ))

    return audit


def _check_resource_compression(url: str) -> str:
    """Check if a resource is served with compression.

    Returns the Content-Encoding value, or empty string if not compressed.
    """
    try:
        resp = requests.head(
            url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
            headers={
                "Accept-Encoding": "gzip, deflate, br",
                "User-Agent": "Mozilla/5.0 (compatible; perf-stats/0.1)",
            },
        )
        return resp.headers.get("Content-Encoding", "")
    except Exception:
        return ""
