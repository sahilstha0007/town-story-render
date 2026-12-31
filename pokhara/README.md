# Pokhara program — WSL work directory

Everything for the Pokhara Blender town and viewer lives here from 2026-12-29 (moved out of Windows le `.opencode\plan` and Windows temp). The whole town program is **all-3D**: no photo backdrops, sky cards, peak plates or moon cards anywhere. The old 2.5D plans and scene are archived under `plan/archive/2.5d_deprecated/` and `archive_2.5d/`.

```
~/town-story-engine/pokhara/
  plan/     v3/README.md (only active plan, 2026-12-30); archive/v2-master-2026-12-30/ = frozen old master plan; old 2.5D / S00-S16 plans archived
  notes/    mirror of the OneDrive notes folder .../pokhara-25d (MEASURE, FLOW_QUEUE, refs, blend, proofs mirror)
  tools/    reusable scripts (audit / render probe / swatch / proofs / commit gate)
  proofs/   mirror of ~/town-story-engine/proofs/realism (s00, s01, ...)
  tmp/      scratch, never a deliverable: renders/ logs/ audit/ old-scripts/ archive_pokhara/
```

Code stays in `~/town-story-engine` (git, one section = one commit). Proofs live in the repo at
`~/town-story-engine/proofs/realism/<section>/` and are mirrored to `~/town-story-engine/pokhara/proofs/`.

## Single Pokhara set (`pokhara`) — walkthrough + drone

One all-3D set for all of Pokhara: `bounce/render/setlib/pokhara.py` (+ `pokhara.json`; look `dusk`, walkthrough
overrides `--look dusk_real`). It holds the lakeside town (huge Phewa Tal, 210 instanced houses, 220 hill houses,
ghat, jetty, Tal Barahi pagoda, bazaar, hill footpath, 3D Machhapuchhre/Himalaya massif) and the 15-section
Lakeside shop street (`bounce/render/setlib/pokhara_parts/`), built as a parented district at
`DISTRICT_OFFSET = (270, 48)` at the end of the town build so the town sky, lake and Himalaya serve both.

The 86 s single-camera walkthrough uses a telephoto lens (30-54 deg vertical FOV). There is exactly **one**
Harley-Davidson in all of Pokhara, parked at the lakeside pullout bay (`x=-72, y=4.7, heading -88 deg`) with
Sahil's R6 avatar seated on it.

Clips live in one folder, `bounce/clips/pokhara/`:

- `walkthrough/` — 86 s town walkthrough: `story.py`, `make.py`, `finish.py`, `make_audio.py`, `pokhara.blend`,
  output `out/final/walkthrough_1080p.mp4` (cloud: `out/walkthrough_1080p.mp4`).
- `drone/` — 30 s drone showcase over the shop street: `story.py` (local coords; the renderer adds
  `DISTRICT_OFFSET`), `make.py`, `finish.py`, `make_audio.py`, output `out/pokhara_drone_1080p.mp4`.

Archived (nothing deleted): the old mini sets (`pokhara_ambience`, `pokhara_bench`, `pokhara_lakeside`,
`pokhara_maidan`, `pokhara_pagoda`, `pokhara_rooftop`, `pokhara_sarangkot`, `pokhara_seti`, `pokhara_stall`,
`pokhara_village`) and the old standalone `pokhara_city` live in `pokhara/archive/old_sets/setlib/`; their version
snapshots are in `pokhara/archive/versions/`; the old `pokhara_ambience` clip is in
`pokhara/archive/clips/pokhara_ambience/`. Old clips that name those sets (e.g. `bench_wait_ep1` → `pokhara_bench`)
need the archived setlib files copied back into `bounce/render/setlib/` to rerender.

- Layout code: `bounce/render/townplan.py` · instancing helper: `bounce/render/townkit.py`
- Set: `bounce/render/setlib/pokhara.py` (+ `.json`) · temple: `bounce/render/setlib/tal_barahi.py`
- Shop-street district: `bounce/render/setlib/pokhara_parts/` · shared props: `bounce/render/setlib/pokhara_props.py`
- 3D Himalaya: `bounce/render/setlib/himalaya.py` + `himalaya_hills.py` (real CMPLab SECAD Machhapuchhre DEM graft, CC-BY 4.0; procedural fallback)
- Walkthrough story/lens: `bounce/clips/pokhara/walkthrough/story.py` · renderer: `bounce/tools/render_pokhara_walk.py`
- Drone story: `bounce/clips/pokhara/drone/story.py` · renderer: `bounce/tools/render_pokhara_drone.py`
- Version snapshots: `bounce/tools/pokhara_version.py` → `pokhara/versions/pokhara/v*.json`
- Saved scene: `bounce/clips/pokhara/walkthrough/pokhara.blend`
- Notes, numbers and limits: `notes/POKHARA_TOWN_LOG.md`, `notes/POKHARA_CITY_SCORECARD.md`, `notes/POKHARA_CITY_DRONE_PLAN.md`

Build the `.blend` and one 1080×1920 still with the walkthrough lens (from the repo root):

```
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/save_town_blend.py \
  -- --out bounce/clips/pokhara/walkthrough/pokhara.blend \
     --still bounce/clips/pokhara/walkthrough/out/storyboard/task3_check.png --view hero --look dusk_real
```

`--view` picks the camera: `hero`, `pan` or `jetty` (add `--pitch <deg>` to tilt up/down). `--look` picks `dusk_real|morning_real|day_real|night_real`.

Render walkthrough frames/stills and make the draft/final video:

