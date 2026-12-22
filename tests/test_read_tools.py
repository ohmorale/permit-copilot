"""Unit tests for the Public Sector read tools, with a fake Salesforce. Run: uv run pytest -q"""

from permit_copilot.domains.public_sector.read_tools import (
    get_application,
    normalize_number,
)

# The shape simple-salesforce returns for one row of the get_application query.
RECORD = {
    "Name": "BLA-0000000126",
    "Status": "In Review",
    "AppliedDate": "2026-12-02T15:00:00.000+0000",
    "LicenseType": {"Name": "Riverton Contractor License"},
    "BusinessType": {"Name": "General Contractor"},
    "Account": {"Name": "Hill Builders LLC"},
    "Applicant": {"FirstName": "Maria", "LastName": "Lopez"},
    "SiteCity": "Riverton",
    "PaymentDate": None,
    "AmountPaid": None,
    "WasReturned": False,
    "Description": "Call me at (617) 555-0142 or maria.lopez@example.com.",
}


class FakeSalesforce:
    """Stands in for simple_salesforce.Salesforce: remembers the query, returns fixed rows."""

    def __init__(self, records: list[dict]) -> None:
        self.records = records
        self.soql = ""

    def query(self, soql: str) -> dict:
        self.soql = soql
        return {"records": self.records}


def test_normalize_number():
    assert normalize_number("BLA-88") == "BLA-0000000088"
    assert normalize_number("BLA-0000000088") == "BLA-0000000088"


def test_get_application_masks_personal_data():
    sf = FakeSalesforce([RECORD])
    detail = get_application(sf, "BLA-126")

    assert "Name = 'BLA-0000000126'" in sf.soql
    assert detail.applicant_initials == "M. L."
    assert detail.applicant_note == "Call me at [PHONE] or [EMAIL]."
    assert detail.fee_paid is False
    # Belt and braces: the full name appears nowhere in what the model would get.
    dumped = detail.model_dump_json()
    assert "Maria" not in dumped and "Lopez" not in dumped


def test_get_application_not_found():
    assert get_application(FakeSalesforce([]), "BLA-9999") is None
