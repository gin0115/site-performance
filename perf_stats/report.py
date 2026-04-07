"""Terminal and Markdown report output."""

import os
from datetime import datetime
from urllib.parse import urlparse
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .config import SCORE_GOOD, SCORE_OK
from .models import URLReport, LighthouseResult, CurlTiming, AssetBreakdown, WordPressInfo


console = Console()


def _format_bytes(size_bytes: int) -> str:
    """Format bytes into human-readable string."""
    if not size_bytes:
        return "0 B"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def _format_ms(ms: float) -> str:
    """Format milliseconds into human-readable string."""
    if ms is None:
        return "N/A"
    if ms < 1000:
        return f"{ms:.0f}ms"
    return f"{ms / 1000:.2f}s"


def _short_url(url: str, max_len: int = 60) -> str:
    """Shorten a URL for display."""
    if len(url) <= max_len:
        return url
    parsed = urlparse(url)
    path = parsed.path
    if len(path) > 30:
        path = "..." + path[-27:]
    return f"{parsed.netloc}{path}"


def _score_color(score: float) -> str:
    """Get Rich color for a Lighthouse score."""
    if score is None:
        return "dim"
    if score >= SCORE_GOOD:
        return "green"
    if score >= SCORE_OK:
        return "yellow"
    return "red"


def _score_str(score: float) -> Text:
    """Format a score with colour."""
    if score is None:
        return Text("N/A", style="dim")
    return Text(str(int(score)), style=_score_color(score))


def _score_emoji(score: float) -> str:
    """Get markdown emoji for score (for markdown report)."""
    if score is None:
        return ""
    if score >= SCORE_GOOD:
        return "🟢"
    if score >= SCORE_OK:
        return "🟡"
    return "🔴"


def _get_first_lighthouse(report: URLReport):
    """Get the first lighthouse result that has data."""
    for vr in report.viewports:
        if vr.lighthouse and vr.lighthouse.performance_score is not None:
            return vr.lighthouse
    return None


# =============================================================================
# TERMINAL REPORT
# =============================================================================

def print_terminal_report(reports: list):
    """Print a rich terminal report for all URLs."""
    console.print()

    for report in reports:
        _print_url_header(report)
        _print_redirect_chain(report)
        _print_protocol_info(report)
        _print_security_headers(report)
        _print_lighthouse_table(report)
        _print_cwv_table(report)
        _print_diagnostics_panel(report)
        _print_lcp_element(report)
        _print_network_waterfall(report)
        _print_render_blocking_table(report)
        _print_critical_chains(report)
        _print_main_thread_table(report)
        _print_bootup_table(report)
        _print_unused_code_table(report)
        _print_third_party_table(report)
        _print_layout_shifts(report)
        _print_curl_table(report)
        _print_assets_table(report)
        _print_image_audit(report)
        _print_compression_audit(report)
        _print_cache_policy(report)
        if report.wordpress and report.wordpress.is_wordpress:
            _print_wordpress_panel(report)
        console.print()


def _print_url_header(report: URLReport):
    """Print URL header panel."""
    console.print(Panel(
        f"[bold cyan]{report.url}[/bold cyan]\n"
        f"[dim]Tested: {report.timestamp}[/dim]",
        title="[bold]Performance Report[/bold]",
        border_style="cyan",
    ))


def _print_redirect_chain(report: URLReport):
    """Print redirect chain if any."""
    if not report.redirects or report.redirects.total_redirects == 0:
        return

    lines = []
    for i, entry in enumerate(report.redirects.chain):
        lines.append(f"  [dim]{i + 1}.[/dim] [cyan]{entry.url}[/cyan] [yellow]-> {entry.status_code}[/yellow]")
    lines.append(f"  [dim]{len(report.redirects.chain) + 1}.[/dim] [green]{report.redirects.final_url}[/green] [dim](final)[/dim]")

    console.print(Panel(
        "\n".join(lines),
        title=f"[bold]Redirect Chain ({report.redirects.total_redirects} hops)[/bold]",
        border_style="yellow",
    ))


def _print_protocol_info(report: URLReport):
    """Print protocol detection info."""
    if not report.protocol or not report.protocol.protocol:
        return

    p = report.protocol
    proto_color = "green" if p.protocol in ("h2", "h3") else "yellow" if p.protocol == "http/1.1" else "red"

    lines = []
    lines.append(f"  Protocol: [{proto_color}]{p.protocol}[/{proto_color}]")
    if p.tls_version:
        tls_color = "green" if "1.3" in p.tls_version else "yellow"
        lines.append(f"  TLS: [{tls_color}]{p.tls_version}[/{tls_color}]")
    lines.append(f"  HTTP/2: {'[green]yes[/green]' if p.supports_h2 else '[red]no[/red]'}")
    lines.append(f"  HTTP/3: {'[green]yes[/green]' if p.supports_h3 else '[dim]no[/dim]'}")
    if p.alpn:
        lines.append(f"  [dim]Alt-Svc: {p.alpn[:80]}[/dim]")

    console.print(Panel(
        "\n".join(lines),
        title="[bold]Protocol & TLS[/bold]",
        border_style="blue",
    ))


def _print_security_headers(report: URLReport):
    """Print security headers audit."""
    if not report.security:
        return

    sec = report.security
    score_color = "green" if sec.score >= 70 else "yellow" if sec.score >= 40 else "red"

    table = Table(
        title=f"Security Headers (Score: [{score_color}]{sec.score}%[/{score_color}])",
        show_header=True, header_style="bold",
    )
    table.add_column("Header", style="cyan")
    table.add_column("Status", justify="center", width=8)
    table.add_column("Value", max_width=40, no_wrap=True)
    table.add_column("Note")

    for h in sec.headers:
        if h.rating == "good":
            status = "[green]PASS[/green]"
        elif h.rating == "warn":
            status = "[yellow]WARN[/yellow]"
        elif h.rating == "info":
            status = "[blue]INFO[/blue]"
        else:
            status = "[red]FAIL[/red]"

        value_display = h.value[:40] if h.value else "[dim]-[/dim]"

        table.add_row(h.header, status, value_display, h.note)

    console.print(table)


