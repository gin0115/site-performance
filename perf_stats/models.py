"""Data models for perf-stats results."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NetworkRequest:
    """A single network request from the waterfall."""
    url: str
    resource_type: str = ""
    start_time_ms: float = 0.0
    end_time_ms: float = 0.0
    transfer_size_bytes: int = 0
    resource_size_bytes: int = 0
    status_code: int = 0
    protocol: str = ""
    priority: str = ""


@dataclass
class RenderBlockingResource:
    """A render-blocking resource with wasted time."""
    url: str
    total_bytes: int = 0
    wasted_ms: float = 0.0


@dataclass
class UnusedCode:
    """Unused CSS or JS with potential savings."""
    url: str
    total_bytes: int = 0
    wasted_bytes: int = 0
    wasted_percent: float = 0.0
    code_type: str = ""  # "css" or "js"


@dataclass
class ThirdPartySummary:
    """Third-party script impact."""
    entity: str = ""
    transfer_size_bytes: int = 0
    blocking_time_ms: float = 0.0
    main_thread_time_ms: float = 0.0


@dataclass
class BootupTimeEntry:
    """JS execution time per script."""
    url: str
    total_ms: float = 0.0
    scripting_ms: float = 0.0
    script_parse_ms: float = 0.0


@dataclass
class MainThreadBreakdown:
    """Time spent on main thread by category."""
    category: str = ""
    time_ms: float = 0.0


@dataclass
class CriticalRequestChain:
    """A chain of critical (blocking) requests."""
    depth: int = 0
    url: str = ""
    start_time_ms: float = 0.0
    end_time_ms: float = 0.0
    transfer_size_bytes: int = 0


@dataclass
class LayoutShiftElement:
    """An element contributing to CLS."""
    node_label: str = ""
    score: float = 0.0


@dataclass
class DiagnosticsInfo:
    """High-level page diagnostics."""
    total_requests: int = 0
    total_transfer_bytes: int = 0
    total_resource_bytes: int = 0
    dom_size: int = 0
    max_server_latency_ms: float = 0.0
    max_rtt_ms: float = 0.0
    num_scripts: int = 0
    num_stylesheets: int = 0
    num_fonts: int = 0
    num_tasks_over_10ms: int = 0
    num_tasks_over_25ms: int = 0
    num_tasks_over_50ms: int = 0
    num_tasks_over_100ms: int = 0
    num_tasks_over_500ms: int = 0


@dataclass
class LighthouseResult:
    """Lighthouse scores and Core Web Vitals from PageSpeed Insights."""
    strategy: str  # MOBILE or DESKTOP
    viewport_name: str  # mobile, tablet, desktop
    performance_score: Optional[float] = None
    accessibility_score: Optional[float] = None
    seo_score: Optional[float] = None
    best_practices_score: Optional[float] = None
    lcp_ms: Optional[float] = None  # Largest Contentful Paint
    fid_ms: Optional[float] = None  # Max Potential First Input Delay
    cls: Optional[float] = None  # Cumulative Layout Shift
    ttfb_ms: Optional[float] = None  # Time to First Byte
    si_ms: Optional[float] = None  # Speed Index
    tbt_ms: Optional[float] = None  # Total Blocking Time

    # Extended audit data
    network_requests: list = field(default_factory=list)  # List[NetworkRequest]
    render_blocking_resources: list = field(default_factory=list)  # List[RenderBlockingResource]
    unused_css: list = field(default_factory=list)  # List[UnusedCode]
    unused_js: list = field(default_factory=list)  # List[UnusedCode]
    third_party_summary: list = field(default_factory=list)  # List[ThirdPartySummary]
    bootup_time: list = field(default_factory=list)  # List[BootupTimeEntry]
    main_thread_breakdown: list = field(default_factory=list)  # List[MainThreadBreakdown]
    critical_request_chains: list = field(default_factory=list)  # List[CriticalRequestChain]
    layout_shift_elements: list = field(default_factory=list)  # List[LayoutShiftElement]
    lcp_element: str = ""  # What the LCP element is
    diagnostics: Optional[DiagnosticsInfo] = None


@dataclass
class CurlTiming:
    """Connection timing from curl."""
    dns_lookup_ms: float = 0.0
    tcp_connect_ms: float = 0.0
    tls_handshake_ms: float = 0.0
    ttfb_ms: float = 0.0
    total_ms: float = 0.0


@dataclass
class AssetInfo:
    """Individual asset details."""
    url: str
    asset_type: str  # js, css, image, font, other
    size_bytes: Optional[int] = None


@dataclass
class AssetBreakdown:
    """Summary of discovered assets."""
    js_count: int = 0
    js_bytes: int = 0
    css_count: int = 0
    css_bytes: int = 0
    img_count: int = 0
    img_bytes: int = 0
    font_count: int = 0
    font_bytes: int = 0
    other_count: int = 0
    other_bytes: int = 0
    total_count: int = 0
    total_bytes: int = 0
    assets: list = field(default_factory=list)
    failed_count: int = 0


@dataclass
class WordPressInfo:
    """WordPress-specific performance indicators."""
    is_wordpress: bool = False
    theme: Optional[str] = None
    plugins_detected: list = field(default_factory=list)
    cache_headers: dict = field(default_factory=dict)
    generator_tag: Optional[str] = None
    render_blocking_resources: list = field(default_factory=list)
    wp_asset_count: int = 0
    has_caching: bool = False
    cdn_detected: Optional[str] = None


@dataclass
class SecurityHeaderResult:
    """Security headers audit result."""
    header: str
    present: bool = False
    value: str = ""
    rating: str = ""  # "good", "warn", "bad", "info"
    note: str = ""


@dataclass
class SecurityAudit:
    """Full security headers audit."""
    headers: list = field(default_factory=list)  # List[SecurityHeaderResult]
    score: int = 0  # 0-100
    total_checked: int = 0
    total_present: int = 0


@dataclass
class ProtocolInfo:
    """HTTP protocol detection."""
    protocol: str = ""  # h2, h3, http/1.1
    alpn: str = ""
    tls_version: str = ""
    supports_h2: bool = False
    supports_h3: bool = False


@dataclass
class ImageAuditEntry:
    """Single image audit result."""
    url: str
    format: str = ""  # jpeg, png, webp, avif, svg, gif
    size_bytes: int = 0
    is_modern_format: bool = False  # webp, avif, svg
    could_save_bytes: int = 0  # estimated savings if converted


@dataclass
class ImageAudit:
    """Full image optimisation audit."""
    total_images: int = 0
    modern_format_count: int = 0
    legacy_format_count: int = 0
    total_image_bytes: int = 0
    potential_savings_bytes: int = 0
    images: list = field(default_factory=list)  # List[ImageAuditEntry]


@dataclass
class CompressionInfo:
    """Compression check for a resource."""
    url: str
    content_encoding: str = ""  # gzip, br, deflate, none
    original_size: int = 0
    transfer_size: int = 0
    is_compressed: bool = False


@dataclass
class CompressionAudit:
    """Full compression audit."""
    page_encoding: str = ""
    total_checked: int = 0
    compressed_count: int = 0
    uncompressed_count: int = 0
    uncompressed_resources: list = field(default_factory=list)  # List[CompressionInfo]


@dataclass
class CachePolicyEntry:
    """Cache policy for a single asset."""
    url: str
    cache_control: str = ""
    max_age_seconds: int = -1  # -1 = not set
    has_cache: bool = False
    is_immutable: bool = False
    rating: str = ""  # "good", "warn", "bad"


@dataclass
class CachePolicyAudit:
    """Full cache policy audit."""
    total_checked: int = 0
    cached_count: int = 0
    uncached_count: int = 0
    short_cache_count: int = 0  # < 1 day
    entries: list = field(default_factory=list)  # List[CachePolicyEntry]


@dataclass
class RedirectEntry:
    """A single redirect in the chain."""
    url: str
    status_code: int = 0
    location: str = ""


@dataclass
class RedirectChain:
    """Full redirect chain detection."""
    total_redirects: int = 0
    final_url: str = ""
    chain: list = field(default_factory=list)  # List[RedirectEntry]
    total_redirect_time_ms: float = 0.0


@dataclass
class ViewportResult:
    """Results for a single viewport size."""
    viewport_name: str
    lighthouse: Optional[LighthouseResult] = None
    curl: Optional[CurlTiming] = None
    assets: Optional[AssetBreakdown] = None


@dataclass
class URLReport:
    """Complete report for a single URL."""
    url: str
    timestamp: str
    viewports: list = field(default_factory=list)
    wordpress: Optional[WordPressInfo] = None
    response_headers: dict = field(default_factory=dict)
    security: Optional[SecurityAudit] = None
    protocol: Optional[ProtocolInfo] = None
    image_audit: Optional[ImageAudit] = None
    compression: Optional[CompressionAudit] = None
    cache_policy: Optional[CachePolicyAudit] = None
    redirects: Optional[RedirectChain] = None
