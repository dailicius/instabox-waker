#!/usr/bin/env python3
"""Write docs/snapshot.json: machine state from the Instabox API plus static guest info.

The machine API is reachable even while the sandbox is paused, so the GitHub Pages
dashboard can show the real state and cooldown countdown when the in-box stats
endpoint is unreachable. Only changes to the machine object or the static guest
info are written, to avoid a commit on every scheduled run.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_PATH = ROOT / "docs" / "snapshot.json"
MACHINE_FIELDS = (
    "id", "name", "state", "desiredState", "maxRunMinutes", "runStartedAt",
    "cooldownUntil", "createdAt", "free", "autoSuspendAfterSeconds",
    "template", "spec", "runtime", "readyAt", "guestUser", "autoSuspendedAt",
    "cooldownReason",
)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def fetch_json(url, headers=None, timeout=15):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def static_guest(stats):
    g = stats.get("guest") or {}
    mem = g.get("mem") or {}
    root = (g.get("disk") or {}).get("root") or {}
    data = (g.get("disk") or {}).get("data") or {}
    out = {
        "hostname": g.get("hostname"),
        "os": g.get("os"),
        "osId": g.get("osId"),
        "kernel": g.get("kernel"),
        "arch": g.get("arch"),
        "cpuModel": g.get("cpuModel"),
        "cpus": g.get("cpus"),
        "memTotal": mem.get("total"),
        "diskRootTotal": root.get("total"),
        "diskDataTotal": data.get("total"),
    }
    return out if out.get("os") else None


def main():
    api_key = os.environ.get("API_KEY") or os.environ.get("INSTABOX_API_KEY")
    machine_id = os.environ.get("MACHINE_ID") or os.environ.get("INSTABOX_MACHINE_ID")
    api_base = (os.environ.get("INSTABOX_API_URL") or "https://api.instabox.sh").rstrip("/")
    if not api_key or not machine_id:
        print("::warning::snapshot skipped: API_KEY / MACHINE_ID missing")
        return 0

    try:
        raw = fetch_json(
            f"{api_base}/v1/machines/{machine_id}",
            headers={"X-API-Key": api_key, "Accept": "application/json"},
            timeout=20,
        )
    except Exception as e:
        print(f"::warning::snapshot: GET machine failed: {type(e).__name__}: {e}")
        return 0

    machine = {k: raw[k] for k in MACHINE_FIELDS if k in raw}

    existing = {}
    try:
        existing = json.loads(SNAPSHOT_PATH.read_text())
    except Exception:
        pass

    guest = existing.get("guest")
    if machine.get("state") == "running":
        suffix = machine_id[2:] if machine_id.startswith("m_") else machine_id
        live_url = os.environ.get("LIVE_URL") or f"https://8090-{suffix}.instabox.tech/stats.json"
        try:
            stats = fetch_json(live_url, headers={"Accept": "application/json"}, timeout=8)
            new_guest = static_guest(stats)
            if new_guest:
                guest = new_guest
        except Exception as e:
            print(f"::warning::snapshot: live stats unavailable, keeping previous guest info: {type(e).__name__}")

    if existing.get("machine") == machine and existing.get("guest") == guest:
        print(f"snapshot unchanged (state={machine.get('state')} maxRunMinutes={machine.get('maxRunMinutes')})")
        return 0

    snapshot = {"fetchedAt": now_iso(), "machine": machine}
    if guest:
        snapshot["guest"] = guest
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    print(f"snapshot updated: state={machine.get('state')} desired={machine.get('desiredState')} "
          f"cooldownUntil={machine.get('cooldownUntil')} maxRunMinutes={machine.get('maxRunMinutes')} "
          f"runStartedAt={machine.get('runStartedAt')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
