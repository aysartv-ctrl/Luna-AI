"""Restrict Pillow so Luna never parses untrusted images through it.

Pillow is installed only because fpdf2 depends on it. Invoice and P&L PDFs
are generated from text and do not embed images. Uploaded files are stored
after extension, MIME, size, and magic-byte checks; they are not decoded
with Pillow.

Advisory GHSA-rr9w-vmjp-9cg9 (CVE-2026-137940) is a local denial of service
in ImageMath integer divide/modulo on mode-I pixels, which a crafted TIFF
can supply. Luna never calls ImageMath. This guard still:
- caps decoded image size
- disables the TIFF decoder
- refuses ImageMath divide/modulo entry points if they are ever imported
"""

from __future__ import annotations

from typing import Any


# About 16 megapixels. Large enough for ordinary photos, small enough to
# bound decompression work if a future code path opens an image.
MAX_IMAGE_PIXELS = 16_777_216

_APPLIED = False


def _block_tiff(*_args: Any, **_kwargs: Any) -> None:
    raise OSError("TIFF decoding is disabled in Luna AI")


def _block_imagemath(*_args: Any, **_kwargs: Any) -> None:
    raise RuntimeError("Pillow ImageMath is disabled in Luna AI")


def apply_pillow_guards() -> dict[str, Any]:
    """Apply process-wide Pillow restrictions. Safe to call more than once."""
    global _APPLIED
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    Image.register_open("TIFF", _block_tiff, lambda prefix: prefix[:4] in {b"II*\x00", b"MM\x00*"})
    if hasattr(Image, "SAVE"):
        Image.SAVE.pop("TIFF", None)

    try:
        from PIL import ImageMath
    except ImportError:
        ImageMath = None  # type: ignore[assignment]
    if ImageMath is not None:
        for name in ("eval", "lambda_eval", "unsafe_eval"):
            if hasattr(ImageMath, name):
                setattr(ImageMath, name, _block_imagemath)

    _APPLIED = True
    return {
        "max_image_pixels": Image.MAX_IMAGE_PIXELS,
        "tiff_disabled": True,
        "imagemath_disabled": ImageMath is not None,
        "applied": _APPLIED,
    }


def pillow_guard_status() -> dict[str, Any]:
    return {"applied": _APPLIED, "max_image_pixels": MAX_IMAGE_PIXELS}
