#!/usr/bin/env python3
"""
One-time YouTube OAuth setup helper.
Reads client_secrets.json (downloaded from Google Cloud Console),
runs local OAuth consent, saves token.json, and prints secrets for GitHub Actions.
"""

import json
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

ROOT_DIR = Path(__file__).resolve().parent.parent
CLIENT_SECRETS = ROOT_DIR / "client_secrets.json"
TOKEN_FILE = ROOT_DIR / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    if not CLIENT_SECRETS.exists():
        raise FileNotFoundError(
            f"{CLIENT_SECRETS} not found. Download your Desktop OAuth 2.0 JSON "
            "from Google Cloud Console -> APIs & Services -> Credentials and save it as client_secrets.json."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    data = json.loads(creds.to_json())
    print("\nSaved token.json successfully!")
    print("Add these 3 secrets to GitHub Repository -> Settings -> Secrets and variables -> Actions:\n")
    print(f"YOUTUBE_CLIENT_ID     = {data.get('client_id')}")
    print(f"YOUTUBE_CLIENT_SECRET = {data.get('client_secret')}")
    print(f"YOUTUBE_REFRESH_TOKEN = {data.get('refresh_token')}")


if __name__ == "__main__":
    main()
