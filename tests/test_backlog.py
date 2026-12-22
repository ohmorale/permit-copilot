"""Unit tests for backlog_summary, with a fake Salesforce. Run: uv run pytest -q"""

from fakes import RoutingSalesforce

from permit_copilot.domains.public_sector.read_tools import (
    backlog_summary,
    blockers_for,
)

LICENSE = "Riverton Contractor License"
DEPENDENCY = {
    "ParentBusRegAuth": {
        "BusinessTypeIdentifierId": "BT",
        "RegAuthTypeIdentifierId": "LT",
    },
    "DependentBusRegAuth": {"RegAuthTypeIdentifierId": "SUPERVISOR"},
}


def app(n: int, paid: bool = True) -> dict:
    return {
        "Id": f"A{n}",
        "Name": f"BLA-{n:010d}",
        "Status": "In Review",
        "AppliedDate": "2026-11-01T15:00:00.000+0000",
        "LicenseType": {"Name": LICENSE},
        "LicenseTypeId": "LT",
        "BusinessTypeId": "BT",
        "AccountId": f"ACC{n}",
        "PaymentDate": "2026-11-02T15:00:00.000+0000" if paid else None,
    }


def ready_org(count: int) -> RoutingSalesforce:
    """`count` applications that meet every requirement."""
    apps = [app(n) for n in range(count)]
    return RoutingSalesforce(
        BusinessLicenseApplication=apps,
        DocumentChecklistItem=[
            {"ParentRecordId": a["Id"], "Status": "Accepted"} for a in apps
        ],
        BusRegAuthTypeDependency=[DEPENDENCY],
        BusinessLicense=[
            {
                "AccountId": a["AccountId"],
                "RegulatoryAuthorizationTypeId": "SUPERVISOR",
                "Status": "Verified",
                "PeriodEnd": None,
            }
            for a in apps
        ],
        Visit=[
            {"Id": f"V{a['Id']}", "ContextId": a["Id"], "Status": "Completed"}
            for a in apps
        ],
        AssessmentTask=[
            {
                "ParentId": f"V{a['Id']}",
                "Name": "Fall protection",
                "Description": "PASS",
            }
            for a in apps
        ],
    )


def test_blockers_for():
    assert blockers_for(["Accepted"], False, True, "passed") == []
    assert blockers_for([], True, False, "none") == [
        "missing documents",
        "missing prerequisite license",
        "not inspected",
        "fee unpaid",
    ]
    assert blockers_for(["Accepted", "Pending"], False, True, "failed") == [
        "missing documents",
        "failed inspection",
    ]


def test_ready_applications():
    summary = backlog_summary(ready_org(3), None, max_listed=2)
    assert summary.open_applications == 3
    assert summary.by_blocker == {}
    assert len(summary.ready_for_decision) == 3
    assert len(summary.oldest) == 2  # the list is capped, the counts are not


def test_blockers_are_counted():
    sf = ready_org(2)
    sf.records_by_object["BusinessLicenseApplication"][1]["PaymentDate"] = None
    sf.records_by_object["BusinessLicense"] = []  # nobody holds the prerequisite
    summary = backlog_summary(sf, None, max_listed=10)
    assert summary.by_blocker == {"missing prerequisite license": 2, "fee unpaid": 1}
    assert summary.ready_for_decision == []


def test_query_count_does_not_grow_with_the_backlog():
    small, large = ready_org(3), ready_org(300)
    backlog_summary(small, None, max_listed=10)
    backlog_summary(large, None, max_listed=10)
    assert len(small.queries) == len(large.queries) == 6


def test_empty_backlog():
    summary = backlog_summary(RoutingSalesforce(), None, max_listed=10)
    assert summary.open_applications == 0
