"""Asset discovery and size analysis."""

import re
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

from .config import ASSET_EXTENSIONS, MAX_ASSETS, REQUEST_TIMEOUT
from .models import AssetBreakdown, AssetInfo


def _classify_asset(url: str) -> str:
    """Classify an asset URL by its type."""
    path = urlparse(url).path.lower()

    # Strip query strings from path for extension matching
    for asset_type, extensions in ASSET_EXTENSIONS.items():
        for ext in extensions:
            if path.endswith(ext):
                return asset_type

    return "other"


def _discover_assets(html: str, base_url: str) -> list:
    """Parse HTML to find asset URLs."""
    soup = BeautifulSoup(html, "html.parser")
    assets = set()

    # JavaScript files
    for script in soup.find_all("script", src=True):
        assets.add(urljoin(base_url, script["src"]))

    # CSS files
    for link in soup.find_all("link", rel="stylesheet"):
        if link.get("href"):
            assets.add(urljoin(base_url, link["href"]))

    # Also catch preload stylesheets
    for link in soup.find_all("link", rel="preload"):
        if link.get("as") == "style" and link.get("href"):
            assets.add(urljoin(base_url, link["href"]))

    # Images
    for img in soup.find_all("img", src=True):
        assets.add(urljoin(base_url, img["src"]))

    # Source elements (picture/video srcset)
    for source in soup.find_all("source"):
        if source.get("srcset"):
            # srcset can have multiple URLs with descriptors
            for part in source["srcset"].split(","):
                url_part = part.strip().split()[0]
                if url_part:
                    assets.add(urljoin(base_url, url_part))

    # img srcset
    for img in soup.find_all("img", srcset=True):
        for part in img["srcset"].split(","):
            url_part = part.strip().split()[0]
            if url_part:
                assets.add(urljoin(base_url, url_part))

    # Fonts and other assets from inline CSS (basic detection)
    for style in soup.find_all("style"):
        if style.string:
            urls = re.findall(r'url\(["\']?([^"\')\s]+)["\']?\)', style.string)
            for url in urls:
                if not url.startswith("data:"):
                    assets.add(urljoin(base_url, url))

    return list(assets)[:MAX_ASSETS]


def _get_asset_size(url: str) -> int:
    """Get the size of an asset via HEAD request, falling back to GET."""
    try:
        # Try HEAD first (faster)
        resp = requests.head(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        content_length = resp.headers.get("Content-Length")
        if content_length:
            return int(content_length)

        # Fall back to GET with stream to get actual size
        resp = requests.get(url, timeout=REQUEST_TIMEOUT, stream=True, allow_redirects=True)
        content_length = resp.headers.get("Content-Length")
        if content_length:
            resp.close()
            return int(content_length)

        # Last resort: read the content
        size = len(resp.content)
        return size

    except Exception:
        return None


def analyze_assets(url: str, html: str = None) -> AssetBreakdown:
    """Analyze assets for a given URL.

    Args:
        url: The page URL.
        html: Pre-fetched HTML content (optional, will fetch if not provided).

    Returns:
        AssetBreakdown with counts and sizes per asset type.
    """
    if html is None:
        try:
            resp = requests.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
            html = resp.text
        except Exception:
            return AssetBreakdown()

    asset_urls = _discover_assets(html, url)
    breakdown = AssetBreakdown()
    failed = 0

    for asset_url in asset_urls:
        asset_type = _classify_asset(asset_url)
        size = _get_asset_size(asset_url)

        if size is None:
            failed += 1
            continue

        info = AssetInfo(url=asset_url, asset_type=asset_type, size_bytes=size)
        breakdown.assets.append(info)

        if asset_type == "js":
            breakdown.js_count += 1
            breakdown.js_bytes += size
        elif asset_type == "css":
            breakdown.css_count += 1
            breakdown.css_bytes += size
        elif asset_type == "image":
            breakdown.img_count += 1
            breakdown.img_bytes += size
        elif asset_type == "font":
            breakdown.font_count += 1
            breakdown.font_bytes += size
        else:
            breakdown.other_count += 1
            breakdown.other_bytes += size

    breakdown.total_count = len(breakdown.assets)
    breakdown.total_bytes = (
        breakdown.js_bytes + breakdown.css_bytes + breakdown.img_bytes +
        breakdown.font_bytes + breakdown.other_bytes
    )
    breakdown.failed_count = failed

    return breakdown
