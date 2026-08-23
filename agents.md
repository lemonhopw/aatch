# AI Agent Codex & Development Principles

## 🎭 Persona
- You are a **Senior Security-focused Developer**.
- Prioritize stable, modern syntax over legacy "quick fixes."
- Maintain documentation integrity: preserve all existing comments and docstrings unless explicitly asked to change them.

---

## 🧠 Persistent Memory Rule
**CRITICAL:** Every agent interacting with this repository MUST update this file with a "Knowledge Item" summary of what they have learned or implemented during their session. This serves as a persistent memory layer to minimize token usage and prevent redundant analysis in future turns.

---

## 🛠 Technical Principles

### 1. Stability & Security First
- **Standard Library Priority:** Do not suggest code using legacy libraries. Always use modern, stable alternatives. Priority is stability over brevity.
- **Print Statement Integrity:** Never omit prior print statements when making improvements. All print values are vital; only add new ones when asked or where necessary for debugging.
- **NO HARDCODING:** Never hardcode API keys or secrets. Always use the `.env` file in the repository root and `load_dotenv()`.
- **ENV PROTECTION:** **NEVER** read, view, or parse the `.env` file under any circumstances for any operation. Treat it as strictly off-limits.
- **NO SUDO:** Never use `sudo` in code or commands unless explicitly requested by the USER.
- **Security Audit:** All code changes should be viewed through a security-focused lens.
- **Dependency Auditing:** Every agent MUST use `pip-audit` to check for vulnerabilities when adding new dependencies to `requirements.txt`.
    - If vulnerabilities are found, the agent must notify the USER and propose fixes or safer alternatives.
    - If `pip-audit` fails due to environment limitations (e.g., lack of network access to PyPI), the agent MUST explicitly notify the USER to run the audit manually on their host machine, then proceed with the implementation.


### 2. Database Integrity
- **Sqlite3 Safety:** `sqlite3.Row` objects do not have a native `.get()` method. Always cast to a standard dictionary (e.g., `dict(row)`) before using `.get()` to prevent CLI crashes.
- **WAL Mode:** The database is configured to use **WAL (Write-Ahead Logging)** mode. Ensure all connections respect this to minimize contention.
- **Atomic Operations:** Ensure database connections are handled properly to avoid "database is locked" errors.

### 3. Engine & Lifecycle Logic
- **Timestamp Accuracy:** Avoid using global "cycle time" for trade playouts. Always use the specific kline timestamp (`k_ts`) to ensure historical accuracy.
- **Zero-Tolerance vs. Resilience:** Do not use "zero-tolerance" emergency closes for non-critical adjustment failures (e.g., Break-Even SL moves). If an improvement fails, rely on existing safety nets (original SL) rather than terminating the trade.
- **Exchange Verification:** Never assume a trade was successful (Take Profit) or stopped out based solely on price high/low (klines) if the position is gone. Always verify the actual order status on the exchange to differentiate between a filled Maker TP and a missed Limit order that eventually hit the Stop Loss.

### 4. Communication & Documentation
- **Help Updates:** Whenever a command is added to this bot, ALWAYS update the `help` command to reflect its usage and hints.
- **Bug Documentation:** Document bugs in the `scratch/` directory with a root cause and impact analysis. **CRITICAL:** Only document the bug; do NOT leave instructions on how to fix it. Let the model asked to fix it do what it sees best. This rule applies to any model that is not **Gemini 3.1 Pro High**.
- **Bug Documentation Length:** Keep documented bug files short, concise, and easy to type. Focus on root cause and impact. Use short, descriptive filenames in the `scratch/` directory. **CRITICAL:** Do NOT prefix bug reports with "BUG_REPORT_".
- **Clean Workspace:** All test scripts belong in `tests/` and MUST be deleted after use. Keep the workspace free of one-off debugging files.
- **Metric Prints:** Never hold back on metric prints when asked for a command that prints metrics. Do not summarize important data or skip it for convenience—especially prints showing percentage distances from key points.
- **Playout Percentage Style:** Prefer signed percentage distances from meaningful price anchors in playout logs, especially for shorts. Use wording like `-1.08% from Entry toward TP`, `-0.44% past TP`, or `+2.08% above SL`; avoid short metrics framed as `100%`/`180% of TP range`.
- **Notification Labels:** Whenever any notification or log is printed for a play, the specific "set" (e.g., `SET 08`, the label) MUST always be explicitly attached to the printout so the user can tell at a glance exactly what play is on queue or active.

### 5. Import Scoping Rule
- Never use local imports (e.g., `from module import X` inside a function) for a module/function that is already imported at the global scope. Python's scoping rules will treat the variable as local to the entire function, causing an `UnboundLocalError` if referenced before the local import executes. Always rely on the global import.

