"""Constants and configuration for perf-stats."""

PSI_API_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

# PSI API only supports MOBILE and DESKTOP strategies.
# Tablet uses MOBILE strategy (closest match) and is noted in reports.
VIEWPORTS = {
    "mobile": {"strategy": "MOBILE", "width": 375, "height": 812},
    "tablet": {"strategy": "MOBILE", "width": 768, "height": 1024},
    "desktop": {"strategy": "DESKTOP", "width": 1920, "height": 1080},
}

ASSET_EXTENSIONS = {
    "js": [".js", ".mjs"],
    "css": [".css"],
    "image": [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".ico"],
    "font": [".woff", ".woff2", ".ttf", ".eot", ".otf"],
}

# Lighthouse score thresholds for colour coding
SCORE_GOOD = 90
SCORE_OK = 50

# Curl timing: number of runs to take median from
CURL_RUNS = 3

# Asset analysis: max assets to check (avoid crawling huge sites forever)
MAX_ASSETS = 100

# Request timeout in seconds
REQUEST_TIMEOUT = 10

# PSI API timeout (lighthouse audits take a while on Google's side)
PSI_TIMEOUT = 90

# Common WordPress indicators
WP_ASSET_PATTERNS = [
    "/wp-content/plugins/",
    "/wp-content/themes/",
    "/wp-includes/",
    "/wp-admin/",
]

WP_CACHE_HEADERS = [
    "x-cache",
    "x-cache-hit",
    "cf-cache-status",
    "x-varnish",
    "x-fastly-request-id",
    "x-litespeed-cache",
    "x-proxy-cache",
    "x-sucuri-id",
    "x-wp-cf-super-cache",
]
