"""Unit tests for core/masking.py. Run: uv run pytest -q"""

import pytest
from faker import Faker

from permit_copilot.core.masking import initials, redact


def test_initials():
    assert initials("maria", "Lopez") == "M. L."
    assert initials(None, "Lopez") == "L."
    assert initials("", None) == "[UNKNOWN]"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Call me at (617) 555-0142 today", "Call me at [PHONE] today"),
        ("cell 617.555.0142", "cell [PHONE]"),
        ("+1-617-555-0142x123 after 5pm", "[PHONE] after 5pm"),
        ("Write to maria.lopez@example.com", "Write to [EMAIL]"),
        ("SSN 123-45-6789", "SSN [SSN]"),
        # Things that must NOT be masked: dates, application numbers, ZIP codes.
        (
            "Opens 2026-12-12, BLA-0012, ZIP 01801",
            "Opens 2026-12-12, BLA-0012, ZIP 01801",
        ),
        (None, ""),
        ("Application BLA-0000000272", "Application BLA-0000000272"),
    ],
)
def test_redact(text, expected):
    assert redact(text) == expected


def test_redact_catches_every_faker_format():
    """The seed data comes from Faker, so every format Faker produces must be caught."""
    fake = Faker("en_US")
    Faker.seed(1)
    for _ in range(500):
        phone, email = fake.phone_number(), fake.email()
        masked = redact(f"Reach me at {phone} or {email}.")
        assert phone not in masked, masked
        assert email not in masked, masked
