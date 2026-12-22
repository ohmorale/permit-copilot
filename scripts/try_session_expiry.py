"""Prove the server survives an expired Salesforce session.

Revokes the current access token (what a timeout does), then queries again.
simple-salesforce sees INVALID_SESSION_ID, repeats the JWT login and retries.

Run: uv run python scripts/try_session_expiry.py
"""

from permit_copilot.core.salesforce import connect

COUNT = "SELECT COUNT() FROM BusinessLicenseApplication"


def tail(session_id: str) -> str:
    """Last 6 characters only: a session ID is a password while it's valid."""
    return "..." + session_id[-6:]


def main() -> None:
    sf = connect()
    print("Logged in. Session", tail(sf.session_id))
    print("Applications:", sf.query(COUNT)["totalSize"])

    revoke_url = f"https://{sf.sf_instance}/services/oauth2/revoke"
    response = sf.session.post(revoke_url, data={"token": sf.session_id})
    response.raise_for_status()
    print("Revoked session", tail(sf.session_id))

    print("Applications:", sf.query(COUNT)["totalSize"])  # 401 inside, then re-login
    print("Still working. New session", tail(sf.session_id))


if __name__ == "__main__":
    main()
