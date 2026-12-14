"""Detect newly published weekly flyers and send a Firebase Cloud Messaging (FCM v1) topic push.

Usage:
  1. Before deploying dist/ to GitHub Pages:
     python scripts/notify-fcm.py --check-changes https://zbrfey.github.io/Matjakta/sources.json
     (writes `changed`, `changed_chains`, and `week` to $GITHUB_OUTPUT if set)

  2. After GitHub Pages deployment succeeds:
     FIREBASE_SERVICE_ACCOUNT='<json>' python scripts/notify-fcm.py --send --chains "REMA 1000, KIWI" --week 51
     (skips gracefully with exit code 0 if FIREBASE_SERVICE_ACCOUNT is not configured)
"""
from datetime import date
from pathlib import Path
import argparse
import json
import os
import sys
import requests

ROOT = Path(__file__).resolve().parent.parent
DIST_SOURCES = ROOT / "dist" / "sources.json"
APP_SOURCES = ROOT / "app" / "sources.json"
FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"


def load_local_sources() -> dict:
    path = DIST_SOURCES if DIST_SOURCES.exists() else APP_SOURCES
    return json.loads(path.read_text(encoding="utf-8"))


def catalog_map(payload: dict) -> dict[str, tuple[str, str]]:
    """Return {chain_id: (catalog_id_or_ends, display_name)}."""
    out = {}
    for s in payload.get("sources") or []:
        key = s.get("catalogId") or s.get("ends") or s.get("dates") or ""
        out[s["id"]] = (str(key), s.get("label") or s.get("name") or s["id"])
    return out


def format_nb_list(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} og {items[1]}"
    return ", ".join(items[:-1]) + f" og {items[-1]}"


def write_github_output(values: dict[str, str]):
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if not gh_out:
        return
    with open(gh_out, "a", encoding="utf-8") as fh:
        for k, v in values.items():
            fh.write(f"{k}={v}\n")


def check_changes(live_url: str) -> int:
    local = load_local_sources()
    local_map = catalog_map(local)
    week = str(date.today().isocalendar().week)

    try:
        resp = requests.get(live_url, timeout=20)
        if resp.status_code == 404:
            print(f"Live sources.json not found yet ({live_url}); treating as initial deploy (no push).")
            write_github_output({"changed": "false", "changed_chains": "", "week": week})
            return 0
        resp.raise_for_status()
        live = resp.json()
    except Exception as exc:
        print(f"Could not fetch live sources.json ({exc}); skipping automatic push to avoid duplicates.")
        write_github_output({"changed": "false", "changed_chains": "", "week": week})
        return 0

    live_map = catalog_map(live)
    changed_names = [
        name
        for cid, (new_key, name) in local_map.items()
        if live_map.get(cid, ("", ""))[0] != new_key
    ]

    changed = "true" if changed_names else "false"
    chains_str = ", ".join(changed_names)
    print(f"Flyer diff against live site: changed={changed}, week={week}, chains={chains_str or '(none)'}")
    write_github_output({"changed": changed, "changed_chains": chains_str, "week": week})
    return 0


def send_fcm(chains_csv: str, week: str, topic: str) -> int:
    raw_sa = (os.environ.get("FIREBASE_SERVICE_ACCOUNT") or "").strip()
    if not raw_sa:
        print("FIREBASE_SERVICE_ACCOUNT secret is not set; skipping FCM push notification.")
        return 0

    if raw_sa.startswith("{"):
        sa_info = json.loads(raw_sa)
    else:
        sa_info = json.loads(Path(raw_sa).read_text(encoding="utf-8"))

    project_id = sa_info.get("project_id")
    if not project_id:
        raise ValueError("FIREBASE_SERVICE_ACCOUNT JSON is missing 'project_id'.")

    from google.auth.transport.requests import Request
    from google.oauth2 import service_account

    credentials = service_account.Credentials.from_service_account_info(sa_info, scopes=[FCM_SCOPE])
    credentials.refresh(Request())

    chains = [c.strip() for c in chains_csv.split(",") if c.strip()]
    week_label = week or str(date.today().isocalendar().week)
    title = f"Nye tilbudsaviser for uke {week_label}!"
    if chains:
        body = f"{format_nb_list(chains)} har nye tilbud klare i Matjakta."
    else:
        body = "Ukens ferske tilbudsaviser er klare i Matjakta."

    payload = {
        "message": {
            "topic": topic,
            "notification": {
                "title": title,
                "body": body,
            },
            "android": {
                "priority": "high",
                "notification": {
                    "channel_id": "weekly_flyers",
                    "color": "#1a7f37",
                },
            },
            "data": {
                "title": title,
                "body": body,
                "week": str(week_label),
                "chains": ", ".join(chains),
            },
        }
    }

    url = f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {credentials.token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        json=payload,
        timeout=25,
    )
    if not resp.ok:
        print(f"FCM send failed ({resp.status_code}): {resp.text}", file=sys.stderr)
        resp.raise_for_status()

    print(f"Sent FCM push to topic '{topic}': {title} — {body} ({resp.json().get('name')})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check for new flyers and send FCM topic notifications.")
    parser.add_argument("--check-changes", metavar="LIVE_URL", help="Compare dist/sources.json against live URL")
    parser.add_argument("--send", action="store_true", help="Send FCM v1 notification to topic")
    parser.add_argument("--chains", default="", help="Comma-separated list of updated chain names")
    parser.add_argument("--week", default="", help="ISO week number for notification title")
    parser.add_argument("--topic", default="weekly_flyers", help="FCM topic name (default: weekly_flyers)")
    args = parser.parse_args()

    if args.check_changes:
        return check_changes(args.check_changes)
    if args.send:
        return send_fcm(args.chains, args.week, args.topic)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
