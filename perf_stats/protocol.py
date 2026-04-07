"""HTTP protocol and TLS detection."""

import subprocess
import json
from .models import ProtocolInfo


def detect_protocol(url: str) -> ProtocolInfo:
    """Detect HTTP protocol version and TLS info via curl.

    Args:
        url: The URL to check.

    Returns:
        ProtocolInfo with protocol version and TLS details.
    """
    info = ProtocolInfo()

    # Use curl to get protocol info with verbose output
    curl_format = json.dumps({
        "http_version": "%{http_version}",
        "scheme": "%{scheme}",
        "ssl_verify_result": "%{ssl_verify_result}",
    })

    try:
        result = subprocess.run(
            [
                "curl",
                "-s",
                "-o", "/dev/null",
                "-w", curl_format,
                "--max-time", "10",
                "-L",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )

        data = json.loads(result.stdout)
        http_version = data.get("http_version", "")

        if http_version == "2":
            info.protocol = "h2"
            info.supports_h2 = True
        elif http_version == "3":
            info.protocol = "h3"
            info.supports_h3 = True
            info.supports_h2 = True  # h3 sites typically also support h2
        elif http_version == "1.1":
            info.protocol = "http/1.1"
        elif http_version == "1.0":
            info.protocol = "http/1.0"
        else:
            info.protocol = http_version

    except Exception:
        pass

    # Check for HTTP/3 support via Alt-Svc or ALPN
    try:
        result = subprocess.run(
            [
                "curl",
                "-s",
                "-I",
                "--max-time", "10",
                "-L",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )

        for line in result.stdout.split("\n"):
            line_lower = line.lower().strip()
            if line_lower.startswith("alt-svc:"):
                if "h3" in line_lower:
                    info.supports_h3 = True
                if "h2" in line_lower:
                    info.supports_h2 = True
                info.alpn = line.split(":", 1)[1].strip()

    except Exception:
        pass

    # Get TLS version
    try:
        result = subprocess.run(
            [
                "curl",
                "-s",
                "-o", "/dev/null",
                "-v",
                "--max-time", "10",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )

        # TLS version is in stderr with -v
        for line in result.stderr.split("\n"):
            if "SSL connection using" in line:
                # e.g. "SSL connection using TLSv1.3 / AEAD-AES256-GCM-SHA384"
                parts = line.split("using", 1)
                if len(parts) > 1:
                    info.tls_version = parts[1].strip().split("/")[0].strip()
                break

    except Exception:
        pass

    return info
