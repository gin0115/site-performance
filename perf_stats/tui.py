"""Simple interactive TUI using Rich prompts."""

import os
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.text import Text

from .config import VIEWPORTS

console = Console()


def run_tui():
    """Launch the interactive TUI and return collected options."""
    console.clear()
    console.print(Panel(
        "[bold cyan]perf-stats[/bold cyan]\n"
        "[dim]Website performance profiler[/dim]",
        border_style="cyan",
        padding=(1, 4),
    ))
    console.print()

    # URLs
    console.print("[bold]Enter URLs to profile[/bold] [dim](comma-separated)[/dim]")
    urls_input = Prompt.ask("  URLs")
    urls = [u.strip() for u in urls_input.split(",") if u.strip()]

    if not urls:
        console.print("[red]No URLs provided. Exiting.[/red]")
        return None

    console.print()

    # Viewports
    viewport_names = list(VIEWPORTS.keys())
    console.print("[bold]Select viewports[/bold]")
    for i, vp in enumerate(viewport_names, 1):
        dims = VIEWPORTS[vp]
        console.print(f"  [cyan]{i}[/cyan]. {vp} ({dims['width']}x{dims['height']})")
    console.print(f"  [cyan]a[/cyan]. All viewports")
    console.print()

    vp_choice = Prompt.ask(
        "  Choose viewports",
        default="a",
    )

    if vp_choice.lower() == "a":
        viewports = viewport_names
    else:
        viewports = []
        for part in vp_choice.replace(",", " ").split():
            part = part.strip()
            if part.isdigit():
                idx = int(part) - 1
                if 0 <= idx < len(viewport_names):
                    viewports.append(viewport_names[idx])
            elif part in viewport_names:
                viewports.append(part)

        if not viewports:
            console.print("[yellow]No valid viewports selected, using all.[/yellow]")
            viewports = viewport_names

    console.print()

    # API key
    api_key = os.environ.get("PSI_API_KEY")
    skip_lighthouse = False

    if api_key:
        masked = api_key[:4] + "..." + api_key[-4:] if len(api_key) > 8 else "****"
        console.print(f"[green]API key loaded from .env[/green] [dim]({masked})[/dim]")
        use_key = Confirm.ask("  Use this key for Lighthouse?", default=True)
        if not use_key:
            api_key = None
            skip_lighthouse = True
    else:
        console.print("[yellow]No PSI_API_KEY found in .env or environment.[/yellow]")
        enter_key = Confirm.ask("  Enter an API key now?", default=False)
        if enter_key:
            api_key = Prompt.ask("  API key")
            if not api_key.strip():
                api_key = None

        if not api_key:
            skip_lighthouse = True
            console.print("[dim]  Lighthouse scores will be skipped.[/dim]")

    console.print()

    # Skip options
    skip_assets = False
    if Confirm.ask("  Skip asset analysis?", default=False):
        skip_assets = True

    console.print()

    # Runs
    runs_input = Prompt.ask("  Number of runs per URL", default="1")
    runs = int(runs_input) if runs_input.isdigit() and int(runs_input) > 0 else 1

    delay = 5
    if runs > 1:
        delay_input = Prompt.ask("  Delay between runs (seconds)", default="5")
        delay = int(delay_input) if delay_input.isdigit() and int(delay_input) >= 0 else 5

    console.print()

    # Output directory
    output_dir = Prompt.ask("  Output directory", default="reports")

    console.print()

    # Summary
    runs_text = f"{runs} run{'s' if runs > 1 else ''}" + (f" ({delay}s delay)" if runs > 1 else "")
    console.print(Panel(
        f"[bold]URLs:[/bold] {', '.join(urls)}\n"
        f"[bold]Viewports:[/bold] {', '.join(viewports)}\n"
        f"[bold]Lighthouse:[/bold] {'Yes' if not skip_lighthouse else 'Skipped'}\n"
        f"[bold]Assets:[/bold] {'Yes' if not skip_assets else 'Skipped'}\n"
        f"[bold]Runs:[/bold] {runs_text}\n"
        f"[bold]Output:[/bold] {output_dir}/",
        title="[bold]Run Summary[/bold]",
        border_style="green",
    ))

    if not Confirm.ask("\n  Run scan?", default=True):
        console.print("[dim]Cancelled.[/dim]")
        return None

    console.print()

    return {
        "urls": urls,
        "viewports": viewports,
        "api_key": api_key,
        "skip_lighthouse": skip_lighthouse,
        "skip_assets": skip_assets,
        "runs": runs,
        "delay": delay,
        "output_dir": output_dir,
    }
