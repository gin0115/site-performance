"""PageSpeed Insights API client for Lighthouse scores."""

import requests
from .config import PSI_API_URL, PSI_TIMEOUT
from .models import (
    LighthouseResult, NetworkRequest, RenderBlockingResource,
    UnusedCode, ThirdPartySummary, BootupTimeEntry,
    MainThreadBreakdown, CriticalRequestChain, LayoutShiftElement,
    DiagnosticsInfo,
)


def run_lighthouse(url: str, strategy: str, viewport_name: str, api_key: str = None) -> LighthouseResult:
    """Run a Lighthouse audit via the PageSpeed Insights API.

    Args:
        url: The URL to audit.
        strategy: MOBILE or DESKTOP.
        viewport_name: Human-friendly name (mobile, tablet, desktop).
        api_key: Optional PSI API key. Required for reliable access.

    Returns:
        LighthouseResult with scores, Core Web Vitals, and full audit data.
        Returns a result with None scores if the API call fails.
    """
    params = {
        "url": url,
        "category": ["PERFORMANCE", "ACCESSIBILITY", "SEO", "BEST_PRACTICES"],
        "strategy": strategy,
    }

    if api_key:
        params["key"] = api_key

    result = LighthouseResult(strategy=strategy, viewport_name=viewport_name)

    try:
        resp = requests.get(PSI_API_URL, params=params, timeout=PSI_TIMEOUT)

        if resp.status_code == 429:
            return result

        if resp.status_code != 200:
            return result

        data = resp.json()
        lighthouse = data.get("lighthouseResult", {})

        # Category scores (0-1, we convert to 0-100)
        categories = lighthouse.get("categories", {})
        if "performance" in categories:
            result.performance_score = round(categories["performance"].get("score", 0) * 100)
        if "accessibility" in categories:
            result.accessibility_score = round(categories["accessibility"].get("score", 0) * 100)
        if "seo" in categories:
            result.seo_score = round(categories["seo"].get("score", 0) * 100)
        if "best-practices" in categories:
            result.best_practices_score = round(categories["best-practices"].get("score", 0) * 100)

        # Core Web Vitals from audits
        audits = lighthouse.get("audits", {})

        if "largest-contentful-paint" in audits:
            result.lcp_ms = audits["largest-contentful-paint"].get("numericValue")

        if "max-potential-fid" in audits:
            result.fid_ms = audits["max-potential-fid"].get("numericValue")

        if "cumulative-layout-shift" in audits:
            result.cls = audits["cumulative-layout-shift"].get("numericValue")

        if "server-response-time" in audits:
            result.ttfb_ms = audits["server-response-time"].get("numericValue")

        if "speed-index" in audits:
            result.si_ms = audits["speed-index"].get("numericValue")

        if "total-blocking-time" in audits:
            result.tbt_ms = audits["total-blocking-time"].get("numericValue")

        # Extended audit data
        _extract_network_requests(audits, result)
        _extract_render_blocking(audits, result)
        _extract_unused_code(audits, result)
        _extract_third_party(audits, result)
        _extract_bootup_time(audits, result)
        _extract_main_thread(audits, result)
        _extract_critical_chains(audits, result)
        _extract_layout_shifts(audits, result)
        _extract_lcp_element(audits, result)
        _extract_diagnostics(audits, result)

        return result

    except requests.exceptions.Timeout:
        return result
    except Exception:
        return result


def _extract_network_requests(audits: dict, result: LighthouseResult):
    """Extract network waterfall from network-requests audit."""
    audit = audits.get("network-requests", {})
    items = audit.get("details", {}).get("items", [])

    for item in items:
        url = item.get("url", "")
        if not url or url.startswith("data:"):
            continue

        result.network_requests.append(NetworkRequest(
            url=url,
            resource_type=item.get("resourceType", ""),
            start_time_ms=item.get("startTime", 0) * 1000 if item.get("startTime") else 0,
            end_time_ms=item.get("endTime", 0) * 1000 if item.get("endTime") else 0,
            transfer_size_bytes=item.get("transferSize", 0),
            resource_size_bytes=item.get("resourceSize", 0),
            status_code=item.get("statusCode", 0),
            protocol=item.get("protocol", ""),
            priority=item.get("priority", ""),
        ))

    # Sort by start time for waterfall order
    result.network_requests.sort(key=lambda r: r.start_time_ms)


def _extract_render_blocking(audits: dict, result: LighthouseResult):
    """Extract render-blocking resources."""
    audit = audits.get("render-blocking-resources", {})
    items = audit.get("details", {}).get("items", [])

    for item in items:
        result.render_blocking_resources.append(RenderBlockingResource(
            url=item.get("url", ""),
            total_bytes=item.get("totalBytes", 0),
            wasted_ms=item.get("wastedMs", 0),
        ))