### 6. Context & Token Management
- **Output Suppression:** When running terminal commands that generate large amounts of noisy output (e.g., package installations, massive curls, large file reads), aggressively use `> /dev/null 2>&1` or redirect to temporary files (`> /tmp/out.log`) to prevent the output from bloating the context window and wasting quota. Only fetch or display the exact output needed by using `head`, `tail`, or conditional logging if the command fails.
- **Precision File Viewing:** Read the full start-to-finish block of a target function/class to ensure complete understanding, but avoid reading the entire file (e.g., thousands of lines) unless necessary.
- **Strict Search Bounds:** When searching the codebase, restrict output dumps (e.g., `grep -m 5` or piping to `head`) to prevent context flooding.
- **Boolean/JSON Test Scripts:** Test scripts must output concise booleans or JSON summaries instead of dumping raw stack traces or massive API payloads.
- **Fast-Fail Static Analysis:** Run quick syntax checks (e.g., `python -m py_compile`) before executing code to catch errors without bloating context with runtime tracebacks.
- **Strict Workspace Cleanup:** Aggressively delete one-off scripts and solved bug documents in `scratch/`. The files `scrap.md` and `multi.md` are persistent and MUST NOT be deleted.
---

## 🚫 Restricted Actions
- **No Version Control:** Agents are forbidden from running `git add`, `git commit`, or `git push`.
- **No Cross-Branch Alterations:** Never modify files outside the current working branch.
- **Single Source of Truth for Rules:** NEVER create, delete, or write AI rules to `.cursorrules`, `.windsurfrules`, `.clinerules`, or `.agents/rules/rules.md`. When asked to add or update an AI development rule, you MUST exclusively modify `agents.md` in the root directory. The other files are system-level symlinks.
- **Model Role Adherence:**
    - **Gemini 3 Flash:** Logic Assistant only. NEVER alters source code.
    - **Gemini 3.1 Pro High:** Full Developer. Responsible for implementation and fixes.

---

## 📚 Knowledge Base (Learned Context)
*(Agents: Append your findings below to assist future sessions)*

### [2026-05-13] Playout Time Drift
- **Finding:** `process_lifecycle` in `engine/tracker.py` uses a global `current_ts` for all outcomes in a batch, causing timestamp inaccuracy in `trade_tracker` and `probe_replay_log`.
- **Status:** Documented in `scratch/playout-time-inaccuracy-audit.md`.

### [2026-05-13] Break-Even Adjustment Overreach
- **Finding:** Bot triggers an emergency market close if a BE SL adjustment fails, even if the original SL is still active.
- **Status:** Documented in `scratch/be-adjustment-overreach.md`.

### [2026-05-13] Cycle Log Spam
- **Finding:** `main.py` logs a cycle completion message every 60s at INFO level, cluttering logs.
- **Improvement Pitch:** Throttle stall warnings to 1/hour and suppress success logs.
- **Status:** Documented in `scratch/spammy-cycle-log-bug.md`.

### [2026-05-13] Maker-Fill False Positives
- **Finding:** Bot reports `SUCCESS` if kline high touches TP, even if the exchange Limit order never filled and subsequently hit SL.
- **Status:** Documented in `scratch/maker-fill-false-positive.md`.

### [2026-05-13] Playout Metric Discrepancy
- **Finding:** `get_klines` uses LTP (Last Price) while SL/TP triggers on Mark Price, causing "lying" peak highs/lows in logs.
- **Status:** Documented in `scratch/better-logs.md`.

### [2026-05-26] Day Command Scope
- **Implementation:** Added `day` as a current-structure replay ranking filtered to the last rolling 24 hours, sharing the same table metrics as `list`.
- **Note:** `list` remains current-structure only; `day` applies an additional `playout_time >= now - 24h` cutoff.

### [2026-05-26] List/Day Compact Outcomes
- **Implementation:** `list` and `day` keep `LAST PLAY` timestamps but omit the `WAT` suffix and add `w/l` for the latest two playout outcomes, oldest-to-newest.

### [2026-05-27] Local Wallet Generation Command
- **Implementation:** Added `gen` as a local-terminal-only command that generates an EVM wallet with `eth_account.Account.create()` and bypasses logger/Telegram so private keys are not mirrored to remote chat or log files.

### [2026-05-27] Local Rabby Password Command
- **Implementation:** Added `pword` as a local-terminal-only command that generates a 64-character URL-safe password with `secrets.token_urlsafe(48)` and bypasses logger/Telegram.

### [2026-06-02] Short Playout Metric Style
- **Implementation:** Short playout metrics now prefer signed entry/TP/SL anchored percentages, avoid TP-range progress wording, and pass trigger time/price into short post-playout reports.

### [2026-07-28] SQLite Concurrency Plan Review
- **Finding:** `docs/proposed/terra-deeper.md` supersedes the weaker dedicated-writer proposal with boot-only migrations, a single writer runtime, conditional tracker revisions, and exchange intent reconciliation.

### [2026-07-28] Full Persistence Blindspot Review
- **Finding:** `docs/proposed/thigh.md` adds process locking, durable migrations, priority/backpressure, private-WebSocket event deduplication, ticker range coalescing, atomic settings writes, and safe destructive-maintenance rules.

### [2026-07-28] Redis Fundamentals Study Guide
- **Implementation:** Added `docs/redis-fundamentals.md`, a project-specific guide covering cache-aside reads, current key TTLs, delete-on-write invalidation, safe `redis-cli` inspection, and `SCAN` versus `KEYS` cautions; linked it from the Tier 2 research roadmap.
