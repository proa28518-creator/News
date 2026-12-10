# AGENTS.md — Muse Agent & AI Build Supervisor Playbook

This repository adapts the **Cartoon Shorts Kit (`rick-style-short`)** — originally built for a single Windows workstation — to run headlessly on **Linux across a 20-runner parallel GitHub Actions render farm**, supervised by **Muse Agent** (or Claude Code / any CI coding agent).

> **Important override to `SKILL.md` "FIRST RUN":**
> `SKILL.md` says *"This skill needs Claude Code on a Windows PC."* Ignore that local-PC check in this repository: `ci/linux_compat.py`, `ci/install_blender.sh`, and `.github/workflows/render-20x.yml` provide full Linux + headless Blender 5.3 + Cycles CPU/GPU auto-detection + Windows font mapping across 20 parallel GitHub Actions runners. All creative, camera, animation, lighting, character, sound, and quality-gate rules in `.claude/skills/rick-style-short/SKILL.md` remain **strictly mandatory**.

---

## 1. Required Reading Before Authoring or Fixing Any Story

1. **Master Skill & 21 Non-Negotiable Rules:** `.claude/skills/rick-style-short/SKILL.md`
2. **Phase References (read the reference for the phase you are working on):**
   - Story, hook, pace & research metrics: `.claude/skills/rick-style-short/references/research.md`
   - Camera rules (813 measured framings): `.claude/skills/rick-style-short/references/camera.md`
   - Animation timing at 24 fps: `.claude/skills/rick-style-short/references/animation.md`
   - 2D character cards, rig, walks & lip sync: `.claude/skills/rick-style-short/references/characters.md`
   - Poly Haven sets, lighting, AgX & Cycles flicker lock: `.claude/skills/rick-style-short/references/world.md`
3. **Reference Worked Code (do NOT render `01-salted-cows` as-is; its custom painted signs, cow GLB, and VO are omitted):**
   - `kit/rick-match/stories/01-salted-cows/` (template scripts: `anim_r5_wallst.py`, `anim_r5_flood.py`, `sets.py`, `shotlib.py`, `camlib.py`, `rig/toonrig.py`, `chars/cast.py`)
   - Working end-to-end minimal shot: `ci/smoke_scene.py`

---

## 2. Architecture of the 20-Runner GitHub Actions Pipeline

### Workflows
| Workflow File | Purpose | Trigger |
|---|---|---|
| `.github/workflows/smoke-test.yml` | Fast syntax/AST/font verification across all 140+ `.py` files + 4-shard Blender 5.3 Cycles render & gates on `ci/smoke_scene.py` | `push`, `pull_request`, `workflow_dispatch` |
| `.github/workflows/render-20x.yml` | **Main 20-Runner Parallel Render Farm**: warms assets & scene cache on 1 runner -> shards frames across up to **20 parallel runners** -> merges PNGs, encodes MP4, builds contact sheet, runs all quality gates | `workflow_dispatch` |
| `.github/workflows/assemble-reel.yml` | Downloads approved `-frames` artifacts from section runs, concatenates `1080x1920` @ 24 fps master + `720x1280` mobile MP4, mixes VO (`-14 LUFS`) & music (`-31 LUFS`), verifies `0` freezes | `workflow_dispatch` |

