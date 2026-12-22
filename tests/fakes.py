"""Test doubles shared by the test files."""

import re


class RoutingSalesforce:
    """A fake Salesforce that answers each query by the object after FROM."""

    def __init__(self, **records_by_object: list[dict]) -> None:
        self.records_by_object = records_by_object
        self.queries: list[str] = []

    def query(self, soql: str) -> dict:
        self.queries.append(soql)
        sobject = re.search(r"\bFROM (\w+)", soql).group(1)
        return {"records": self.records_by_object.get(sobject, [])}

    # simple-salesforce's query_all follows the next-page links; the fake has one page.
    query_all = query
