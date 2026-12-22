"""What the copilot may read in the Public Sector domain: an allowlist.

Tools build every query from these values. Nothing the model sends is pasted into SOQL.
"""

from typing import Literal

# The only license types the copilot works with (created by seed/seed_org.py).
LicenseTypeKey = Literal["food", "short_term_rental", "contractor"]
LICENSE_TYPES: dict[str, str] = {
    "food": "Riverton Food Service License",
    "short_term_rental": "Riverton Short-Term Rental Permit",
    "contractor": "Riverton Contractor License",
}

ApplicationStatus = Literal[
    "Submitted",
    "Application Accepted",
    "In Review",
    "Inspection Phase",
    "Violations Observed",
    "Inspection Completed",
    "Approved",
    "License Issued",
    "Application Rejected",
]
OPEN_STATUSES = (
    "Submitted",
    "Application Accepted",
    "In Review",
    "Inspection Phase",
    "Violations Observed",
    "Inspection Completed",
    "Approved",
)

# Fields the search tool reads. No names, emails or addresses: nothing personal to mask yet.
APPLICATION_SEARCH_FIELDS = ["Name", "Status", "AppliedDate", "LicenseType.Name"]

# Fields get_application reads. Applicant names are read only to turn them into initials;
# the full name never leaves the server. SiteStreet is left out on purpose: for a
# short-term rental, the site is the host's home.
APPLICATION_DETAIL_FIELDS = [
    "Name",
    "Status",
    "AppliedDate",
    "LicenseType.Name",
    "BusinessType.Name",
    "Account.Name",
    "Applicant.FirstName",
    "Applicant.LastName",
    "SiteCity",
    "PaymentDate",
    "AmountPaid",
    "WasReturned",
    "Description",
]

# Fields check_requirements reads: only Ids to follow, the fee date and the license type.
REQUIREMENTS_APP_FIELDS = [
    "Id",
    "Name",
    "LicenseType.Name",
    "LicenseTypeId",
    "BusinessTypeId",
    "AccountId",
    "PaymentDate",
]

# Fields backlog_summary reads for every open application: Ids to follow, no personal data.
BACKLOG_APP_FIELDS = [
    "Id",
    "Name",
    "Status",
    "AppliedDate",
    "LicenseType.Name",
    "LicenseTypeId",
    "BusinessTypeId",
    "AccountId",
    "PaymentDate",
]
