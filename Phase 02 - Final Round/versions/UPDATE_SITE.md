# How to update the team website

One command (from the repo root; needs `pip install pyyaml`):

```
python "Phase 02 - Final Round/versions/build_site.py"
```

It writes `versions/_site/` (not committed). To look at it: `python -m http.server 8781 -d "Phase 02 - Final Round/versions/_site"`
and open http://localhost:8781/progress.html. GitHub publishes the site by itself when the team pushes.

## Add a result (Section 1/2/3 and Robot runs sessions)

Only real measured numbers. Never fill in a result that was not reported.

1. **A real run with files:** put them in `docs/runs/` named `YYYY-MM-DD_v46<build>_<kind>_run<N>.<ext>`
   (e.g. `2026-12-12_v46y1_s1_run1.log`, `.track.csv`, `.map`, `.html`). The page lists them by itself:
   `_s1_` -> Section 1; `_maze_`, `_cam_`, `_full_` -> Section 2; `_full_` -> Section 3.
   `.html` / `.svg` / `.png` files open on the site; the rest link to GitHub.
2. **A hardware-log entry:** add it to `docs/GuardianBot_v4.6_hw_test_log.md` as usual (`## 12 Dec 2026 – ...`).
   A heading that names the build and `run N` (e.g. `v4.6y1 ... run 1`) is shown next to that run's files.
   Headings with "Section 1", "maze", "Section 3", ... show up in that section's panel (see `log_match`).
3. **Status, summary lines, Webots results, open problems:** edit `versions/progress/section1.yaml`
   (`section2.yaml`, `section3.yaml`; robot-wide drive tests and news in `robot.yaml`). Each result is
   `{date, result, status, link}`; status = pass / partial / fail / pending / info; `link` is repo-relative
   (inside `Phase 02 - Final Round`).
4. Rebuild with the command above and commit the data files together with the log entry.
