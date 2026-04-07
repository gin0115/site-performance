"""CLI entry point for perf-stats."""

import sys
import time
from dataclasses import replace
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

from dotenv import load_dotenv
load_dotenv()

import typer
import requests
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import VIEWPORTS, REQUEST_TIMEOUT
from .models import URLReport, ViewportResult, LighthouseResult
from .lighthouse import run_lighthouse
from .curl_timing import run_curl_timing
from .assets import analyze_assets
from .wordpress import detect_wordpress
from .security import audit_security_headers
from .protocol import detect_protocol
from .images import audit_images
from .compression import audit_compression
from .caching import audit_cache_policy
from .redirects import detect_redirects
from .report import print_terminal_report, write_markdown_report
from .export import write_json_report

app = typer.Typer(
    name="perf-stats",
    help="Website performance profiler — Lighthouse, curl timing, asset analysis & WordPress detection.",
    add_completion=False,
)
console = Console()


def _validate_url(url: str) -> str:
    """Ensure URL has a scheme and is valid."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)
    if not parsed.netloc:
        console.print(f"[red]Invalid URL: {url}[/red]")
        raise typer.Exit(1)

    return url


@app.command()
def main(
    urls: list[str] = typer.Argument(..., help="One or more URLs to profile"),
    api_key: Optional[str] = typer.Option(
        None, "--key", "-k",
        envvar="PSI_API_KEY",
        help="PageSpeed Insights API key (free from Google Cloud Console)",
    ),
    viewports: list[str] = typer.Option(
        ["mobile", "tablet", "desktop"],
        "--viewport", "-v",
        help="Viewport sizes to test (mobile, tablet, desktop)",
    ),
    output_dir: str = typer.Option(
        "reports",
        "--output", "-o",
        help="Directory for markdown reports",
    ),
    skip_lighthouse: bool = typer.Option(
        False,
        "--skip-lighthouse",
        help="Skip Lighthouse (run only curl + asset analysis)",
    ),
    skip_assets: bool = typer.Option(
        False,
        "--skip-assets",
        help="Skip asset analysis",
    ),
    runs: int = typer.Option(
        1,
        "--runs", "-r",
        help="Number of times to profile each URL",
    ),
    delay: int = typer.Option(
        5,
        "--delay", "-d",
        help="Seconds to wait between runs",
    ),
):
    """Profile one or more websites for performance."""
    # Validate URLs
    validated_urls = [_validate_url(u) for u in urls]

    # Validate viewports
    for v in viewports:
        if v not in VIEWPORTS:
            console.print(f"[red]Unknown viewport: {v}. Choose from: {', '.join(VIEWPORTS.keys())}[/red]")
            raise typer.Exit(1)

    if not api_key and not skip_lighthouse:
        console.print(
            "[yellow]No PSI API key provided. Lighthouse scores will be skipped.[/yellow]\n"
            "[yellow]Get a free key: https://console.cloud.google.com/apis/credentials[/yellow]\n"
            "[yellow]Then run with: --key YOUR_KEY  or set PSI_API_KEY env var[/yellow]\n"
            "[yellow]Use --skip-lighthouse to suppress this warning.[/yellow]\n"
        )
        skip_lighthouse = True

    total_runs = max(1, runs)

    for run_num in range(1, total_runs + 1):
        if total_runs > 1:
            console.print(f"\n[bold]{'=' * 60}[/bold]")
            console.print(f"[bold]  Run {run_num} of {total_runs}[/bold]")
            console.print(f"[bold]{'=' * 60}[/bold]")

        reports = []

        for url in validated_urls:
            report = _profile_url(
                url=url,
                viewports=viewports,
                api_key=api_key,
                skip_lighthouse=skip_lighthouse,
                skip_assets=skip_assets,
            )
            reports.append(report)

        # Output
        print_terminal_report(reports)

        md_paths = write_markdown_report(reports, output_dir)
        for md_path in md_paths:
            console.print(f"\n[green]Markdown report saved to:[/green] {md_path}")

        json_paths = write_json_report(reports, output_dir)
        for json_path in json_paths:
            console.print(f"[green]JSON report saved to:[/green] {json_path}")

        # Sleep between runs (not after the last one)
        if run_num < total_runs:
            console.print(f"\n[dim]Waiting {delay}s before next run...[/dim]")
            time.sleep(delay)


def _profile_url(
    url: str,
    viewports: list[str],
    api_key: str = None,
    skip_lighthouse: bool = False,
    skip_assets: bool = False,
) -> URLReport:
    """Profile a single URL across all viewports."""
    report = URLReport(
        url=url,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    console.print(f"\n[bold cyan]Profiling {url}...[/bold cyan]")

    # Fetch the page HTML once (reuse for assets + WP detection)
    html = None
    response_headers = {}
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True, headers={
            "User-Agent": "Mozilla/5.0 (compatible; perf-stats/0.1)"
        })
        html = resp.text
        response_headers = dict(resp.headers)
        report.response_headers = response_headers
    except Exception as e:
        console.print(f"  [red]Failed to fetch page: {e}[/red]")

    # WordPress detection
    if html:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            progress.add_task("Checking for WordPress...", total=None)
            report.wordpress = detect_wordpress(html, response_headers, url)

        if report.wordpress.is_wordpress:
            console.print("  [magenta]WordPress detected[/magenta]")

    # Redirect chain detection
    with Progress(
        SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
        console=console, transient=True,
    ) as progress:
        progress.add_task("Checking redirect chain...", total=None)
        report.redirects = detect_redirects(url)

    if report.redirects.total_redirects > 0:
        console.print(f"  Redirects: [yellow]{report.redirects.total_redirects} hops[/yellow]")
    else:
        console.print(f"  Redirects: [green]none[/green]")

    # Security headers audit
    if response_headers:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            progress.add_task("Auditing security headers...", total=None)
            report.security = audit_security_headers(response_headers)

        console.print(f"  Security headers: [{'green' if report.security.score >= 70 else 'yellow' if report.security.score >= 40 else 'red'}]{report.security.score}%[/{'green' if report.security.score >= 70 else 'yellow' if report.security.score >= 40 else 'red'}] ({report.security.total_present}/{report.security.total_checked})")

    # Protocol detection
    with Progress(
        SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
        console=console, transient=True,
    ) as progress:
        progress.add_task("Detecting HTTP protocol...", total=None)
        report.protocol = detect_protocol(url)

    console.print(f"  Protocol: [bold]{report.protocol.protocol}[/bold]" +
                  (f" [dim](H3: {'yes' if report.protocol.supports_h3 else 'no'})[/dim]" if report.protocol.protocol else "") +
                  (f" [dim]TLS: {report.protocol.tls_version}[/dim]" if report.protocol.tls_version else ""))

    # Run curl timing (viewport-independent, do once)
    curl_result = None
    with Progress(
        SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
        console=console, transient=True,
    ) as progress:
        progress.add_task("Running curl timing (3 runs)...", total=None)
        curl_result = run_curl_timing(url)

    console.print(f"  Curl timing: [green]done[/green] ({_format_ms(curl_result.total_ms)})")

    # Run asset analysis (viewport-independent, do once)
    assets_result = None
    if not skip_assets and html:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            progress.add_task("Analyzing assets...", total=None)
            assets_result = analyze_assets(url, html=html)

        console.print(f"  Assets: [green]done[/green] ({assets_result.total_count} found)")

    # Image optimisation audit
    if assets_result and assets_result.img_count > 0:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            progress.add_task("Auditing image formats...", total=None)
            report.image_audit = audit_images(assets_result)

        modern = report.image_audit.modern_format_count
        legacy = report.image_audit.legacy_format_count
        console.print(f"  Images: [green]{modern} modern[/green], [{'yellow' if legacy > 0 else 'green'}]{legacy} legacy[/{'yellow' if legacy > 0 else 'green'}] format")
        if report.image_audit.potential_savings_bytes > 0:
            from .report import _format_bytes
            console.print(f"  [yellow]Potential image savings: {_format_bytes(report.image_audit.potential_savings_bytes)}[/yellow]")

    # Compression audit
    if response_headers:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            progress.add_task("Checking compression...", total=None)
            report.compression = audit_compression(url, response_headers, assets_result)

        console.print(f"  Compression: page={report.compression.page_encoding}" +
                      (f", [red]{report.compression.uncompressed_count} uncompressed[/red]" if report.compression.uncompressed_count > 0 else " [green]all compressed[/green]"))

    # Cache policy audit
    if assets_result and assets_result.total_count > 0:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            progress.add_task("Auditing cache policies...", total=None)
            report.cache_policy = audit_cache_policy(assets_result)

        if report.cache_policy.uncached_count > 0:
            console.print(f"  Cache: [red]{report.cache_policy.uncached_count} uncached[/red], [green]{report.cache_policy.cached_count} cached[/green]")
        else:
            console.print(f"  Cache: [green]all {report.cache_policy.cached_count} assets cached[/green]")

    # Deduplicate Lighthouse strategies (mobile+tablet both use MOBILE)
    strategies_needed = {}
    for vp_name in viewports:
        strategy = VIEWPORTS[vp_name]["strategy"]
        if strategy not in strategies_needed:
            strategies_needed[strategy] = []
        strategies_needed[strategy].append(vp_name)

    # Run Lighthouse per unique strategy
    lighthouse_results = {}
    if not skip_lighthouse:
        with Progress(
            SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
            console=console, transient=True,
        ) as progress:
            # Run strategies in parallel
            futures = {}
            with ThreadPoolExecutor(max_workers=2) as executor:
                for strategy, vp_names in strategies_needed.items():
                    task = progress.add_task(f"Lighthouse ({strategy.lower()})...", total=None)
                    future = executor.submit(
                        run_lighthouse, url, strategy, vp_names[0], api_key
                    )
                    futures[future] = (strategy, vp_names)

                for future in as_completed(futures):
                    strategy, vp_names = futures[future]
                    result = future.result()
                    lighthouse_results[strategy] = result
                    score = result.performance_score
                    if score is not None:
                        console.print(f"  Lighthouse ({strategy.lower()}): [green]done[/green] (perf: {int(score)})")
                    else:
                        console.print(f"  Lighthouse ({strategy.lower()}): [red]failed[/red]")

    # Build viewport results
    for vp_name in viewports:
        strategy = VIEWPORTS[vp_name]["strategy"]
        vr = ViewportResult(viewport_name=vp_name)

        # Lighthouse: share result across viewports using same strategy
        if strategy in lighthouse_results:
            lh = lighthouse_results[strategy]
            # Clone with the correct viewport name
            vr.lighthouse = replace(lh, viewport_name=vp_name)

        # Curl and assets are viewport-independent
        vr.curl = curl_result
        vr.assets = assets_result

        report.viewports.append(vr)

    return report


def _format_ms(ms: float) -> str:
    """Quick ms formatter for CLI output."""
    if ms is None:
        return "N/A"
    if ms < 1000:
        return f"{ms:.0f}ms"
    return f"{ms / 1000:.2f}s"


if __name__ == "__main__":
    app()
