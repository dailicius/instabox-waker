# instabox-waker

Keeps a free-plan Instabox sandbox waking up after its cooldown ends, and serves a
small dashboard for it on GitHub Pages.

- `waker.yml` runs every 5 minutes: reads the machine state with the Instabox API,
  calls `POST /v1/machines/{id}/wake` only when the machine is `suspended`
  (auto-paused), its `desiredState` is still `running`, and `cooldownUntil` has passed,
  then refreshes `docs/snapshot.json` for the dashboard.
- `keepalive.yml` makes a small monthly commit so GitHub keeps scheduled workflows enabled.
- `docs/index.html` is the dashboard, published with GitHub Pages from `/docs`.
  It polls the sandbox's live stats endpoint (`:8090`) while the machine is running and
  falls back to `docs/snapshot.json` (committed by the workflow) while it is paused.
- `scripts/update_snapshot.py` writes `docs/snapshot.json` from the machine API plus
  static guest info from the live stats endpoint; it only writes when something changed.

Dashboard: https://dailicius.github.io/instabox-waker/

Secrets used by the workflow (Settings → Secrets and variables → Actions):

- `INSTABOX_API_KEY` — Instabox API key with `machines:read` and `machines:write`
- `INSTABOX_MACHINE_ID` — machine ID to wake (e.g. `m_...`)

The waker only wakes machines that paused themselves; a machine you suspended or
stopped manually stays that way. Free-plan limits (max 480 minutes per run and
cooldowns) still apply.

The live stats endpoint is served inside the sandbox by `instabox-stats.service`
(source: `/data/workspace/instabox-stats/server.py` in the sandbox) and published
with `instabox-port publish 8090`. The in-box service reads the Instabox API key from
the sandbox's CLI credentials; the dashboard never sees that key.
