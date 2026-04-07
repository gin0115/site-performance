"""WordPress-specific performance detection."""

import re
from urllib.parse import urlparse
from bs4 import BeautifulSoup

from .config import WP_ASSET_PATTERNS, WP_CACHE_HEADERS
from .models import WordPressInfo


def detect_wordpress(html: str, headers: dict, url: str) -> WordPressInfo:
    """Detect WordPress and analyze WP-specific performance indicators.

    Args:
        html: The page HTML content.
        headers: Response headers from the page request.
        url: The page URL.

    Returns:
        WordPressInfo with detected WordPress details.
    """
    info = WordPressInfo()
    soup = BeautifulSoup(html, "html.parser")

    # Check for WordPress indicators
    _detect_wp_presence(soup, headers, info)

    if not info.is_wordpress:
        return info

    # WordPress-specific analysis
    _detect_theme(soup, info)
    _detect_plugins(soup, info)
    _detect_caching(headers, info)
    _detect_render_blocking(soup, url, info)
    _count_wp_assets(soup, info)

    return info


def _detect_wp_presence(soup: BeautifulSoup, headers: dict, info: WordPressInfo):
    """Check if the site is running WordPress."""
    # Generator meta tag
    generator = soup.find("meta", attrs={"name": "generator"})
    if generator and generator.get("content", "").lower().startswith("wordpress"):
        info.is_wordpress = True
        info.generator_tag = generator.get("content", "")
        return

    # wp-content in any link/script
    for tag in soup.find_all(["link", "script"]):
        src = tag.get("href", "") or tag.get("src", "")
        if "/wp-content/" in src or "/wp-includes/" in src:
            info.is_wordpress = True
            return

    # x-powered-by header
    powered_by = headers.get("x-powered-by", "").lower()
    if "wordpress" in powered_by or "wp engine" in powered_by:
        info.is_wordpress = True
        return

    # wp-json link in HTML
    for link in soup.find_all("link", rel="https://api.w.org/"):
        info.is_wordpress = True
        return


def _detect_theme(soup: BeautifulSoup, info: WordPressInfo):
    """Detect the active WordPress theme."""
    for link in soup.find_all("link", rel="stylesheet"):
        href = link.get("href", "")
        match = re.search(r'/wp-content/themes/([^/]+)/', href)
        if match:
            info.theme = match.group(1)
            return


def _detect_plugins(soup: BeautifulSoup, info: WordPressInfo):
    """Detect WordPress plugins loading assets."""
    plugins = set()

    for tag in soup.find_all(["link", "script"]):
        src = tag.get("href", "") or tag.get("src", "")
        match = re.search(r'/wp-content/plugins/([^/]+)/', src)
        if match:
            plugins.add(match.group(1))

    info.plugins_detected = sorted(plugins)


def _detect_caching(headers: dict, info: WordPressInfo):
    """Detect caching mechanisms from response headers."""
    headers_lower = {k.lower(): v for k, v in headers.items()}

    for header_name in WP_CACHE_HEADERS:
        if header_name in headers_lower:
            info.cache_headers[header_name] = headers_lower[header_name]
            info.has_caching = True

    # CDN detection
    if "cf-ray" in headers_lower or "cf-cache-status" in headers_lower:
        info.cdn_detected = "Cloudflare"
    elif "x-fastly-request-id" in headers_lower:
        info.cdn_detected = "Fastly"
    elif "x-amz-cf-id" in headers_lower or "x-amz-cf-pop" in headers_lower:
        info.cdn_detected = "AWS CloudFront"
    elif "x-sucuri-id" in headers_lower:
        info.cdn_detected = "Sucuri"
    elif "server" in headers_lower:
        server = headers_lower["server"].lower()
        if "cloudflare" in server:
            info.cdn_detected = "Cloudflare"
        elif "nginx" in server and "bunny" in server:
            info.cdn_detected = "BunnyCDN"


def _detect_render_blocking(soup: BeautifulSoup, url: str, info: WordPressInfo):
    """Detect render-blocking CSS and JS resources."""
    base_domain = urlparse(url).netloc

    # Render-blocking CSS (stylesheets without media="print" or preload)
    for link in soup.find_all("link", rel="stylesheet"):
        href = link.get("href", "")
        media = link.get("media", "all")
        if media not in ("print",) and href:
            info.render_blocking_resources.append({
                "type": "css",
                "url": href,
                "is_external": base_domain not in href if "://" in href else False,
            })

    # Render-blocking JS (scripts without async/defer in <head>)
    head = soup.find("head")
    if head:
        for script in head.find_all("script", src=True):
            if not script.get("async") and not script.get("defer"):
                info.render_blocking_resources.append({
                    "type": "js",
                    "url": script["src"],
                    "is_external": base_domain not in script["src"] if "://" in script["src"] else False,
                })


def _count_wp_assets(soup: BeautifulSoup, info: WordPressInfo):
    """Count assets loaded from wp-content and wp-includes."""
    count = 0
    for tag in soup.find_all(["link", "script", "img"]):
        src = tag.get("href", "") or tag.get("src", "")
        for pattern in WP_ASSET_PATTERNS:
            if pattern in src:
                count += 1
                break

    info.wp_asset_count = count
