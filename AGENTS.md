# Agent Notes

## DB Runtime Routing

Future command/lifecycle work must integrate with the async DB runtime pattern
already established in `main.py`.

- Prefer `_read_db_async(cb)` for read-only SQLite access from async command
  paths.
- Prefer `_write_db_async(cb, critical=True)` for SQLite writes from async
  command paths. Use `critical=False` only for replay/research-style bulk work
  that is safe to run behind order-safety writes.
- Keep exchange I/O, notifications, cache invalidation, and manual simulations
  outside DB callbacks. The callback should only inspect or mutate SQLite state
  and return the data needed for later side effects.
- When a command needs live order sync, prepare DB-derived rows first, commit
  the DB work, then call `_sync_tp_rows()` or `_sync_sl_or_entry_rows()`.
- Reuse existing helpers before adding new ones:
  `_load_active_symbols_async()`, `_resim_active_symbols()`,
  `_load_tp_override_rows()`, `_load_live_tp_sync_rows()`,
  `_prepare_tp_sync_rows()`, `_update_global_sl_rows()`, and
  `_update_global_tp_rows()`.
- Do not introduce new direct `get_db_connection()` calls in `main.py` command
  branches unless the surrounding slice explicitly keeps that branch out of the
  runtime migration. If a raw call remains, document why in `wip/journal.md`.
- Add focused runtime tests for each routed slice with `get_db_connection`
  patched to raise. This proves the command uses the runtime wrappers.
- Update `wip/journal.md` before and after each slice with expected
  improvements, implementation details, verification commands, and the next
  safe slice.

## Test Environment

- Tests set `X101_SKIP_BYBIT_TIME_SYNC=1` so importing `utils.exchange` does not
  make real Bybit requests inside the sandbox.
- Production DNS routing is handled by `utils.dns_patch`, imported first in
  `main.py`, and already uses Google DNS (`8.8.8.8` / `8.8.4.4`).

## Prompt Archival

- When the user provides a raw prompt that drives creation or modification of a
  file, append an exact copy of that prompt to `misc/sub.md` **before**
  executing the work.
- Each entry should be preceded by a date header (`## YYYY-MM-DD`) and the
  target file/context so entries stay traceable.
- Do **not** duplicate a prompt that already exists verbatim in `misc/sub.md`.
- This file serves as long-term memory of the original instructions that shaped
  each piece of work in the repo.
