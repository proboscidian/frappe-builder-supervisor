# Operations & Recovery Runbook

## 1. Snapshot & Rollback a Broken Page

Every mutation made through the Frappe Builder connector can be backed up first:

```bash
# Save a timestamped snapshot of a page (both blocks and draft_blocks)
python3 tools/frappe_builder_bridge.py snapshot "<Builder Page Name>"

# Restore draft_blocks from a saved snapshot JSON
python3 tools/frappe_builder_bridge.py restore-draft "<Builder Page Name>" snapshots/<snapshot-file>.json
```

If a bad layout was accidentally published:
1. Restore the prior known-good `blocks` tree into `draft_blocks` using `restore-draft --from-live`.
2. Verify the preview in Chrome DevTools.
3. Explicitly re-publish the restored draft (`publish --yes-publish`).

## 2. Clearing Frappe Website Cache

If published edits do not appear on the public route immediately:
* **Local / SSH Bench:**
  ```bash
  bench --site <site-name> clear-website-cache
  ```
* **Frappe Desk UI:** Open **Website Settings** or **Clear Cache** from the user menu.

## 3. Credential & Auth Troubleshooting

* **HTTP 401 / 403:** Verify `FRAPPE_API_KEY` and `FRAPPE_API_SECRET` in `.env`, confirm the user has Read/Write permissions on `Builder Page`, `Builder Component`, `Builder Token`, and `File`, and ensure `FRAPPE_URL` has no trailing slash mismatch.
* **Publish Blocked Locally:** By default `FRAPPE_ALLOW_PUBLISH=false` prevents accidental live pushes. Set `FRAPPE_ALLOW_PUBLISH=true` in `.env` (or pass `--yes-publish` when explicitly authorized) only when ready to publish.

## 4. Syncing to Another Desktop

```bash
git pull
cp .env.example .env   # then add your staging API credentials
npx skills add frappe/builder -s '*' --copy -y -a antigravity
python3 -m unittest discover -s tests -v
```
