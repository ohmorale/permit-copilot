"""PII masking: the last step before a tool hands data to the model.

Two rules:
1. Structured fields: tools return only what the model needs, and people's names as initials.
2. Free text (descriptions, notes): anything that looks like contact data is replaced.
"""

import re

# (pattern, placeholder). Emails go first so an address is replaced as a whole.
PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN]"),
    (
        re.compile(
            r"(?:(?:\+1|001)[\s.-]?)?(?<!\d)(?<!BLA-)\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)(?:x\d+)?"
        ),
        "[PHONE]",
    ),
]


def initials(first_name: str | None, last_name: str | None) -> str:
    """'maria', 'Lopez' -> 'M. L.' Enough to tell applicants apart, not to identify one."""
    letters = [
        n.strip()[0].upper() + "." for n in (first_name, last_name) if n and n.strip()
    ]
    return " ".join(letters) or "[UNKNOWN]"


def redact(text: str | None) -> str:
    """Replace emails, SSNs and phone numbers in free text with placeholders."""
    if not text:
        return ""
    for pattern, placeholder in PATTERNS:
        text = pattern.sub(placeholder, text)
    return text