def _print_image_audit(report: URLReport):
    """Print image optimisation audit."""
    if not report.image_audit or report.image_audit.total_images == 0:
        return

    ia = report.image_audit
    table = Table(title="Image Format Audit", show_header=True, header_style="bold")
    table.add_column("Image", style="cyan", max_width=50, no_wrap=True)
    table.add_column("Format", justify="center")
    table.add_column("Size", justify="right")
    table.add_column("Modern?", justify="center")
    table.add_column("Potential Savings", justify="right")

    for img in sorted(ia.images, key=lambda x: x.size_bytes, reverse=True):
        modern_str = "[green]yes[/green]" if img.is_modern_format else "[yellow]no[/yellow]"
        savings = _format_bytes(img.could_save_bytes) if img.could_save_bytes > 0 else "[dim]-[/dim]"
        table.add_row(
            _short_url(img.url),
            img.format.upper(),
            _format_bytes(img.size_bytes),
            modern_str,
            savings,
        )

    console.print(table)
    console.print(
        f"  [bold]Summary:[/bold] {ia.modern_format_count} modern, {ia.legacy_format_count} legacy"
        f" | Total: {_format_bytes(ia.total_image_bytes)}"
        + (f" | [yellow]Potential savings: {_format_bytes(ia.potential_savings_bytes)}[/yellow]" if ia.potential_savings_bytes > 0 else "")
    )


def _print_compression_audit(report: URLReport):
    """Print compression audit."""
    if not report.compression:
        return

    c = report.compression
    if c.uncompressed_count == 0:
        console.print(f"  [green]Compression: All {c.total_checked} resources compressed ({c.page_encoding})[/green]")
        return

    table = Table(title="Uncompressed Resources", show_header=True, header_style="bold")
    table.add_column("Resource", style="cyan", max_width=60, no_wrap=True)
    table.add_column("Size", justify="right")

    for res in c.uncompressed_resources:
        table.add_row(
            _short_url(res.url),
            _format_bytes(res.original_size) if res.original_size > 0 else "[dim]unknown[/dim]",
        )

    console.print(table)
    console.print(f"  [red]{c.uncompressed_count} of {c.total_checked} resources not compressed[/red]")


def _print_cache_policy(report: URLReport):
    """Print cache policy audit."""
    if not report.cache_policy or report.cache_policy.total_checked == 0:
        return

    cp = report.cache_policy

    # Only show problematic entries to keep output clean
    bad_entries = [e for e in cp.entries if e.rating in ("bad", "warn")]

    if not bad_entries:
        console.print(f"  [green]Cache: All {cp.total_checked} assets have good cache policies[/green]")
        return

    table = Table(title="Cache Policy Issues", show_header=True, header_style="bold")
    table.add_column("Resource", style="cyan", max_width=50, no_wrap=True)
    table.add_column("Cache-Control", max_width=30)
    table.add_column("Max-Age", justify="right")
    table.add_column("Rating", justify="center")

    for entry in bad_entries:
        if entry.rating == "bad":
            rating_str = "[red]BAD[/red]"
        else:
            rating_str = "[yellow]WARN[/yellow]"

        max_age_str = _format_cache_duration(entry.max_age_seconds)

        table.add_row(
            _short_url(entry.url),
            entry.cache_control[:30] if entry.cache_control else "[dim]-[/dim]",
            max_age_str,
            rating_str,
        )

    console.print(table)
    console.print(
        f"  [bold]Summary:[/bold] {cp.cached_count} cached, {cp.uncached_count} uncached"
        + (f", [yellow]{cp.short_cache_count} short cache (<1 day)[/yellow]" if cp.short_cache_count > 0 else "")
    )


def _format_cache_duration(seconds: int) -> str:
    """Format cache max-age into human readable."""
    if seconds < 0:
        return "[dim]not set[/dim]"
    if seconds == 0:
        return "[red]0[/red]"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    if seconds < 604800:
        return f"{seconds // 86400}d"
    if seconds < 31536000:
        return f"{seconds // 604800}w"
    return f"{seconds // 31536000}y"


def _print_lighthouse_table(report: URLReport):
    """Print Lighthouse scores table."""
    has_lighthouse = any(
        vr.lighthouse and vr.lighthouse.performance_score is not None
        for vr in report.viewports
    )
    if not has_lighthouse:
        console.print("[dim]  Lighthouse scores: skipped (no API key or API unavailable)[/dim]")
        return

    table = Table(title="Lighthouse Scores", show_header=True, header_style="bold")
    table.add_column("Viewport", style="cyan")
    table.add_column("Performance", justify="center")
    table.add_column("Accessibility", justify="center")
    table.add_column("SEO", justify="center")
    table.add_column("Best Practices", justify="center")

    for vr in report.viewports:
        lh = vr.lighthouse
        if lh and lh.performance_score is not None:
            note = " *" if vr.viewport_name == "tablet" else ""
            table.add_row(
                f"{vr.viewport_name}{note}",
                _score_str(lh.performance_score),
                _score_str(lh.accessibility_score),
                _score_str(lh.seo_score),
                _score_str(lh.best_practices_score),
            )

    console.print(table)
    has_tablet = any(vr.viewport_name == "tablet" for vr in report.viewports)
    if has_tablet:
        console.print("[dim]  * Tablet uses MOBILE strategy (closest PSI match)[/dim]")


