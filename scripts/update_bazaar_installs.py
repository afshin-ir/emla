#!/usr/bin/env python3
"""Fetch the public Cafe Bazaar install range for Afra and update the site data file."""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PACKAGE = "ir.afshin.emla"
ENDPOINT = "https://api.cafebazaar.ir/rest-v1/process/AppDetails"
OUTPUT = Path("data/cafebazaar-installs.json")


def main() -> None:
    payload = {
        "properties": {
            "language": 2,
            "clientID": "afra-github-action",
            "deviceID": "afra-install-counter",
            "clientVersion": "web",
        },
        "singleRequest": {
            "appDetailsRequest": {"packageName": PACKAGE, "referrer": ""}
        },
    }
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
            "User-Agent": "Mozilla/5.0 (compatible; AfraInstallCounter/1.0)",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise SystemExit(f"Could not retrieve Cafe Bazaar app data: {error}") from error

    properties = result.get("properties") or {}
    if properties.get("statusCode", 200) != 200:
        raise SystemExit(f"Cafe Bazaar API returned status {properties.get('statusCode')}: {properties.get('errorMessage')}")

    reply = (result.get("singleReply") or {}).get("appDetailsReply") or {}
    stats = reply.get("stats") or {}
    installs = stats.get("installCountRange")
    if installs is None or str(installs).strip() == "":
        raise SystemExit("Cafe Bazaar response did not contain stats.installCountRange; keeping the previous value.")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "package": PACKAGE,
        "installs": str(installs).strip(),
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source": "Cafe Bazaar",
    }
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated Cafe Bazaar install count: {data['installs']}")


if __name__ == "__main__":
    main()
