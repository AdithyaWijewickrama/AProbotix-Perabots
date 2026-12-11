# Two computers – how we work (competition day, 12 Dec 2026)

Read this first on either computer. Short version: **one code branch (`competition`), one message board (`tools/coord.py`), one computer flashes the robot at a time.**

## 1. Who does what

| | **PC1** (Claude Code) | **Victus** (HP Victus, Codex) |
|---|---|---|
| Board name | `pc1` (side sessions: `pc1-s2`, `pc1-s1`, …) | `victus` |
| Has | the robot on USB (S3 = COM14 boot / COM15 run, Mega), run logger, Field Kit | the fast CPU: Webots, SIL, PlatformIO builds |
| Tests | **real robot**: runs on the practice maze / arena, calibration, flashing, run logs in `docs/runs/` | **simulation**: Webots seeds, SIL, `offline-tests/run.sh`, PlatformIO builds of every image, for every new commit on `competition` |
| Owns this code | Section 2 maze + camera (`look()`, `runMaze()`, `needed()`, tile code, S2 values in `config.h`) – robot results drive it | `mega_body`, Section 1 (`runS1`), Section 3 (`runPhase3`), `offline-tests/`, `simulation/` |

Anything else: post `TAKING <file>` on the board first and `DONE <file> @ <commit>` after. If you need a change in code the other side owns, post `NEED …` (or put it on your own branch and ask for a merge).

## 2. Branches

- **`competition`** = the only branch the robot is flashed from. Both computers commit to it.
  - Before every push: `git pull --rebase origin competition`, then `bash "Phase 02 - Final Round/offline-tests/run.sh"` must end with all `PASS`.
  - Small commits. Never force-push. Never push to `main`.
  - Every change gets a line at the top of `Phase 02 - Final Round/docs/GuardianBot_v4.6_hw_test_log.md` (team rule). Pull right before you edit it.
- Experiments go on your own branch (`claude/…` on PC1, `chatgpt/…` on Victus) and are merged into `competition` only after the tests pass.
- Git identity on both computers: `AdithyaWijewickrama`. No AI co-author line.

## 3. Message board

Messages are on the GitHub branch `team/board`, one file per computer, so posting never conflicts and never touches your checkout.

```
python tools/coord.py whoami pc1        # once per computer (victus on the HP Victus)
python tools/coord.py read              # last 20 messages
python tools/coord.py send "RESULT S2 run 6: exit 240 s, tiles right, no wall hits @ abc1234"
python tools/coord.py watch             # print new messages as they come (Ctrl+C to stop)
```

Start every message with one word:

| Word | Means |
|---|---|
| `NEED` | a request to the other computer |
| `TAKING` / `DONE` | I start / finished a piece of work (give the commit) |
| `RESULT` | a test result (robot run or Webots) – numbers, commit, image |
| `ROBOT` | I have the robot on USB now (only this computer flashes it) |
| `FLASHED` | I flashed `<image>` from `<commit>` (brain or Mega) |
| `BLOCKED` | I am stuck on … |
| `INFO` | anything else |

Agents: read the board at the start of every task, after every push, and before flashing. Post `DONE` / `RESULT` after each finished step.

## 4. The robot

- **Only the computer that posted `ROBOT` flashes it**, and it posts `FLASHED <image> @ <commit>` right after. Mega only with the team's OK.
- Which brain is on it? Idle OLED line: `1:GO 2:MAZE 4:CAL` = `competition` (12 Dec merge or newer); `1:GO 2:MAZE 4:STOP` = computer 2's 11 Dec build; `READY 1:GO 3:S3 4:CAL` = older computer 1 build.
- Keys on `competition`: K1 = start (Section 1 onward), K2 = start at the maze entrance, K3 = Section 3 restart (uses the saved clues), **K4 idle = CAL** (white paper under + in front), **K4 during a run = STOP** (wheels zeroed, brain restarts – practice only; after a STOP do the white-paper routine again).
- Images: `esp32s3_brain_web` (Wi-Fi + Field Kit, testing only), `esp32s3_brain` (**competition, Wi-Fi off, rule 4.2**). Flash `esp32s3_brain` before the DO2 hand-over.
- Competition-day plan and rules: `Phase 02 - Final Round/docs/GuardianBot_competition_day_checklist.md`.

## 5. Tonight's order of work

1. **Victus:** switch to `competition`, run `offline-tests/run.sh`, build `esp32s3_brain`, `esp32s3_brain_web`, `mega_body`; Webots Section 2 seeds 0–2 and a full mission (S1 → S2 → S3) with `SIL_ROBOT`. Post `RESULT` (time, clues right, collisions) per seed.
2. **PC1:** flash `esp32s3_brain_web` from `competition`, white-paper power-on, K4, Section 2 run on the practice maze. Post `RESULT` (exit time, tiles found vs real, wall hits).
3. Fixes go to the owner of the code (section 1). Each fix: tests → push → board.
4. **Code freeze 06:00** (team can move it): after that only the last good commit is flashed as `esp32s3_brain` at DO2.