def _print_cwv_table(report: URLReport):
    """Print Core Web Vitals table."""
    has_cwv = any(
        vr.lighthouse and vr.lighthouse.lcp_ms is not None
        for vr in report.viewports
    )
    if not has_cwv:
        return

    table = Table(title="Core Web Vitals", show_header=True, header_style="bold")
    table.add_column("Viewport", style="cyan")
    table.add_column("LCP", justify="center")
    table.add_column("FID", justify="center")
    table.add_column("CLS", justify="center")
    table.add_column("TTFB", justify="center")
    table.add_column("Speed Index", justify="center")
    table.add_column("TBT", justify="center")

    for vr in report.viewports:
        lh = vr.lighthouse
        if lh and lh.lcp_ms is not None:
            table.add_row(
                vr.viewport_name,
                _format_ms(lh.lcp_ms),
                _format_ms(lh.fid_ms),
                f"{lh.cls:.3f}" if lh.cls is not None else "N/A",
                _format_ms(lh.ttfb_ms),
                _format_ms(lh.si_ms),
                _format_ms(lh.tbt_ms),
            )

    console.print(table)


def _print_diagnostics_panel(report: URLReport):
    """Print high-level diagnostics."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.diagnostics:
        return

    d = lh.diagnostics
    lines = []
    lines.append(f"  Total requests: [bold]{d.total_requests}[/bold]")
    lines.append(f"  Total transfer size: [bold]{_format_bytes(d.total_transfer_bytes)}[/bold]")
    lines.append(f"  DOM elements: [bold]{d.dom_size}[/bold]")
    lines.append(f"  Scripts: {d.num_scripts}  |  Stylesheets: {d.num_stylesheets}  |  Fonts: {d.num_fonts}")
    lines.append(f"  Max server latency: {_format_ms(d.max_server_latency_ms)}  |  Max RTT: {_format_ms(d.max_rtt_ms)}")

    if d.num_tasks_over_50ms > 0 or d.num_tasks_over_100ms > 0 or d.num_tasks_over_500ms > 0:
        task_parts = []
        if d.num_tasks_over_50ms:
            task_parts.append(f">50ms: {d.num_tasks_over_50ms}")
        if d.num_tasks_over_100ms:
            task_parts.append(f">100ms: {d.num_tasks_over_100ms}")
        if d.num_tasks_over_500ms:
            task_parts.append(f"[red]>500ms: {d.num_tasks_over_500ms}[/red]")
        lines.append(f"  Long tasks: {' | '.join(task_parts)}")

    console.print(Panel(
        "\n".join(lines),
        title="[bold]Page Diagnostics[/bold]",
        border_style="blue",
    ))


def _print_lcp_element(report: URLReport):
    """Print what the LCP element is."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.lcp_element:
        return

    console.print(f"  [bold]LCP Element:[/bold] {lh.lcp_element}")


def _print_network_waterfall(report: URLReport):
    """Print network request waterfall."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.network_requests:
        return

    table = Table(title="Network Waterfall", show_header=True, header_style="bold")
    table.add_column("#", style="dim", justify="right", width=4)
    table.add_column("Resource", style="cyan", max_width=55, no_wrap=True)
    table.add_column("Type", justify="center", width=10)
    table.add_column("Size", justify="right", width=10)
    table.add_column("Time", justify="right", width=10)
    table.add_column("Start", justify="right", width=10)
    table.add_column("Priority", justify="center", width=8)

    for i, req in enumerate(lh.network_requests, 1):
        duration = req.end_time_ms - req.start_time_ms if req.end_time_ms > 0 else 0

        # Colour by resource type
        type_style = {
            "Document": "bold white",
            "Script": "yellow",
            "Stylesheet": "magenta",
            "Image": "green",
            "Font": "cyan",
            "XHR": "blue",
            "Fetch": "blue",
            "Other": "dim",
        }.get(req.resource_type, "dim")

        # Colour priority
        priority_style = {
            "VeryHigh": "bold red",
            "High": "red",
            "Medium": "yellow",
            "Low": "dim",
            "VeryLow": "dim",
        }.get(req.priority, "dim")

        table.add_row(
            str(i),
            _short_url(req.url),
            Text(req.resource_type, style=type_style),
            _format_bytes(req.transfer_size_bytes),
            _format_ms(duration),
            _format_ms(req.start_time_ms),
            Text(req.priority, style=priority_style),
        )

    console.print(table)
    console.print(f"  [dim]{len(lh.network_requests)} requests total[/dim]")


def _print_render_blocking_table(report: URLReport):
    """Print render-blocking resources."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.render_blocking_resources:
        return

    table = Table(title="Render-Blocking Resources", show_header=True, header_style="bold")
    table.add_column("Resource", style="cyan", max_width=65, no_wrap=True)
    table.add_column("Size", justify="right")
    table.add_column("Wasted Time", justify="right", style="red")

    total_wasted = 0
    for rb in lh.render_blocking_resources:
        total_wasted += rb.wasted_ms
        table.add_row(
            _short_url(rb.url),
            _format_bytes(rb.total_bytes),
            _format_ms(rb.wasted_ms),
        )

    console.print(table)
    if total_wasted > 0:
        console.print(f"  [red]Total render-blocking time: {_format_ms(total_wasted)}[/red]")


def _print_critical_chains(report: URLReport):
    """Print critical request chains."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.critical_request_chains:
        return

    lines = []
    for chain in lh.critical_request_chains:
        indent = "  " * chain.depth
        duration = chain.end_time_ms - chain.start_time_ms if chain.end_time_ms > 0 else 0
        size_str = _format_bytes(chain.transfer_size_bytes) if chain.transfer_size_bytes else ""
        time_str = _format_ms(duration) if duration > 0 else ""
        detail = f" ({size_str}, {time_str})" if size_str or time_str else ""
        lines.append(f"  {indent}[cyan]{_short_url(chain.url, 50)}[/cyan]{detail}")

    console.print(Panel(
        "\n".join(lines),
        title="[bold]Critical Request Chains[/bold]",
        border_style="red",
    ))


def _print_main_thread_table(report: URLReport):
    """Print main thread work breakdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.main_thread_breakdown:
        return

    table = Table(title="Main Thread Work Breakdown", show_header=True, header_style="bold")
    table.add_column("Category", style="cyan")
    table.add_column("Time", justify="right")
    table.add_column("", width=30)

    total = sum(m.time_ms for m in lh.main_thread_breakdown)

    for entry in lh.main_thread_breakdown:
        pct = (entry.time_ms / total * 100) if total > 0 else 0
        bar_len = int(pct / 100 * 30)
        bar = "[yellow]" + "█" * bar_len + "[/yellow]" + "░" * (30 - bar_len)
        table.add_row(
            entry.category,
            _format_ms(entry.time_ms),
            Text.from_markup(f"{bar} {pct:.0f}%"),
        )

    console.print(table)
    console.print(f"  [bold]Total main thread time: {_format_ms(total)}[/bold]")


