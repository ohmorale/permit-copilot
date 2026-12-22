"""Unit tests for get_inspections, with a fake Salesforce. Run: uv run pytest -q"""

import pytest
from fakes import RoutingSalesforce

from permit_copilot.domains.public_sector.read_tools import (
    ChecklistItem,
    get_inspections,
    parse_item,
    visit_result,
)

APP = {"Id": "a0X1", "Name": "BLA-0000000185"}
VISIT = {
    "Id": "V1",
    "Status": "Completed",
    "VisitType": {"Name": "Riverton Health Inspection"},
    "PlannedVisitStartTime": "2026-12-03T15:00:00.000+0000",
    "ActualVisitStartTime": "2026-12-03T15:00:00.000+0000",
}


def task(name: str, description: str, visit_id: str = "V1") -> dict:
    return {"ParentId": visit_id, "Name": name, "Description": description}


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        ("PASS", ("pass", None)),
        ("FAIL: walk-in cooler at 48F", ("fail", "walk-in cooler at 48F")),
        ("fail - call owner at 617-555-0142", ("fail", "call owner at [PHONE]")),
        (None, ("not recorded", None)),
        ("looked fine", ("not recorded", None)),
    ],
)
def test_parse_item(description, expected):
    assert parse_item(description) == expected


def test_visit_result():
    passed = ChecklistItem(item="a", result="pass", finding=None)
    failed = ChecklistItem(item="b", result="fail", finding="x")
    assert visit_result("Completed", [passed, failed]) == "failed"
    assert visit_result("Completed", [passed]) == "passed"
    assert visit_result("Completed", []) == "incomplete checklist"
    assert visit_result("Planned", [passed]) == "not completed"


def test_failed_inspection():
    sf = RoutingSalesforce(
        BusinessLicenseApplication=[APP],
        Visit=[VISIT],
        AssessmentTask=[
            task(
                "Food storage temperatures", "FAIL: walk-in cooler at 48F, limit is 41F"
            ),
            task("Handwashing stations", "PASS"),
        ],
    )
    report = get_inspections(sf, "BLA-185")
    assert report.latest_result == "failed"
    assert report.open_findings == [
        "Food storage temperatures: walk-in cooler at 48F, limit is 41F"
    ]
    assert report.inspections[0].date == "2026-12-03"


def test_never_inspected_skips_the_task_query():
    sf = RoutingSalesforce(BusinessLicenseApplication=[APP])
    report = get_inspections(sf, "BLA-185")
    assert report.latest_result == "none"
    assert report.inspections == []
    assert not any("AssessmentTask" in q for q in sf.queries)


def test_not_found():
    assert get_inspections(RoutingSalesforce(), "BLA-9999") is None
