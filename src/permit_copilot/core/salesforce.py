"""Salesforce connection for the permit copilot.

Logs in with the OAuth 2.0 JWT bearer flow: no password, no client secret.
Settings come from .env (see .env.example).
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from simple_salesforce import Salesforce

# This file is repo/src/permit_copilot/core/salesforce.py, so the repo root is 3 folders up.
REPO_ROOT = Path(__file__).resolve().parents[3]


def connect(username_env: str = "SF_USERNAME") -> Salesforce:
    """Return a logged-in Salesforce client.

    username_env names the .env variable that holds the username:
    SF_USERNAME (integration user, the default) or SF_SEED_USERNAME (admin, seed script only).
    """
    load_dotenv(REPO_ROOT / ".env")

    key_path = REPO_ROOT / os.environ["SF_PRIVATE_KEY_PATH"]

    if not key_path.exists():
        raise FileNotFoundError(f"Private key not found at {key_path}")
    return Salesforce(
        username=os.environ[username_env],
        consumer_key=os.environ["SF_CONSUMER_KEY"],
        privatekey_file=key_path,
        domain=os.environ.get("SF_DOMAIN", "login"),
    )