def _print_bootup_table(report: URLReport):
    """Print JS bootup/execution time."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.bootup_time:
        return

    table = Table(title="JS Bootup Time (by script)", show_header=True, header_style="bold")
    table.add_column("Script", style="cyan", max_width=55, no_wrap=True)
    table.add_column("Total", justify="right")
    table.add_column("Scripting", justify="right")
    table.add_column("Parse", justify="right")

    # Show top entries (sorted by total, already significant ones from API)
    for entry in lh.bootup_time[:15]:
        table.add_row(
            _short_url(entry.url),
            _format_ms(entry.total_ms),
            _format_ms(entry.scripting_ms),
            _format_ms(entry.script_parse_ms),
        )

    console.print(table)
    if len(lh.bootup_time) > 15:
        console.print(f"  [dim]... and {len(lh.bootup_time) - 15} more scripts[/dim]")


def _print_unused_code_table(report: URLReport):
    """Print unused CSS and JS."""
    lh = _get_first_lighthouse(report)
    if not lh:
        return

    all_unused = lh.unused_css + lh.unused_js
    if not all_unused:
        return

    table = Table(title="Unused Code (potential savings)", show_header=True, header_style="bold")
    table.add_column("Resource", style="cyan", max_width=50, no_wrap=True)
    table.add_column("Type", justify="center")
    table.add_column("Total", justify="right")
    table.add_column("Wasted", justify="right", style="red")
    table.add_column("% Unused", justify="right", style="yellow")

    total_wasted = 0
    for item in sorted(all_unused, key=lambda x: x.wasted_bytes, reverse=True):
        total_wasted += item.wasted_bytes
        table.add_row(
            _short_url(item.url),
            item.code_type.upper(),
            _format_bytes(item.total_bytes),
            _format_bytes(item.wasted_bytes),
            f"{item.wasted_percent:.0f}%",
        )

    console.print(table)
    console.print(f"  [red]Total potential savings: {_format_bytes(total_wasted)}[/red]")


def _print_third_party_table(report: URLReport):
    """Print third-party script impact."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.third_party_summary:
        return

    table = Table(title="Third-Party Impact", show_header=True, header_style="bold")
    table.add_column("Entity", style="cyan")
    table.add_column("Transfer Size", justify="right")
    table.add_column("Blocking Time", justify="right", style="red")
    table.add_column("Main Thread", justify="right")

    for tp in sorted(lh.third_party_summary, key=lambda x: x.blocking_time_ms, reverse=True):
        table.add_row(
            tp.entity,
            _format_bytes(tp.transfer_size_bytes),
            _format_ms(tp.blocking_time_ms),
            _format_ms(tp.main_thread_time_ms),
        )

    console.print(table)


