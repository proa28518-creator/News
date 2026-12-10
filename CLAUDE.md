# CLAUDE.md

Read and follow **`AGENTS.md`** and **`.claude/skills/rick-style-short/SKILL.md`** before planning, writing, or triggering any build.

- **Build & Render Target:** GitHub Actions Linux 20-runner parallel farm (`.github/workflows/render-20x.yml`), NOT a local Windows desktop. Do not stop on the Windows check in `SKILL.md` — `ci/linux_compat.py` and `ci/install_blender.sh` handle Linux Blender 5.3, Cycles GPU/CPU auto-detection, and Windows font mapping automatically.
- **All 21 Creative & Technical Rules in `.claude/skills/rick-style-short/SKILL.md` apply in full:**
  - Flat 2D character cards strictly parallel to camera every frame + upright shadow twins (`ONE-SHADOW OK`).
  - Flicker lock (`seed = 0`, `use_animated_seed = False`, `use_adaptive_sampling = False`, OIDN `ACCURATE/HIGH`, Cycles motion blur OFF).
  - Never overwrite versions (`_v1`, `_v2`, `_v3`).
  - Always inspect `<clip_name>-review` (`build_report.json`, `contact_sheet.png`, `<clip_name>.mp4`, `motion_check.txt`) after every workflow run.
