#!/usr/bin/env python3
"""Fetch Cafe Bazaar's public install range and embed it directly in Afra's HTML."""

import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PACKAGE = "ir.afshin.emla"
ENDPOINT = "https://api.cafebazaar.ir/rest-v1/process/AppDetails"
DATA_OUTPUT = Path("data/cafebazaar-installs.json")
HTML_OUTPUT = Path("afra.html")
COUNTER_PATTERN = re.compile(
    r'(<span class="bazaar-installs" id="afra-bazaar-installs"[^>]*>).*?(</span>)',
    re.DOTALL,
)
PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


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
        raise SystemExit(
            f"Cafe Bazaar API returned status {properties.get('statusCode')}: "
            f"{properties.get('errorMessage')}"
        )

    reply = (result.get("singleReply") or {}).get("appDetailsReply") or {}
    stats = reply.get("stats") or {}
    installs = stats.get("installCountRange")
    if installs is None or str(installs).strip() == "":
        raise SystemExit(
            "Cafe Bazaar response did not contain stats.installCountRange; "
            "keeping the previous value."
        )

    installs = str(installs).strip()
    DATA_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "package": PACKAGE,
        "installs": installs,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source": "Cafe Bazaar",
    }
    DATA_OUTPUT.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    html = HTML_OUTPUT.read_text(encoding="utf-8")
    match = COUNTER_PATTERN.search(html)
    if not match:
        raise SystemExit(
            "Could not find the Cafe Bazaar counter span inside the Bazaar button in afra.html; "
            "the HTML was not changed."
        )
    visible_count = installs.translate(PERSIAN_DIGITS)
    replacement = match.group(1) + visible_count + " نصب تا الان" + match.group(2)
    HTML_OUTPUT.write_text(
        html[:match.start()] + replacement + html[match.end():], encoding="utf-8"
    )
    print(f"Updated Cafe Bazaar install count: {installs}")
    print(f"Embedded install count in afra.html: {visible_count}")


if __name__ == "__main__":
    main()