def _print_layout_shifts(report: URLReport):
    """Print layout shift elements."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.layout_shift_elements:
        return

    table = Table(title="Layout Shift Elements (CLS contributors)", show_header=True, header_style="bold")
    table.add_column("Element", style="cyan")
    table.add_column("Shift Score", justify="right", style="yellow")

    for el in lh.layout_shift_elements:
        table.add_row(el.node_label, f"{el.score:.4f}")

    console.print(table)


def _print_curl_table(report: URLReport):
    """Print curl timing table."""
    curl = None
    for vr in report.viewports:
        if vr.curl:
            curl = vr.curl
            break

    if not curl:
        return

    table = Table(title="Connection Timing (curl, median of 3 runs)", show_header=True, header_style="bold")
    table.add_column("Metric", style="cyan")
    table.add_column("Time", justify="right")

    table.add_row("DNS Lookup", _format_ms(curl.dns_lookup_ms))
    table.add_row("TCP Connect", _format_ms(curl.tcp_connect_ms))
    table.add_row("TLS Handshake", _format_ms(curl.tls_handshake_ms))
    table.add_row("TTFB", _format_ms(curl.ttfb_ms))
    table.add_row("[bold]Total[/bold]", f"[bold]{_format_ms(curl.total_ms)}[/bold]")

    console.print(table)


def _print_assets_table(report: URLReport):
    """Print asset breakdown table."""
    assets = None
    for vr in report.viewports:
        if vr.assets:
            assets = vr.assets
            break

    if not assets:
        return

    table = Table(title="Asset Breakdown", show_header=True, header_style="bold")
    table.add_column("Type", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Size", justify="right")

    table.add_row("JavaScript", str(assets.js_count), _format_bytes(assets.js_bytes))
    table.add_row("CSS", str(assets.css_count), _format_bytes(assets.css_bytes))
    table.add_row("Images", str(assets.img_count), _format_bytes(assets.img_bytes))
    table.add_row("Fonts", str(assets.font_count), _format_bytes(assets.font_bytes))
    table.add_row("Other", str(assets.other_count), _format_bytes(assets.other_bytes))
    table.add_row(
        "[bold]Total[/bold]",
        f"[bold]{assets.total_count}[/bold]",
        f"[bold]{_format_bytes(assets.total_bytes)}[/bold]",
    )

    if assets.failed_count > 0:
        console.print(f"  [dim]({assets.failed_count} assets could not be sized)[/dim]")

    console.print(table)


def _print_wordpress_panel(report: URLReport):
    """Print WordPress-specific information."""
    wp = report.wordpress
    lines = []

    if wp.generator_tag:
        lines.append(f"  Version: {wp.generator_tag}")
    if wp.theme:
        lines.append(f"  Theme: {wp.theme}")
    if wp.plugins_detected:
        lines.append(f"  Plugins detected ({len(wp.plugins_detected)}):")
        for plugin in wp.plugins_detected:
            lines.append(f"    - {plugin}")
    if wp.cdn_detected:
        lines.append(f"  CDN: {wp.cdn_detected}")
    if wp.has_caching:
        lines.append(f"  Cache headers: {', '.join(wp.cache_headers.keys())}")
    else:
        lines.append("  [yellow]No caching headers detected![/yellow]")

    lines.append(f"  WP assets loading: {wp.wp_asset_count}")

    rb_css = [r for r in wp.render_blocking_resources if r["type"] == "css"]
    rb_js = [r for r in wp.render_blocking_resources if r["type"] == "js"]
    lines.append(f"  Render-blocking: {len(rb_css)} CSS, {len(rb_js)} JS")

    console.print(Panel(
        "\n".join(lines),
        title="[bold]WordPress Details[/bold]",
        border_style="magenta",
    ))


# =============================================================================
# MARKDOWN REPORT
# =============================================================================

def _url_to_filename(url: str) -> str:
    """Convert a full URL into a filename-safe string.

    Includes domain, path, and query string so the filename
    uniquely identifies the exact URL that was tested.
    """
    import re
    parsed = urlparse(url)
    # Build from domain + path + query (skip scheme and fragment)
    name = parsed.netloc.split(":")[0]
    if parsed.path and parsed.path != "/":
        name += parsed.path
    if parsed.query:
        name += "?" + parsed.query
    # Obscure but filesystem-safe character replacements
    replacements = {
        ".": "·",
        "+": "×",
        "&": "µ",
        "=": "Ð",
        "@": "œ",
        "~": "¶",
        "/": "÷",
        "?": "¬",
        "#": "³",
        "%": "²",
    }
    for char, replacement in replacements.items():
        name = name.replace(char, replacement)
    # Anything else that's not alphanumeric or our replacements
    name = re.sub(r'[^a-zA-Z0-9_·×µÐœ¶÷¬³²-]', '-', name)
    # Collapse multiple dashes
    name = re.sub(r'-+', '-', name).strip('-')
    return name


def write_markdown_report(reports: list, output_dir: str) -> list:
    """Write one markdown report per URL.

    Returns:
        List of paths to generated report files.
    """
    os.makedirs(output_dir, exist_ok=True)
    paths = []

    for report in reports:
        url_slug = _url_to_filename(report.url)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        filename = f"{url_slug}_{timestamp}.md"
        filepath = os.path.join(output_dir, filename)

        lines = []
        lines.append(f"# Performance Report")
        lines.append(f"")
        lines.append(f"**URL:** {report.url}")
        lines.append(f"")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"")

        lines.extend(_md_url_report(report))

        lines.append("---")
        lines.append(f"*Generated by perf-stats v0.1.0*")

        with open(filepath, "w") as f:
            f.write("\n".join(lines))

        paths.append(filepath)

    return paths


def _md_url_report(report: URLReport) -> list:
    """Generate markdown lines for a single URL report."""
    lines = []
    lines.append(f"## {report.url}")
    lines.append(f"")
    lines.append(f"Tested: {report.timestamp}")
    lines.append(f"")

    lines.extend(_md_redirect_chain(report))
    lines.extend(_md_protocol(report))
    lines.extend(_md_security_headers(report))
    lines.extend(_md_lighthouse(report))
    lines.extend(_md_cwv(report))
    lines.extend(_md_diagnostics(report))
    lines.extend(_md_network_waterfall(report))
    lines.extend(_md_render_blocking(report))
    lines.extend(_md_critical_chains(report))
    lines.extend(_md_main_thread(report))
    lines.extend(_md_bootup(report))
    lines.extend(_md_unused_code(report))
    lines.extend(_md_third_party(report))
    lines.extend(_md_layout_shifts(report))
    lines.extend(_md_curl(report))
    lines.extend(_md_assets(report))
    lines.extend(_md_image_audit(report))
    lines.extend(_md_compression(report))
    lines.extend(_md_cache_policy(report))

    if report.wordpress and report.wordpress.is_wordpress:
        lines.extend(_md_wordpress(report))

    lines.append("")
    return lines


def _md_redirect_chain(report: URLReport) -> list:
    """Generate redirect chain markdown."""
    if not report.redirects or report.redirects.total_redirects == 0:
        return []

    lines = ["### Redirect Chain", ""]
    lines.append(f"**{report.redirects.total_redirects} redirect(s) detected**")
    lines.append("")
    for i, entry in enumerate(report.redirects.chain, 1):
        lines.append(f"{i}. `{entry.url}` -> **{entry.status_code}**")
    lines.append(f"{len(report.redirects.chain) + 1}. `{report.redirects.final_url}` (final)")
    lines.append("")
    return lines


def _md_protocol(report: URLReport) -> list:
    """Generate protocol info markdown."""
    if not report.protocol or not report.protocol.protocol:
        return []

    p = report.protocol
    lines = ["### Protocol & TLS", ""]
    lines.append("| Property | Value |")
    lines.append("|----------|-------|")
    lines.append(f"| Protocol | **{p.protocol}** |")
    if p.tls_version:
        lines.append(f"| TLS Version | {p.tls_version} |")
    lines.append(f"| HTTP/2 | {'Yes' if p.supports_h2 else 'No'} |")
    lines.append(f"| HTTP/3 | {'Yes' if p.supports_h3 else 'No'} |")
    if p.alpn:
        lines.append(f"| Alt-Svc | `{p.alpn[:80]}` |")
    lines.append("")
    return lines


def _md_security_headers(report: URLReport) -> list:
    """Generate security headers markdown."""
    if not report.security:
        return []

    sec = report.security
    emoji = "🟢" if sec.score >= 70 else "🟡" if sec.score >= 40 else "🔴"
    lines = [f"### Security Headers {emoji} Score: {sec.score}%", ""]
    lines.append("| Header | Status | Value | Note |")
    lines.append("|--------|:------:|-------|------|")

    for h in sec.headers:
        if h.rating == "good":
            status = "PASS"
        elif h.rating == "warn":
            status = "WARN"
        elif h.rating == "info":
            status = "INFO"
        else:
            status = "FAIL"

        value = f"`{h.value[:35]}`" if h.value else "-"
        lines.append(f"| {h.header} | {status} | {value} | {h.note} |")

    lines.append("")
    return lines


def _md_image_audit(report: URLReport) -> list:
    """Generate image audit markdown."""
    if not report.image_audit or report.image_audit.total_images == 0:
        return []

    ia = report.image_audit
    lines = ["### Image Format Audit", ""]
    lines.append(f"**{ia.modern_format_count} modern** / **{ia.legacy_format_count} legacy** formats")
    if ia.potential_savings_bytes > 0:
        lines.append(f" | Potential savings: **{_format_bytes(ia.potential_savings_bytes)}**")
    lines.append("")
    lines.append("| Image | Format | Size | Modern? | Potential Savings |")
    lines.append("|-------|:------:|-----:|:-------:|------------------:|")

    for img in sorted(ia.images, key=lambda x: x.size_bytes, reverse=True):
        modern = "Yes" if img.is_modern_format else "No"
        savings = _format_bytes(img.could_save_bytes) if img.could_save_bytes > 0 else "-"
        lines.append(
            f"| `{_short_url(img.url, 45)}` | {img.format.upper()} "
            f"| {_format_bytes(img.size_bytes)} | {modern} | {savings} |"
        )

    lines.append("")
    return lines


def _md_compression(report: URLReport) -> list:
    """Generate compression audit markdown."""
    if not report.compression:
        return []

    c = report.compression
    if c.uncompressed_count == 0:
        return [
            "### Compression", "",
            f"All {c.total_checked} resources compressed ({c.page_encoding})", "",
        ]

    lines = ["### Compression", ""]
    lines.append(f"Page encoding: **{c.page_encoding}**")
    lines.append(f"**{c.uncompressed_count} of {c.total_checked} resources not compressed**")
    lines.append("")
    lines.append("| Resource | Size |")
    lines.append("|----------|-----:|")

    for res in c.uncompressed_resources:
        size = _format_bytes(res.original_size) if res.original_size > 0 else "unknown"
        lines.append(f"| `{_short_url(res.url, 55)}` | {size} |")

    lines.append("")
    return lines


def _md_cache_policy(report: URLReport) -> list:
    """Generate cache policy markdown."""
    if not report.cache_policy or report.cache_policy.total_checked == 0:
        return []

    cp = report.cache_policy
    bad_entries = [e for e in cp.entries if e.rating in ("bad", "warn")]

    if not bad_entries:
        return [
            "### Cache Policy", "",
            f"All {cp.total_checked} assets have good cache policies.", "",
        ]

    lines = ["### Cache Policy", ""]
    lines.append(f"**{cp.cached_count} cached** / **{cp.uncached_count} uncached**")
    if cp.short_cache_count > 0:
        lines.append(f" | {cp.short_cache_count} with short cache (<1 day)")
    lines.append("")
    lines.append("| Resource | Cache-Control | Max-Age | Rating |")
    lines.append("|----------|---------------|--------:|:------:|")

    for entry in bad_entries:
        rating = "BAD" if entry.rating == "bad" else "WARN"
        max_age = _format_cache_duration_md(entry.max_age_seconds)
        cc = entry.cache_control[:30] if entry.cache_control else "-"
        lines.append(f"| `{_short_url(entry.url, 45)}` | `{cc}` | {max_age} | {rating} |")

    lines.append("")
    return lines


def _format_cache_duration_md(seconds: int) -> str:
    """Format cache max-age for markdown."""
    if seconds < 0:
        return "not set"
    if seconds == 0:
        return "0"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    if seconds < 604800:
        return f"{seconds // 86400}d"
    if seconds < 31536000:
        return f"{seconds // 604800}w"
    return f"{seconds // 31536000}y"


def _md_lighthouse(report: URLReport) -> list:
    """Generate Lighthouse scores markdown."""
    has_lighthouse = any(
        vr.lighthouse and vr.lighthouse.performance_score is not None
        for vr in report.viewports
    )
    if not has_lighthouse:
        return ["### Lighthouse Scores", "", "*Skipped (no API key or API unavailable)*", ""]

    lines = ["### Lighthouse Scores", ""]
    lines.append("| Viewport | Performance | Accessibility | SEO | Best Practices |")
    lines.append("|----------|:-----------:|:------------:|:---:|:--------------:|")

    for vr in report.viewports:
        lh = vr.lighthouse
        if lh and lh.performance_score is not None:
            note = " *" if vr.viewport_name == "tablet" else ""
            lines.append(
                f"| {vr.viewport_name}{note} "
                f"| {_score_emoji(lh.performance_score)} {_fmt_score(lh.performance_score)} "
                f"| {_score_emoji(lh.accessibility_score)} {_fmt_score(lh.accessibility_score)} "
                f"| {_score_emoji(lh.seo_score)} {_fmt_score(lh.seo_score)} "
                f"| {_score_emoji(lh.best_practices_score)} {_fmt_score(lh.best_practices_score)} |"
            )

    lines.append("")
    has_tablet = any(vr.viewport_name == "tablet" for vr in report.viewports)
    if has_tablet:
        lines.append("\\* *Tablet uses MOBILE strategy (closest PSI match)*")
        lines.append("")

    return lines


def _md_cwv(report: URLReport) -> list:
    """Generate Core Web Vitals markdown."""
    has_cwv = any(
        vr.lighthouse and vr.lighthouse.lcp_ms is not None
        for vr in report.viewports
    )
    if not has_cwv:
        return []

    lines = ["### Core Web Vitals", ""]
    lines.append("| Viewport | LCP | FID | CLS | TTFB | Speed Index | TBT |")
    lines.append("|----------|:---:|:---:|:---:|:----:|:-----------:|:---:|")

    for vr in report.viewports:
        lh = vr.lighthouse
        if lh and lh.lcp_ms is not None:
            cls_str = f"{lh.cls:.3f}" if lh.cls is not None else "N/A"
            lines.append(
                f"| {vr.viewport_name} "
                f"| {_format_ms(lh.lcp_ms)} "
                f"| {_format_ms(lh.fid_ms)} "
                f"| {cls_str} "
                f"| {_format_ms(lh.ttfb_ms)} "
                f"| {_format_ms(lh.si_ms)} "
                f"| {_format_ms(lh.tbt_ms)} |"
            )

    lines.append("")
    return lines


def _md_diagnostics(report: URLReport) -> list:
    """Generate diagnostics markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.diagnostics:
        return []

    d = lh.diagnostics
    lines = ["### Page Diagnostics", ""]
    lines.append("| Metric | Value |")
    lines.append("|--------|------:|")
    lines.append(f"| Total requests | {d.total_requests} |")
    lines.append(f"| Total transfer size | {_format_bytes(d.total_transfer_bytes)} |")
    lines.append(f"| DOM elements | {d.dom_size} |")
    lines.append(f"| Scripts | {d.num_scripts} |")
    lines.append(f"| Stylesheets | {d.num_stylesheets} |")
    lines.append(f"| Fonts | {d.num_fonts} |")
    lines.append(f"| Max server latency | {_format_ms(d.max_server_latency_ms)} |")
    lines.append(f"| Max RTT | {_format_ms(d.max_rtt_ms)} |")

    if d.num_tasks_over_50ms or d.num_tasks_over_100ms or d.num_tasks_over_500ms:
        lines.append(f"| Long tasks >50ms | {d.num_tasks_over_50ms} |")
        lines.append(f"| Long tasks >100ms | {d.num_tasks_over_100ms} |")
        lines.append(f"| Long tasks >500ms | {d.num_tasks_over_500ms} |")

    if lh.lcp_element:
        lines.append("")
        lines.append(f"**LCP Element:** `{lh.lcp_element}`")

    lines.append("")
    return lines


