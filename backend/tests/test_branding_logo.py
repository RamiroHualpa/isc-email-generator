import base64

import pytest
from pydantic import ValidationError

from app.models import BrandingConfig


def test_embedded_logo_accepts_small_png_and_normalizes_filename():
    payload = b"\x89PNG\r\n\x1a\n" + b"test"
    config = BrandingConfig(
        logo_source="embedded",
        embedded_logo_filename="logo banco?.png",
        embedded_logo_data_url="data:image/png;base64," + base64.b64encode(payload).decode("ascii"),
    )
    assert config.embedded_logo_filename == "logo-banco-.png"
    assert config.embedded_logo_data_url.startswith("data:image/png;base64,")


def test_embedded_logo_rejects_spoofed_and_oversized_files():
    spoofed = "data:image/png;base64," + base64.b64encode(b"not a png").decode("ascii")
    with pytest.raises(ValidationError, match="no coincide con una imagen PNG"):
        BrandingConfig(logo_source="embedded", embedded_logo_data_url=spoofed)

    oversized = b"\x89PNG\r\n\x1a\n" + b"x" * (100 * 1024)
    with pytest.raises(ValidationError, match="máximo 100 KB"):
        BrandingConfig(
            logo_source="embedded",
            embedded_logo_data_url="data:image/png;base64," + base64.b64encode(oversized).decode("ascii"),
        )
