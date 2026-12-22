"""Pre-flight for the Weekend 2 seed: what must the ADMIN fill in to create each object?

Prints, per object: whether the admin can create it, the required fields, and the
values of its picklists. Then shows how the org's own demo data links prerequisite
licenses, so the seed follows the same direction.

Run: uv run python scripts/describe_for_seed.py > docs/seed-preflight.md
"""

from simple_salesforce.exceptions import SalesforceError

from permit_copilot.core.salesforce import connect

OBJECTS = [
    "DocumentType",
    "DocumentChecklistItem",
    "BusRegAuthorizationType",
    "BusRegAuthTypeDependency",
    "BusinessLicense",
    "InspectionType",
    "Location",
    "Address",
    "Visit",
    "AssessmentTask",
]

DEPENDENCY_SAMPLE = (
    "SELECT ParentBusRegAuth.Name, ParentBusRegAuth.RegAuthTypeIdentifier.Name, "
    "DependentBusRegAuth.Name, DependentBusRegAuth.RegAuthTypeIdentifier.Name "
    "FROM BusRegAuthTypeDependency LIMIT 10"
)


def describe(sf, name: str) -> None:
    """Print one object's create rules."""
    try:
        d = getattr(sf, name).describe()
    except SalesforceError as exc:
        print(f"\n## {name}: NOT ACCESSIBLE ({exc.status})")
        return
    print(f"\n## {name}  createable={d['createable']}  deletable={d['deletable']}")
    for f in d["fields"]:
        if not f["createable"]:
            continue
        required = not f["nillable"] and not f["defaultedOnCreate"]
        values = [v["value"] for v in f["picklistValues"] if v["active"]]
        if required or values:
            flag = "REQUIRED" if required else "        "
            refs = f" -> {', '.join(f['referenceTo'])}" if f["referenceTo"] else ""
            shown = f"  [{', '.join(values[:15])}]" if values else ""
            print(f"- {flag} `{f['name']}` ({f['type']}){refs}{shown}")


def label(brat: dict | None) -> str:
    """'BRAT-0001 (Riverton Food Service License)', tolerating empty lookups."""
    if not brat:
        return "(none)"
    auth_type = brat["RegAuthTypeIdentifier"] or {}
    return f"{brat['Name']} ({auth_type.get('Name')})"


def main() -> None:
    sf = connect("SF_SEED_USERNAME")
    print("# Seed pre-flight (admin user)")
    for name in OBJECTS:
        describe(sf, name)

    print("\n## Existing prerequisite links in the org (parent -> dependent)")
    try:
        for r in sf.query(DEPENDENCY_SAMPLE)["records"]:
            print(
                f"- {label(r['ParentBusRegAuth'])}  ->  {label(r['DependentBusRegAuth'])}"
            )
    except SalesforceError as exc:
        print(f"- could not read: {exc}")


if __name__ == "__main__":
    main()