def _md_network_waterfall(report: URLReport) -> list:
    """Generate network waterfall markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.network_requests:
        return []

    lines = ["### Network Waterfall", ""]
    lines.append("| # | Resource | Type | Size | Time | Start | Priority |")
    lines.append("|--:|----------|:----:|-----:|-----:|------:|:--------:|")

    for i, req in enumerate(lh.network_requests, 1):
        duration = req.end_time_ms - req.start_time_ms if req.end_time_ms > 0 else 0
        lines.append(
            f"| {i} "
            f"| `{_short_url(req.url, 50)}` "
            f"| {req.resource_type} "
            f"| {_format_bytes(req.transfer_size_bytes)} "
            f"| {_format_ms(duration)} "
            f"| {_format_ms(req.start_time_ms)} "
            f"| {req.priority} |"
        )

    lines.append("")
    lines.append(f"*{len(lh.network_requests)} requests total*")
    lines.append("")
    return lines


def _md_render_blocking(report: URLReport) -> list:
    """Generate render-blocking resources markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.render_blocking_resources:
        return []

    lines = ["### Render-Blocking Resources", ""]
    lines.append("| Resource | Size | Wasted Time |")
    lines.append("|----------|-----:|------------:|")

    total_wasted = 0
    for rb in lh.render_blocking_resources:
        total_wasted += rb.wasted_ms
        lines.append(f"| `{_short_url(rb.url, 55)}` | {_format_bytes(rb.total_bytes)} | {_format_ms(rb.wasted_ms)} |")

    lines.append("")
    if total_wasted > 0:
        lines.append(f"**Total render-blocking time: {_format_ms(total_wasted)}**")
        lines.append("")
    return lines


