"""JSON export for historical tracking."""

import os
import json
from dataclasses import asdict
from datetime import datetime
from urllib.parse import urlparse
import re


def _url_to_filename(url: str) -> str:
    """Convert a full URL into a filename-safe string.

    Includes domain, path, and query string so the filename
    uniquely identifies the exact URL that was tested.
    """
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


def write_json_report(reports: list, output_dir: str) -> list:
    """Write one JSON report per URL for historical tracking.

    Returns:
        List of paths to generated JSON files.
    """
    os.makedirs(output_dir, exist_ok=True)
    paths = []

    for report in reports:
        url_slug = _url_to_filename(report.url)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        filename = f"{url_slug}_{timestamp}.json"
        filepath = os.path.join(output_dir, filename)

        data = {
            "url": report.url,
            "generated": datetime.now().isoformat(),
            "version": "0.1.0",
            "report": _serialize_report(report),
        }

        with open(filepath, "w") as f:
            json.dump(data, f, indent=2, default=str)

        paths.append(filepath)

    return paths


def _serialize_report(report) -> dict:
    """Convert a URLReport dataclass to a JSON-friendly dict."""
    return asdict(report)