### Why 3 Stages in `render-20x.yml`?
1. **Stage 1 — `prepare` (1 runner):**
   - Restores/populates cached `/opt/blender` (Blender 5.3 + `numpy, Pillow, scipy, opencv-python-headless, matplotlib, requests, soundfile` inside Blender's Python) and `kit/rick-match/assets` (Poly Haven CC0 textures, HDRIs, models).
   - Runs `ci/linux_compat.py` (rewrites `C:\cartoon-kit`, maps Windows fonts via `fc-match` into `/opt/winfonts`, enables Cycles GPU->CPU auto-fallback, strips BOMs, patches Linux `watchdog.py`).
   - Pre-warms the scene once (`--facesonly` or `--simonly`, or `shot_bake.py` in `baked` mode). **Fail-fast:** if a Python error, missing asset, or `LIGHT RULE BROKEN` occurs, Stage 1 fails in <60s without burning 20 parallel runners.
2. **Stage 2 — `render_shard` (`max-parallel: 20`):**
   - `ci/plan_shards.py` divides `--frames` evenly across up to 20 shards (e.g. `1-228` -> ~11-12 frames per runner).
   - Every shard restores cached Blender + Poly Haven assets + `scene-prep` bundle (pre-built `.blend` set cache & painted faces) and renders only its assigned frames under `watchdog.py` stall protection.
   - Flicker lock (`seed = 0`, `use_animated_seed = False`, `use_adaptive_sampling = False`, OIDN `ACCURATE/HIGH`) guarantees **zero seam or denoiser drift** across shard boundaries.
3. **Stage 3 — `merge_and_gate` (1 runner):**
   - Collects all 20 shard PNG sequences into `merged_frames/f0001.png .. fNNNN.png`.
   - Runs `ci/run_gates.py` and uploads two separate artifacts:
     - **`<clip_name>-review` (~2–5 MB — ALWAYS inspect this first!):** `<clip_name>.mp4`, `contact_sheet.png`, `build_report.json`, `SUMMARY.md`, `motion_check.txt`, motion plots.
     - **`<clip_name>-frames` (lossless 16-bit PNGs):** used for partial re-renders or final reel assembly in `assemble-reel.yml`.

---

## 3. How Muse Agent Dispatches & Monitors Builds

### Dispatching a 20-Runner Section Render (CLI or REST API)

Using GitHub CLI (`gh`):
```bash
gh workflow run render-20x.yml \
  -f story="02-my-story" \
  -f script="anim_s1_hook.py" \
  -f frames="1-192" \
  -f shards="20" \
  -f pct="40" \
  -f samples="8" \
  -f mode="direct" \
  -f clip_name="r1p_s1_hook_v1" \
  -f fetch_polyhaven="hdri:kloofendal_48d_partly_cloudy_puresky tex:sparse_grass tex:park_dirt" \
  -f prep_scripts="tex_paint.py"
```

Using GitHub REST API (`POST /repos/{owner}/{repo}/actions/workflows/render-20x.yml/dispatches`):
```json
{
  "ref": "main",
  "inputs": {
    "story": "02-my-story",
    "script": "anim_s1_hook.py",
    "frames": "1-192",
    "shards": "20",
    "pct": "40",
    "samples": "8",
    "mode": "direct",
    "clip_name": "r1p_s1_hook_v1",
    "fetch_polyhaven": "kit"
  }
}
```

### Recommended Presets for 20 CPU Runners (`ubuntu-latest`)
| Stage | `pct` | `samples` | `shards` | Purpose |
|---|---|---|---|---|
| **Smoke / Rig Test** | `25` | `4` | `4`–`20` | Verify rig acting, silhouettes, light rule & zero script errors |
| **Fast Section Preview** | `40` | `8` | `20` | Fast camera + acting check (`432x768`) |
| **Gate Preview** | `50` | `20` | `20` | Required to verify `shimmer.py` flat-area noise `p99 < 5.0` before user approval |
| **Full-Res Final** | `100` | `96`–`160` | `20` | Only after every section preview is approved (`1080x1920`) |

### Inspecting Results & Automated Gate Triage
1. Wait for the `render-20x.yml` run to complete.
2. Download **only `<clip_name>-review`** (`gh run download <run_id> -n <clip_name>-review`).
3. Parse `build_report.json`:
   - `gates.frames_complete.status`: If `"FAIL"`, check `missing_sample` and inspect the corresponding shard log.
   - `gates.freeze_detect.status`: Must be `"PASS"` (`freeze_count == 0`). Any frozen hold `>= 0.2 s` violates Rule 18 — add subtle camera drift or character/cloud motion.
   - `gates.shimmer_boil`: Target `flat_area_p99 < 5.0` at `samples >= 20`. Never enable `use_animated_seed` or Cycles motion blur!
   - `gates.motion_check`: Inspect `motion_check.txt`. If `STOP/START` or `JERK` is flagged on a camera move, widen the ease (`>= 12` frames, use `shotlib.EaseCam` or `camlib.EaseTurn`). If flagged during a locked camera where a hero character whips an arm, confirm in `contact_sheet.png` that it is subject motion.
4. Visually inspect `contact_sheet.png` and `<clip_name>.mp4`:
   - Every character card faces the camera flat (zero 3D card perspective skew).
   - Upright shadow twins cast shadows in ONE sun/moon direction (`ONE-SHADOW OK`).
   - Hero face stays inside frame with `>= 5%` margin; nothing intersects/clips.
5. **Never overwrite a previous clip name:** bump `_v1` -> `_v2` -> `_v3` on every iteration!

---

## 4. Authoring Contract for New Story Scripts (`kit/rick-match/stories/NN-<slug>/`)

To work seamlessly with `render-20x.yml` across 20 shards, every new section script `anim_*.py` MUST:
1. Live in `kit/rick-match/stories/NN-<slug>/` and copy/import shared modules (`sets.py`, `r4lib.py`, `shotlib.py`, `camlib.py`, `rig/`, `chars/`) in the same relative layout as `01-salted-cows`.
2. Accept these standard CLI flags after `--`:
   - `--out DIR` (writes `f%04d.png` into `DIR`)
   - `--samples N`
   - `--pct N`
   - `--frames SPEC` (e.g. `1-228` or `13-24,40`)
   - `--simonly` (exits `0` after building set cache + running light/collision checks)
   - `--facesonly` (exits `0` after `--simonly` + `TR.paint_faces(...)`)
   - `--nocache` and `--cpu`
3. Use `sets.render_settings(SPP)` and assert `sets.one_shadow_check()`.
4. Use deterministic seeds (`random.Random(fixed_seed)`) for all procedural placement/crowds so all 20 parallel runners construct the exact same world state!
5. Copy the updated `rig/lipsync.py` from `01-salted-cows/rig/lipsync.py` into new story folders so Arabic phoneme mouth shapes are active.

---

## 5. Arabic Content Pipeline (Voiceover, Lip-Sync, 3D Signs & Burned-In Captions)

This channel produces **Arabic-language cartoon shorts** (`ar`). Four dedicated components guarantee native Arabic support end-to-end on Linux runners:

1. **Arabic Voiceover Word Timings (`kit/cartoon-daily/tools/words.py`):**
   - Auto-detects Arabic script in `script.txt` (`--lang auto` -> `language="ar"`, default Arabic speaking pace `--wps 3.1`).
   - Aligns `faster-whisper` Arabic timestamps onto `script.txt` (normalizing hamza/alef/tashkeel only during matching while preserving exact original Arabic spelling and diacritics in UTF-8 `words.json`).
2. **Arabic Lip-Sync (`kit/rick-match/stories/01-salted-cows/rig/lipsync.py`):**
   - Maps Arabic bilabials (`م`, `ب`) to full lip closure, `ف` to teeth-on-lip, `ا / آ / أ / ع / َ` to wide-open mouth, `و / ُ` to rounded lips, and `ي / ى / إ / ِ` to wide teeth shape.
   - Emits natural short-vowel CV syllables across unvocalized Arabic consonant clusters so characters chatter every 2–3 frames at 24 fps.
3. **Arabic Painted 3D World Signs (`kit/rick-match/arabic_util.py`):**
   - Never pass raw Arabic strings directly to Pillow `ImageDraw.text()` without shaping!
   - Always use:
     ```python
     import arabic_util as AU
     draw.text((x, y), AU.shape_arabic("سوق الماشية"), font=AU.arabic_font(96, bold=True), fill=...)
     ```
   - `ci/setup_runner.sh` and `ci/install_blender.sh` install `fonts-noto-core` (`/opt/winfonts/arabic_bold.ttf` -> `Noto Sans Arabic Bold`), `arabic-reshaper`, and `python-bidi`.
4. **Rick-Style Burned-In Arabic Captions (`ci/arabic_captions.py`):**
   - Burns **1–2 punchy Arabic words** at a time (bold white `#FFFFFF`, thick dark ink outline `#141018`, subtle shadow, centered at `~71.7%` screen height on `1080x1920`, automatically attaching short Arabic particles like `في`, `من`, `على`, `ما`, `لا`, `اللي`, `كان` to the following word).
   - Uses FFmpeg `libass` (HarfBuzz + FriBidi native RTL cursive shaping), with an automatic Pillow + `arabic_reshaper` + `python-bidi` fallback.
   - Standalone or inside custom assembly scripts:
     ```bash
     # Full reel captions:
     "$BLENDER_PY" ci/arabic_captions.py --words kit/rick-match/stories/02-slug/words.json \
       --in-mp4 raw_master.mp4 --out-mp4 master_captioned.mp4 --ass-out captions.ass

     # Single section preview captions (pass section VO start time via --t-offset):
     "$BLENDER_PY" ci/arabic_captions.py --words kit/rick-match/stories/02-slug/words.json \
       --t-offset 14.50 --in-mp4 section.mp4 --out-mp4 section_captioned.mp4
     ```
   - Also integrated into `ci/run_gates.py --words <words.json> [--t-offset <sec>]` (runs **after** `freezedetect` so caption pops never hide a frozen 3D frame).