def _md_critical_chains(report: URLReport) -> list:
    """Generate critical request chains markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.critical_request_chains:
        return []

    lines = ["### Critical Request Chains", ""]
    lines.append("```")
    for chain in lh.critical_request_chains:
        indent = "  " * chain.depth
        duration = chain.end_time_ms - chain.start_time_ms if chain.end_time_ms > 0 else 0
        size_str = _format_bytes(chain.transfer_size_bytes) if chain.transfer_size_bytes else ""
        time_str = _format_ms(duration) if duration > 0 else ""
        detail = f" ({size_str}, {time_str})" if size_str or time_str else ""
        lines.append(f"{indent}{_short_url(chain.url, 60)}{detail}")
    lines.append("```")
    lines.append("")
    return lines


def _md_main_thread(report: URLReport) -> list:
    """Generate main thread breakdown markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.main_thread_breakdown:
        return []

    total = sum(m.time_ms for m in lh.main_thread_breakdown)

    lines = ["### Main Thread Work Breakdown", ""]
    lines.append("| Category | Time | % |")
    lines.append("|----------|-----:|--:|")

    for entry in lh.main_thread_breakdown:
        pct = (entry.time_ms / total * 100) if total > 0 else 0
        lines.append(f"| {entry.category} | {_format_ms(entry.time_ms)} | {pct:.0f}% |")

    lines.append(f"| **Total** | **{_format_ms(total)}** | **100%** |")
    lines.append("")
    return lines


