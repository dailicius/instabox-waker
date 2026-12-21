# instabox-waker

Keeps a free-plan Instabox sandbox waking up after its cooldown ends.

- `waker.yml` runs every 5 minutes: reads the machine state with the Instabox API,
  and only calls `POST /v1/machines/{id}/wake` when the machine is `suspended`
  (auto-paused), its `desiredState` is still `running`, and `cooldownUntil` has passed.
- `keepalive.yml` makes a small monthly commit so GitHub keeps scheduled workflows enabled.

Secrets used by the workflow (Settings → Secrets and variables → Actions):

- `INSTABOX_API_KEY` — Instabox API key with `machines:read` and `machines:write`
- `INSTABOX_MACHINE_ID` — machine ID to wake (e.g. `m_...`)

The waker only wakes machines that paused themselves; a machine you suspended or
stopped manually stays that way. Free-plan limits (max 480 minutes per run and
cooldowns) still apply.
