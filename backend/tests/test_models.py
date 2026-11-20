from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models import BrandingConfig


def test_email_mapping_accepts_an_explicit_source_and_target() -> None:
    config = BrandingConfig.model_validate(
        {
            "email_mappings": [
                {
                    "source": " administraciondeaccesos@bupa.cl ",
                    "target": " administraciondeaccesos@pichincha.pe ",
                }
            ]
        }
    )

    assert config.email_mappings[0].source == "administraciondeaccesos@bupa.cl"
    assert config.email_mappings[0].target == "administraciondeaccesos@pichincha.pe"


def test_email_mapping_rejects_concatenated_addresses() -> None:
    with pytest.raises(ValidationError, match="correo de origen.*no es válido"):
        BrandingConfig.model_validate(
            {
                "email_mappings": [
                    {
                        "source": "administraciondeaccesos@bupa.cladministraciondeaccesos@bupa.cl",
                        "target": "administraciondeaccesos@pichincha.pe",
                    }
                ]
            }
        )