```
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/render_pokhara_walk.py -- \
  --out bounce/clips/pokhara/walkthrough/out/frames --times 2,29,45,70,84
python3 bounce/clips/pokhara/walkthrough/make.py stills
python3 bounce/clips/pokhara/walkthrough/make.py draft [--workers 2]
python3 bounce/clips/pokhara/walkthrough/make.py final
```

Render drone stills / frames / final video:

```
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/render_pokhara_drone.py -- \
  --out bounce/clips/pokhara/drone/out/frames --times 0.5,8,21
python3 bounce/clips/pokhara/drone/make.py stills
python3 bounce/clips/pokhara/drone/make.py final
```

Run the layout, camera, set and Himalaya checks:

```
python3 -m unittest tests.test_townplan tests.test_pokhara_cam
blender -b --factory-startup --python-exit-code 1 --python tests/test_pokhara.py
blender -b --factory-startup --python-exit-code 1 --python tests/test_himalaya.py
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/pokhara_version.py -- check --set pokhara
```

Look at the QA stills in `bounce/clips/pokhara/walkthrough/out/storyboard/` or a fresh storyboard.

To walk around: open `pokhara.blend` in the Blender GUI (needs a screen / WSLg), press `Shift + backtick` (key above Tab) for walk navigation, move with `WASD` + mouse.

**Cloud render:** `.github/workflows/render-pokhara-town.yml` renders the walkthrough (always 3D Himalaya, fetches the DEM asset release `pokhara-assets-v1` or `vars.POKHARA_ASSETS_URL`, artifact `pokhara-town-walkthrough`); `.github/workflows/render-pokhara-city-drone.yml` renders the 30 s drone showcase (artifact `pokhara-city-drone`). Pushes and workflow dispatches require the user's explicit go-ahead; dispatch only to `sahilstha0007/town-story-render`. See `notes/POKHARA_TOWN_LOG.md` for status and results.

## Tool index (`tools/`)

| script | what it does |
|---|---|
| `s_audit.py` (= `notes/measure_sets.py`) | build every set headlessly in Blender, measure objs/tris/area/texture share/planes → JSON |
| `s_audit_report.py` | audit JSON → `notes/MEASURE_2026-12-29.md` |
| `s01.sh`, `s00.sh` | solo render probe: 4 ambience shots (f12/f20/f48/f24), vivid grade → `tmp/renders/<tag>_g` |
| `s01_grade.sh` | grade a folder with `vivid` (pattern for any new still) |
| `s01_swatch.py` | Blender swatch wall of every material family (standalone) |
| `s01_compose.py`, `s01_ab.py`, `s00_proof.py` | build proof JPEG sheets from graded renders |
| `s01_fallback.sh` | missing-family fallback check (renames a texture, renders, restores) |
| `s01_download.py`, `s01_recomp.py`, `s01_lic.py`, `s01_meta.py` | CC0 texture download / recompress / licenses / manifest |
| `s00_commit.sh` | explicit-file commit guard (refuses if unrelated dirty files are staged) |
| `s2_diff.py`, `s2_sheet.py`, `s2_side.sh`, `run_*.sh`, `make_s1_proofs.py` | S1/S2 history scripts, kept for reference |

Typical solo render probe:

```
SEG=0 python3 bounce/run.py pokhara/archive/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 \
  --frames 12-12 --quality preview --sheet-only --out ~/town-story-engine/pokhara/tmp/renders/<tag> --look dusk_real --style cinematic_real
python3 bounce/tools/grade.py ~/town-story-engine/pokhara/tmp/renders/<tag>/frames ~/town-story-engine/pokhara/tmp/renders/<tag>_g --preset vivid
```

(always one render at a time; never run two Blender jobs in parallel.)

## Section workflow (repeated per section)

1. Read `plan/v3/README.md` (active plan; old master plan frozen under `plan/archive/v2-master-2026-12-30/`); code in `~/town-story-engine/bounce/render/...` (opt-in only).
2. `blender -b --python tools/s_audit.py -- ~/town-story-engine/pokhara/tmp/audit/pokhara_audit.json` → `tools/s_audit_report.py` → `notes/MEASURE_...`.
3. Solo render proofs into `~/town-story-engine/pokhara/tmp/renders/<section>_*` → grade → compose small JPEG sheet in `~/town-story-engine/proofs/realism/<section>/` + `REPORT.md`.
4. Commit only that section's files (`s00_commit.sh` pattern), mirror `proofs/` → `~/town-story-engine/pokhara/proofs/` and notes → `~/town-story-engine/pokhara/notes/` + the Windows notes mirror.
5. Update status in `notes/TRUTH_2026-12-30.md` and the active `plan/v3/` docs (never edit the archived v2 plan).

## Blender installs (WSL)

| binary | version | note |
|---|---|---|
| `blender` (`~/.local/bin/blender`) | **5.3.1** | latest, installed 2026-12-29 at `~/blender-5.3.1/` |
| `/usr/bin/blender` | 4.3.2 | apt package, used for the S00/S01 baseline probes |

Old standalone 5.0.1 (`~/blender`) deleted 2026-12-29.

`blender` on PATH now resolves to 5.3.1 (tested headless EEVEE render OK; software GL, first frame slow). If a probe needs the old 4.3.2, call `/usr/bin/blender` explicitly.

## Conventions

- Plans: only `plan/`. Temp/renders: only `tmp/`. No loose files in `~`.
- Old loose experiment files from earlier sessions are in `~/archive/loose-2026-12-29/`; backups in `~/backups/pokhara-s2-2026-12-29/`.
- The Windows workspace `Documents\Default Project\videos\projects\best-place-in-town\pokhara-25d` is a readable mirror only; canonical plans are here.