def _extract_unused_code(audits: dict, result: LighthouseResult):
    """Extract unused CSS and JS."""
    for audit_key, code_type, target in [
        ("unused-css-rules", "css", "unused_css"),
        ("unused-javascript", "js", "unused_js"),
    ]:
        audit = audits.get(audit_key, {})
        items = audit.get("details", {}).get("items", [])

        for item in items:
            total = item.get("totalBytes", 0)
            wasted = item.get("wastedBytes", 0)
            pct = (wasted / total * 100) if total > 0 else 0

            getattr(result, target).append(UnusedCode(
                url=item.get("url", ""),
                total_bytes=total,
                wasted_bytes=wasted,
                wasted_percent=round(pct, 1),
                code_type=code_type,
            ))


def _extract_third_party(audits: dict, result: LighthouseResult):
    """Extract third-party summary."""
    audit = audits.get("third-party-summary", {})
    items = audit.get("details", {}).get("items", [])

    for item in items:
        entity = item.get("entity", "")
        # entity can be a string or a dict with text/url
        if isinstance(entity, dict):
            entity = entity.get("text", str(entity))

        result.third_party_summary.append(ThirdPartySummary(
            entity=entity,
            transfer_size_bytes=item.get("transferSize", 0),
            blocking_time_ms=item.get("blockingTime", 0),
            main_thread_time_ms=item.get("mainThreadTime", 0),
        ))


def _extract_bootup_time(audits: dict, result: LighthouseResult):
    """Extract JS bootup/execution time per script."""
    audit = audits.get("bootup-time", {})
    items = audit.get("details", {}).get("items", [])

    for item in items:
        result.bootup_time.append(BootupTimeEntry(
            url=item.get("url", ""),
            total_ms=item.get("total", 0),
            scripting_ms=item.get("scripting", 0),
            script_parse_ms=item.get("scriptParseCompile", 0),
        ))


def _extract_main_thread(audits: dict, result: LighthouseResult):
    """Extract main thread work breakdown."""
    audit = audits.get("mainthread-work-breakdown", {})
    items = audit.get("details", {}).get("items", [])

    for item in items:
        result.main_thread_breakdown.append(MainThreadBreakdown(
            category=item.get("group", item.get("groupLabel", "")),
            time_ms=item.get("duration", 0),
        ))

    # Sort by time descending
    result.main_thread_breakdown.sort(key=lambda m: m.time_ms, reverse=True)


def _extract_critical_chains(audits: dict, result: LighthouseResult):
    """Extract critical request chains (flattened)."""
    audit = audits.get("critical-request-chains", {})
    chains = audit.get("details", {}).get("chains", {})

    def _walk_chain(node, depth=0):
        request = node.get("request", {})
        url = request.get("url", "")
        if url:
            result.critical_request_chains.append(CriticalRequestChain(
                depth=depth,
                url=url,
                start_time_ms=request.get("startTime", 0) * 1000,
                end_time_ms=request.get("endTime", 0) * 1000,
                transfer_size_bytes=request.get("transferSize", 0),
            ))
        for child in node.get("children", {}).values():
            _walk_chain(child, depth + 1)

    for chain_root in chains.values():
        _walk_chain(chain_root)


def _extract_layout_shifts(audits: dict, result: LighthouseResult):
    """Extract elements causing layout shifts."""
    audit = audits.get("layout-shift-elements", {})
    items = audit.get("details", {}).get("items", [])

    for item in items:
        node = item.get("node", {})
        result.layout_shift_elements.append(LayoutShiftElement(
            node_label=node.get("nodeLabel", item.get("nodeLabel", "")),
            score=item.get("score", 0),
        ))


def _extract_lcp_element(audits: dict, result: LighthouseResult):
    """Extract what the LCP element is."""
    audit = audits.get("largest-contentful-paint-element", {})
    items = audit.get("details", {}).get("items", [])

    if items:
        node = items[0].get("node", {})
        result.lcp_element = node.get("nodeLabel", node.get("snippet", ""))


def _extract_diagnostics(audits: dict, result: LighthouseResult):
    """Extract high-level diagnostics."""
    audit = audits.get("diagnostics", {})
    items = audit.get("details", {}).get("items", [])

    if items:
        item = items[0]
        result.diagnostics = DiagnosticsInfo(
            total_requests=item.get("numRequests", 0),
            total_transfer_bytes=item.get("totalByteWeight", 0),
            total_resource_bytes=item.get("totalTaskTime", 0),
            dom_size=item.get("numDomElements", 0) if "numDomElements" in item else (
                audits.get("dom-size", {}).get("numericValue", 0)
            ),
            max_server_latency_ms=item.get("maxServerLatency", 0),
            max_rtt_ms=item.get("maxRtt", 0),
            num_scripts=item.get("numScripts", 0),
            num_stylesheets=item.get("numStylesheets", 0),
            num_fonts=item.get("numFonts", 0),
            num_tasks_over_10ms=item.get("numTasksOver10ms", 0),
            num_tasks_over_25ms=item.get("numTasksOver25ms", 0),
            num_tasks_over_50ms=item.get("numTasksOver50ms", 0),
            num_tasks_over_100ms=item.get("numTasksOver100ms", 0),
            num_tasks_over_500ms=item.get("numTasksOver500ms", 0),
        )
