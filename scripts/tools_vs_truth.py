"""Run check_requirements on every seeded application and compare with the ground truth.

A first, tiny eval: it tests the tool, not the model. Run it after every reseed.
Run: uv run python scripts/check_requirements_vs_truth.py
"""

import asyncio
import json
from collections import Counter

from mcp import Client

from permit_copilot.core.salesforce import REPO_ROOT
from permit_copilot.domains.public_sector.fields import OPEN_STATUSES
from permit_copilot.server import mcp


def expected(app: dict) -> dict:
    """What check_requirements should say, from the seed's own plan."""
    return {
        "missing_documents": sorted(app["missing_documents"]),
        "missing_licenses": app["missing_licenses"],
        "all_met": not app["missing_documents"]
        and not app["missing_licenses"]
        and app["paid"],
        "inspection": app["inspection"],
        "open_findings": 1 if app["inspection"] == "failed" else 0,
    }


async def actual(client: Client, number: str) -> dict:
    """Call both tools for one application and keep the fields we can check."""
    args = {"application_number": number}
    results = [
        await client.call_tool(tool, args)
        for tool in ("check_requirements", "get_inspections")
    ]
    errors = [r.content[0].text for r in results if r.is_error]
    if errors:
        return {"error": errors[0]}
    check, report = (r.structured_content for r in results)
    return {
        "missing_documents": sorted(check["missing_documents"]),
        "missing_licenses": check["missing_licenses"],
        "all_met": check["all_met"],
        "inspection": report["latest_result"],
        "open_findings": len(report["open_findings"]),
    }


def expected_blockers(app: dict) -> list[str]:
    """The blockers backlog_summary should report for one application."""
    blockers = []
    if app["missing_documents"]:
        blockers.append("missing documents")
    if app["missing_licenses"]:
        blockers.append("missing prerequisite license")
    if app["inspection"] == "none":
        blockers.append("not inspected")
    if app["inspection"] == "failed":
        blockers.append("failed inspection")
    if not app["paid"]:
        blockers.append("fee unpaid")
    return blockers


async def check_backlog(client: Client, truth: list[dict]) -> int:
    """Compare backlog_summary with the ground truth. Returns how many checks failed."""
    result = await client.call_tool("backlog_summary", {"max_listed": 50})
    if result.is_error:
        print("ERROR backlog_summary:", result.content[0].text)
        return 1
    got = result.structured_content
    open_apps = [a for a in truth if a["status"] in OPEN_STATUSES]
    listed = {i["application_number"]: i["blockers"] for i in got["oldest"]}
    checks = {
        "open applications": (got["open_applications"], len(open_apps)),
        "blocker counts": (
            got["by_blocker"],
            dict(Counter(b for a in open_apps for b in expected_blockers(a))),
        ),
        "ready for decision": (
            sorted(got["ready_for_decision"]),
            sorted(a["name"] for a in open_apps if not expected_blockers(a)),
        ),
        "blockers per application": (
            {n: sorted(b) for n, b in listed.items()},
            {a["name"]: sorted(expected_blockers(a)) for a in open_apps},
        ),
    }
    failures = 0
    for label, (actual, expected) in checks.items():
        ok = actual == expected
        failures += not ok
        print(f"{'ok  ' if ok else 'DIFF'} backlog {label}")
        if not ok:
            print(f"     got      {actual}\n     expected {expected}")
    return failures


async def main() -> None:
    truth = json.loads((REPO_ROOT / "seed" / "ground_truth.json").read_text("utf-8"))
    matches = 0
    async with Client(mcp) as client:
        for app in truth:
            got, want = await actual(client, app["name"]), expected(app)
            ok = got == want
            matches += ok
            print(
                f"{'ok  ' if ok else 'DIFF'} {app['name']} {app['scenario']:18} {got}"
            )
            if not ok:
                print(f"     expected {want}")
            print(f"\n{matches}/{len(truth)} applications match the ground truth\n")
        failures = await check_backlog(client, truth)
    print(f"backlog: {4 - failures}/4 checks match the ground truth")


if __name__ == "__main__":
    asyncio.run(main())
