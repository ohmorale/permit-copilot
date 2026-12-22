"""Step 5 check: log in as the integration user and list the PSS fields it can see.

Run from the repo root:  uv run python scripts/describe_org.py
"""

from simple_salesforce.exceptions import SalesforceError

from permit_copilot.core.salesforce import REPO_ROOT, connect

OBJECTS = [
    "BusinessLicenseApplication",
    "RegulatoryAuthorizationType",
    "BusinessLicense",
    "Account",
    "Contact",
    "Visit",
    "InspectionType",
    "AssessmentTask",
    "BusinessType",
    "BusRegAuthorizationType",
    "BusRegAuthTypeDependency",
    "BusinessProfile",
    "ActionPlan",
    "ActionPlanTemplate",
    "ActionPlanTemplateVersion",
    "ActionPlanTemplateItem",
    "DocumentChecklistItem",
    "DocumentType",
    "Task",
]

OUTPUT = REPO_ROOT / "docs" / "org-fields.md"


def field_row(f: dict) -> str:
    """Turn one field's describe data into a markdown table row."""
    required = not f["nillable"] and f["createable"] and not f["defaultedOnCreate"]
    extra = ""
    if f["type"] == "reference":
        extra = "-> " + ", ".join(f["referenceTo"])
    elif f["type"] in ("picklist", "multipicklist"):
        values = [v["value"] for v in f["picklistValues"] if v["active"]]
        extra = ", ".join(values[:15]) + ("..." if len(values) > 15 else "")
    editable = "yes" if f["updateable"] else ""

    return f"| `{f['name']}` | {f['type']} | {editable} | {'yes' if required else ''} | {extra} |"


def main() -> None:
    sf = connect()
    print(f"Logged in to {sf.sf_instance} as the integration user.\n")

    lines = ["# Org fields visible to the integration user", ""]

    for name in OBJECTS:
        try:
            d = getattr(sf, name).describe()
        except SalesforceError as err:
            print(f"  {name:30} NOT ACCESSIBLE ({err.status})")
            lines += [
                f"## {name}",
                "",
                f"Not accessible: {err.status} {err.content}",
                "",
            ]
            continue

        print(
            f"  {name:30} {len(d['fields']):3} fields  "
            f"read={d['queryable']} create={d['createable']} edit={d['updateable']}"
        )
        lines += [
            f"## {name} ({d['label']})",
            "",
            f"read: {d['queryable']} · create: {d['createable']} · edit: {d['updateable']}",
            "",
            "| Field | Type | Editable | Required | References / picklist values |",
            "|---|---|---|---|---|",
        ]

        lines += [field_row(f) for f in d["fields"]]
        lines.append("")

    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nFull field list written to {OUTPUT.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
