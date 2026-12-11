# AGENTS.md

AI coding agents (Codex and others):

1. **Read `TEAM.md` first (12 Dec 2026, competition day).** Two computers work together: PC1 (Claude Code, robot on USB) and the HP Victus (Codex, simulation + builds). Work on branch `competition`, talk through the board: `python tools/coord.py read` / `send "…"`. On the HP Victus your board name is `victus` (`python tools/coord.py whoami victus` once).
2. Then `Phase 02 - Final Round/docs/GuardianBot_competition_day_checklist.md` (rules, DO2/DO1 plan) and the top ~10 entries of `Phase 02 - Final Round/docs/GuardianBot_v4.6_hw_test_log.md` (newest first).
3. Older background: `handoff/README.md` (10 Dec), `CLAUDE.md`, `HANDOFF.md`.

Team rules: no AI co-author line; log every change in `Phase 02 - Final Round/docs/GuardianBot_v4.6_hw_test_log.md`; run `bash "Phase 02 - Final Round/offline-tests/run.sh"` before every push; never force-push, never push to `main`; flash or drive the robot only when the team asks and only from the computer that posted `ROBOT` on the board. Answer the team in plain, short English.
