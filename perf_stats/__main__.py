"""Allow running as: python -m perf_stats"""

import sys
import time


def main():
    # No args (just the script name) -> launch interactive TUI
    if len(sys.argv) == 1:
        from .tui import run_tui
        from .cli import _validate_url, _profile_url, console
        from .report import print_terminal_report, write_markdown_report
        from .export import write_json_report

        options = run_tui()
        if options is None:
            return

        validated_urls = [_validate_url(u) for u in options["urls"]]
        total_runs = options.get("runs", 1)
        delay = options.get("delay", 5)

        for run_num in range(1, total_runs + 1):
            if total_runs > 1:
                console.print(f"\n[bold]{'=' * 60}[/bold]")
                console.print(f"[bold]  Run {run_num} of {total_runs}[/bold]")
                console.print(f"[bold]{'=' * 60}[/bold]")

            reports = []

            for url in validated_urls:
                report = _profile_url(
                    url=url,
                    viewports=options["viewports"],
                    api_key=options["api_key"],
                    skip_lighthouse=options["skip_lighthouse"],
                    skip_assets=options["skip_assets"],
                )
                reports.append(report)

            print_terminal_report(reports)

            md_paths = write_markdown_report(reports, options["output_dir"])
            for md_path in md_paths:
                console.print(f"\n[green]Markdown report saved to:[/green] {md_path}")

            json_paths = write_json_report(reports, options["output_dir"])
            for json_path in json_paths:
                console.print(f"[green]JSON report saved to:[/green] {json_path}")

            # Sleep between runs (not after the last one)
            if run_num < total_runs:
                console.print(f"\n[dim]Waiting {delay}s before next run...[/dim]")
                time.sleep(delay)
    else:
        # Args provided -> use standard CLI
        from .cli import app
        app()


main()