def _md_bootup(report: URLReport) -> list:
    """Generate JS bootup time markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.bootup_time:
        return []

    lines = ["### JS Bootup Time", ""]
    lines.append("| Script | Total | Scripting | Parse |")
    lines.append("|--------|------:|----------:|------:|")

    for entry in lh.bootup_time[:15]:
        lines.append(
            f"| `{_short_url(entry.url, 45)}` "
            f"| {_format_ms(entry.total_ms)} "
            f"| {_format_ms(entry.scripting_ms)} "
            f"| {_format_ms(entry.script_parse_ms)} |"
        )

    if len(lh.bootup_time) > 15:
        lines.append(f"| *... and {len(lh.bootup_time) - 15} more* | | | |")

    lines.append("")
    return lines


def _md_unused_code(report: URLReport) -> list:
    """Generate unused code markdown."""
    lh = _get_first_lighthouse(report)
    if not lh:
        return []

    all_unused = lh.unused_css + lh.unused_js
    if not all_unused:
        return []

    lines = ["### Unused Code (potential savings)", ""]
    lines.append("| Resource | Type | Total | Wasted | % Unused |")
    lines.append("|----------|:----:|------:|-------:|---------:|")

    total_wasted = 0
    for item in sorted(all_unused, key=lambda x: x.wasted_bytes, reverse=True):
        total_wasted += item.wasted_bytes
        lines.append(
            f"| `{_short_url(item.url, 45)}` "
            f"| {item.code_type.upper()} "
            f"| {_format_bytes(item.total_bytes)} "
            f"| {_format_bytes(item.wasted_bytes)} "
            f"| {item.wasted_percent:.0f}% |"
        )

    lines.append("")
    lines.append(f"**Total potential savings: {_format_bytes(total_wasted)}**")
    lines.append("")
    return lines


def _md_third_party(report: URLReport) -> list:
    """Generate third-party impact markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.third_party_summary:
        return []

    lines = ["### Third-Party Impact", ""]
    lines.append("| Entity | Transfer Size | Blocking Time | Main Thread |")
    lines.append("|--------|-------------:|--------------:|------------:|")

    for tp in sorted(lh.third_party_summary, key=lambda x: x.blocking_time_ms, reverse=True):
        lines.append(
            f"| {tp.entity} "
            f"| {_format_bytes(tp.transfer_size_bytes)} "
            f"| {_format_ms(tp.blocking_time_ms)} "
            f"| {_format_ms(tp.main_thread_time_ms)} |"
        )

    lines.append("")
    return lines


def _md_layout_shifts(report: URLReport) -> list:
    """Generate layout shift elements markdown."""
    lh = _get_first_lighthouse(report)
    if not lh or not lh.layout_shift_elements:
        return []

    lines = ["### Layout Shift Elements", ""]
    lines.append("| Element | Shift Score |")
    lines.append("|---------|------------:|")

    for el in lh.layout_shift_elements:
        lines.append(f"| `{el.node_label}` | {el.score:.4f} |")

    lines.append("")
    return lines


def _md_curl(report: URLReport) -> list:
    """Generate curl timing markdown."""
    curl = None
    for vr in report.viewports:
        if vr.curl:
            curl = vr.curl
            break

    if not curl:
        return []

    lines = ["### Connection Timing", ""]
    lines.append("*Median of 3 curl runs*")
    lines.append("")
    lines.append("| Metric | Time |")
    lines.append("|--------|-----:|")
    lines.append(f"| DNS Lookup | {_format_ms(curl.dns_lookup_ms)} |")
    lines.append(f"| TCP Connect | {_format_ms(curl.tcp_connect_ms)} |")
    lines.append(f"| TLS Handshake | {_format_ms(curl.tls_handshake_ms)} |")
    lines.append(f"| TTFB | {_format_ms(curl.ttfb_ms)} |")
    lines.append(f"| **Total** | **{_format_ms(curl.total_ms)}** |")
    lines.append("")
    return lines


def _md_assets(report: URLReport) -> list:
    """Generate asset breakdown markdown."""
    assets = None
    for vr in report.viewports:
        if vr.assets:
            assets = vr.assets
            break

    if not assets:
        return []

    lines = ["### Asset Breakdown", ""]
    lines.append("| Type | Count | Size |")
    lines.append("|------|------:|-----:|")
    lines.append(f"| JavaScript | {assets.js_count} | {_format_bytes(assets.js_bytes)} |")
    lines.append(f"| CSS | {assets.css_count} | {_format_bytes(assets.css_bytes)} |")
    lines.append(f"| Images | {assets.img_count} | {_format_bytes(assets.img_bytes)} |")
    lines.append(f"| Fonts | {assets.font_count} | {_format_bytes(assets.font_bytes)} |")
    lines.append(f"| Other | {assets.other_count} | {_format_bytes(assets.other_bytes)} |")
    lines.append(f"| **Total** | **{assets.total_count}** | **{_format_bytes(assets.total_bytes)}** |")

    if assets.failed_count > 0:
        lines.append(f"")
        lines.append(f"*{assets.failed_count} assets could not be sized*")

    lines.append("")
    return lines


def _md_wordpress(report: URLReport) -> list:
    """Generate WordPress details markdown."""
    wp = report.wordpress
    lines = ["### WordPress Details", ""]

    if wp.generator_tag:
        lines.append(f"- **Version:** {wp.generator_tag}")
    if wp.theme:
        lines.append(f"- **Theme:** {wp.theme}")
    if wp.cdn_detected:
        lines.append(f"- **CDN:** {wp.cdn_detected}")
    if wp.has_caching:
        lines.append(f"- **Cache headers:** {', '.join(wp.cache_headers.keys())}")
    else:
        lines.append(f"- **Caching:** ⚠️ No caching headers detected")

    lines.append(f"- **WP assets loading:** {wp.wp_asset_count}")

    rb_css = [r for r in wp.render_blocking_resources if r["type"] == "css"]
    rb_js = [r for r in wp.render_blocking_resources if r["type"] == "js"]
    lines.append(f"- **Render-blocking resources:** {len(rb_css)} CSS, {len(rb_js)} JS")

    if wp.plugins_detected:
        lines.append(f"")
        lines.append(f"**Plugins detected ({len(wp.plugins_detected)}):**")
        for plugin in wp.plugins_detected:
            lines.append(f"- {plugin}")

    lines.append("")
    return lines


def _fmt_score(score) -> str:
    """Format a score for markdown."""
    if score is None:
        return "N/A"
    return str(int(score))
