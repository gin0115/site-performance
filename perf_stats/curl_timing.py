"""Connection timing via curl subprocess."""

import subprocess
import statistics
from .config import CURL_RUNS
from .models import CurlTiming


CURL_FORMAT = (
    '{"dns": %{time_namelookup}, '
    '"tcp": %{time_connect}, '
    '"tls": %{time_appconnect}, '
    '"ttfb": %{time_starttransfer}, '
    '"total": %{time_total}, '
    '"http_code": %{http_code}}'
)


def _single_curl(url: str) -> dict:
    """Run a single curl timing request."""
    try:
        result = subprocess.run(
            [
                "curl",
                "-o", "/dev/null",
                "-s",
                "-L",  # follow redirects
                "-w", CURL_FORMAT,
                "--max-time", "30",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=35,
        )

        import json
        data = json.loads(result.stdout)

        # Convert seconds to milliseconds and calculate deltas
        dns = data["dns"] * 1000
        tcp = (data["tcp"] - data["dns"]) * 1000
        tls = (data["tls"] - data["tcp"]) * 1000 if data["tls"] > 0 else 0
        ttfb = (data["ttfb"] - (data["tls"] if data["tls"] > 0 else data["tcp"])) * 1000
        total = data["total"] * 1000

        return {
            "dns": dns,
            "tcp": tcp,
            "tls": tls,
            "ttfb": ttfb,
            "total": total,
        }

    except (subprocess.TimeoutExpired, Exception) as e:
        return None


def run_curl_timing(url: str, runs: int = CURL_RUNS) -> CurlTiming:
    """Run curl timing multiple times and return median values.

    Args:
        url: The URL to test.
        runs: Number of runs to take the median from.

    Returns:
        CurlTiming with median values across runs.
    """
    results = []

    for _ in range(runs):
        timing = _single_curl(url)
        if timing:
            results.append(timing)

    if not results:
        return CurlTiming()

    return CurlTiming(
        dns_lookup_ms=round(statistics.median([r["dns"] for r in results]), 2),
        tcp_connect_ms=round(statistics.median([r["tcp"] for r in results]), 2),
        tls_handshake_ms=round(statistics.median([r["tls"] for r in results]), 2),
        ttfb_ms=round(statistics.median([r["ttfb"] for r in results]), 2),
        total_ms=round(statistics.median([r["total"] for r in results]), 2),
    )
