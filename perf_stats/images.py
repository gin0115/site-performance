"""Image optimisation audit."""

from urllib.parse import urlparse
from .models import ImageAudit, ImageAuditEntry, AssetBreakdown

# Modern image formats that are well-optimised
MODERN_FORMATS = {"webp", "avif", "svg"}

# Legacy formats that could be converted
LEGACY_FORMATS = {"jpeg", "jpg", "png", "gif", "bmp", "tiff"}

# Rough estimate: converting to WebP typically saves ~30% over JPEG, ~50% over PNG
SAVINGS_ESTIMATE = {
    "jpeg": 0.25,
    "jpg": 0.25,
    "png": 0.50,
    "gif": 0.30,
    "bmp": 0.80,
    "tiff": 0.70,
}


def _get_image_format(url: str) -> str:
    """Get the image format from URL path."""
    path = urlparse(url).path.lower()
    # Strip query params that might be in the path
    for ext in ["avif", "webp", "svg", "png", "jpg", "jpeg", "gif", "bmp", "tiff", "ico"]:
        if path.endswith(f".{ext}"):
            return ext
    return ""


def audit_images(assets: AssetBreakdown) -> ImageAudit:
    """Audit images for optimisation opportunities.

    Args:
        assets: The asset breakdown containing discovered images.

    Returns:
        ImageAudit with format analysis and potential savings.
    """
    audit = ImageAudit()

    for asset in assets.assets:
        if asset.asset_type != "image":
            continue

        fmt = _get_image_format(asset.url)
        if not fmt:
            continue

        size = asset.size_bytes or 0
        is_modern = fmt in MODERN_FORMATS

        entry = ImageAuditEntry(
            url=asset.url,
            format=fmt,
            size_bytes=size,
            is_modern_format=is_modern,
        )

        if not is_modern and fmt in SAVINGS_ESTIMATE and size > 0:
            entry.could_save_bytes = int(size * SAVINGS_ESTIMATE[fmt])

        audit.images.append(entry)

    audit.total_images = len(audit.images)
    audit.modern_format_count = sum(1 for i in audit.images if i.is_modern_format)
    audit.legacy_format_count = sum(1 for i in audit.images if not i.is_modern_format)
    audit.total_image_bytes = sum(i.size_bytes for i in audit.images)
    audit.potential_savings_bytes = sum(i.could_save_bytes for i in audit.images)

    return audit
