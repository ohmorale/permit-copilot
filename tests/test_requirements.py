"""Unit tests for check_requirements, with a fake Salesforce. Run: uv run pytest -q"""

from datetime import UTC, datetime

from fakes import RoutingSalesforce

from permit_copilot.domains.public_sector.read_tools import (
    check_requirements,
    is_active,
)

APP = {
    "Id": "a0X1",
    "Name": "BLA-0000000207",
    "LicenseType": {"Name": "Riverton Contractor License"},
    "LicenseTypeId": "LT-contractor",
    "BusinessTypeId": "BT-contractor",
    "AccountId": "ACC-1",
    "PaymentDate": "2026-12-05T15:00:00.000+0000",
}
DEPENDENCY = {
    "DependentBusRegAuth": {
        "RegAuthTypeIdentifierId": "LT-supervisor",
        "RegAuthTypeIdentifier": {"Name": "State Construction Supervisor License"},
    }
}
ACTIVE_LICENSE = {
    "RegulatoryAuthorizationTypeId": "LT-supervisor",
    "Status": "Verified",
    "PeriodEnd": "2099-01-01T00:00:00.000+0000",
}
EXPIRED_LICENSE = {**ACTIVE_LICENSE, "PeriodEnd": "2020-01-01T00:00:00.000+0000"}


def checklist(*statuses: str) -> list[dict]:
    names = ["Proof of Insurance", "Workers' Comp Certificate"]
    return [{"Name": n, "Status": s} for n, s in zip(names, statuses, strict=True)]


def fake_org(items, licenses, app=APP) -> RoutingSalesforce:
    return RoutingSalesforce(
        BusinessLicenseApplication=[app] if app else [],
        DocumentChecklistItem=items,
        BusRegAuthTypeDependency=[DEPENDENCY],
        BusinessLicense=licenses,
    )


def test_all_met():
    check = check_requirements(
        fake_org(checklist("Accepted", "Accepted"), [ACTIVE_LICENSE]), "BLA-207"
    )
    assert check.missing_documents == []
    assert check.required_licenses == ["State Construction Supervisor License"]
    assert check.missing_licenses == []
    assert check.all_met is True


def test_pending_document_and_expired_license():
    check = check_requirements(
        fake_org(checklist("Pending", "Accepted"), [EXPIRED_LICENSE]), "BLA-207"
    )
    assert check.missing_documents == ["Proof of Insurance"]
    assert check.missing_licenses == ["State Construction Supervisor License"]
    assert check.all_met is False


def test_no_checklist_is_never_all_met():
    check = check_requirements(fake_org([], [ACTIVE_LICENSE]), "BLA-207")
    assert check.documents == []
    assert check.all_met is False


def test_unpaid_fee_is_not_all_met():
    unpaid = {**APP, "PaymentDate": None}
    check = check_requirements(
        fake_org(checklist("Accepted", "Accepted"), [ACTIVE_LICENSE], app=unpaid),
        "BLA-207",
    )
    assert check.fee_paid is False
    assert check.all_met is False


def test_not_found():
    assert check_requirements(fake_org([], [], app=None), "BLA-9999") is None


def test_is_active():
    now = datetime(2026, 12, 17, tzinfo=UTC)
    assert is_active(ACTIVE_LICENSE, now)
    assert not is_active(EXPIRED_LICENSE, now)
    assert not is_active({**ACTIVE_LICENSE, "Status": "Revoked"}, now)
    assert is_active({**ACTIVE_LICENSE, "PeriodEnd": None}, now)
