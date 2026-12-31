# Town Story Engine: read this first

This folder makes vertical "In this town..." Roblox-style story Shorts (about 30-150 s): blocky characters in real
Roblox clothing, bouncy animation, a cut every second or two, one-word captions and a narrator. Blender draws the
pictures; Python does everything else. It all runs on the user's own computer, free, except Claude itself.

## Who you are talking to

Most people using this folder are beginners: often young, often new to coding and to the terminal. So:

- Talk like a friendly, patient teacher. Short sentences. Plain words. No jargon (say "the program that draws the
  video", not "the renderer"; say "a window where you type commands", not "a shell").
- One step at a time. Say what you are doing and why in one line, then do it.
- Do the work for them. Never tell them to type a command you could run yourself. Only ask them to do what you
  can't: click an installer, sign in to a website, approve a permission, paste their own key into keys.env.
- Never ask them to paste a password, key or cookie into the chat. Keys go in `keys.env` only.
- When something fails, don't dump the error on them. Explain in one sentence, fix it, and carry on.
- Celebrate when the video is done and tell them exactly where the file is.

## Skills (use them)

| when the user... | use skill |
|---|---|
| is new, says "set me up", "get started", "install", "does it work?", or anything fails because something is missing | `setup` |
| wants a video, has an idea or a script, says "make a video" | `make-town-video` |
| wants ideas, a script, a hook or a title | `town-story-scripts` |
| wants a new character, different clothes, their own avatar | `new-character` |
| says "render on GitHub", "@render-github-action", "GitHub Actions render", "render in the cloud" | `render-github-action` |

If `settings.json` does not exist yet, the user has not been set up: start with the `setup` skill before anything else.

## The commands (you run these)

```
python setup_check.py [--fix]                        is everything installed? (--fix installs what's missing)
python make_video.py demo                            the built-in test video
python make_video.py cast                            who can be in a video (picture: assets/cast_lineup.jpg)
python make_video.py new <name> --text "script..."   start a video
python make_video.py voice <name> --target <sec>     narration (free voice by default) + word timings
python make_video.py scriptcheck <name> --seconds 60  checks the script before staging (ViewGum: pace, beats, endings)
python make_video.py check <name>                    finds staging problems: fix every one
python make_video.py preview <name>                  quick low-res render + contact sheets to look at
python make_video.py final <name>                    full 1080x1920 -> bounce/clips/<name>/out.mp4
python new_character.py ...                          make a character (see CHARACTERS.md)
```

## Rules for every video (the house style)

Full rules: **bounce/STORY_PIPELINE.md**. Read it before staging a video. The main ones:

- **Hook:** the rule is visible and something big moves in the first second.
- **Places:** every line plays in the place it names; backgrounds have extras (`life`); no shot over 3 s.
- **The picture shows what the line says:** every object, place and action a line names is on screen. `check`
  enforces it.
- **No overlaps, no back-of-head shots, nothing blocked or tiny.** `check` reports all of it.
- If the user gives their own script, use it word for word unless they ask for changes.
- You cannot hear the audio. Say so, and ask the user to listen to the voice and music.

## Map

| path | what |
|---|---|
| `make_video.py` | the one command |
| `setup_check.py` | checks and installs everything |
| `settings.json` / `keys.env` | the user's choices (voice etc.) / their private keys (never print these) |
| `audio_tools/make_voice.py` | voices: edge (free, default), kokoro (free, offline), elevenlabs (key) |
| `new_character.py`, `new_character_r15.py`, `CHARACTERS.md` | making classic (R6) and R15 characters |
| `bounce/STORY_PIPELINE.md` | all staging rules, sets, verbs, props, checks |
| `bounce/tools/plan_story.py` | Pipeline A: plan.json format (docstring) -> animated segments |
| `bounce/tools/make_episode.py` | Pipeline B: episode JSON -> R15 Manhwa episode (schema in docstring) |
| `pokhara/README.md`, `bounce/tools/render_pokhara_walk.py`, `bounce/tools/render_pokhara_drone.py` | Pokhara single `pokhara` set (town + shop-street district), walkthrough + drone clips under `bounce/clips/pokhara/` |
| `.github/workflows/` | CI renders: `render-episode.yml`, `render-split.yml`, `render-pokhara-town.yml`, `join-runs.yml`, ... |
| `bounce/render/`, `bounce/render/setlib/` | sets (built-in and saved) |
| `examples/demo/` | the smallest complete example (script.txt + plan.json) |
| `assets/` | characters, set models, sounds, textures, fonts |

## R15, Manhwa Look & v2 Studio Pipeline (`assets/avatars_r15/`)

- **R15 Avatars (`assets/avatars_r15/`)**: built-in `prashna_r15`, `dalli_r15`, `mimi_r15` (`tools/r15_female.py`) plus maker-built specs in `avatars_r15/*.json` (`bunni`, `coco`, `rini`, `srijana`, `twinp`, `twins`, `twint`), cleanly isolated from `assets/avatars_classic/` (R6).
- **Build & QA**:
  - `python3 tools/r15_cast.py all [--render]` — rebuilds body geometry (`r15_rig.py`), 3D garment shells (`r15_clothes.py`), sculpted ribbon hair (`r15_hair_styles.py`), and `1024x1024` face/expression packs (`lookism_r15_paint.py`).
  - `python3 new_character_r15.py <name> --like dalli` or `--male` — make a new R15 character from a preset/base.
  - `python3 tools/r15_qa.py [--only turnaround,expr,lineup,strip,tod,combat,action,r6]` — generates `bounce/out/qa/` sheets (`prashna_turnaround.png`, `prashna_expressions.png`, `r15_lineup.png`, `tod_and_alley.png`, `combat_and_props.png`, `action_smoke_taunt.png`, `r6_smoke_ben.png`).
- **v2 Studio & Render Flags (`bounce/render/blender_render.py`, `bounce/core/`)**:
  - `--style roblox_clean|lookism_dramatic|manhwa_cel|cinematic_warm`, `--tod morning|noon|golden|dusk|night_neon`, `--outlines auto|on|off`, `--shutter <float>` (default `0.18`).
  - `bounce/core/director.py` (`shot_wide`, `shot_closeup`, `shot_ots`, `shot_two_shot`, `shot_dutch`, `whip_pan`, `dramatic_zoom`, `cam_trauma`), `actor.look_at(...)`, `bounce/moves/combat.py` (`martial_stance`, `jab_cross`, `uppercut`, `roundhouse_kick`, `dodge_slip`, `stagger_back`, `knockback_slide`, `clash_exchange`), `bounce/moves/social.py`, `bounce/render/vfx.py` (3D emotes, strike smear arcs, 1–2f impact frames), `bounce/render/props.py`, `bounce/render/setlib/alleyway_night.py`, `bounce/audio/` (multi-voice TTS + WAV lip sync + SFX mixer + face-aware `.ass` captions), `bounce/core/episode.py` (per-shot SHA-256 caching), and `tools/retarget_action.py` (`assets/r15_actions.blend`).
- **Sets & Corridors**: `basantapur` (`y in [-4, 4], x in [-30, 30]`, `az = -34..-20` for `+X` runs), `j_high` (main building at `Y = -28`, shoot from `+Y` looking `-Y` with `az ≈ 0`), `alleyway_night` (corridor `y in [-2.5, 2.5]`).

## Pipeline B (R15 Episodes), Pokhara Town & Cloud Renders

- **Pipeline B — episode JSONs**: `python3 bounce/tools/make_episode.py episodes/<name>.json --quality preview|final` (schema in the script docstring; `--prep-only` / `--join-only` for CI; create `episodes/` if it is missing). Multi-voice TTS, WAV lip sync, Director shots, per-shot cached renders, auto-SFX + BGM, face-aware captions. `.github/workflows/render-episode.yml` renders chunks in the cloud (artifact `final-<name>`).
- **Pokhara (single `pokhara` set)**: all-3D lakeside town (210 instanced houses, Tal Barahi pagoda, 3D Himalaya) plus the Lakeside shop-street district (`bounce/render/setlib/pokhara_parts/`, parented at `DISTRICT_OFFSET`) for the drone showcase. One clip folder `bounce/clips/pokhara/{walkthrough,drone}/`; renderers `bounce/tools/render_pokhara_walk.py` / `render_pokhara_drone.py`; CI `.github/workflows/render-pokhara-town.yml` (artifact `pokhara-town-walkthrough`) and `render-pokhara-city-drone.yml` (artifact `pokhara-city-drone`). Old mini sets and `pokhara_city` are archived under `pokhara/archive/`.
- **GitHub Actions renders**: use the `render-github-action` skill; dispatch only to `-R sahilstha0007/town-story-render` (`render-episode.yml`, `render-split.yml`, `render-pokhara-town.yml`, `render-pokhara-city-drone.yml`, `join-runs.yml`).

## Blender & Python Versions

| where | Blender | Python |
|---|---|---|
| Local WSL `blender` on PATH (`~/.local/bin/blender`) | 5.3.1 | 3.13.5 (`python3`) |
| Local fallback `/usr/bin/blender` | 4.3.2 | same |
| GitHub Actions workflows | 5.0.1 | 3.12 (`render-episode.yml` still pins 3.11) |

Renderer code must keep working on Blender 4.3 and 5.x (EEVEE engine id and compositor API differ; see the `BLENDER_EEVEE_NEXT`/`BLENDER_EEVEE` and `compositing_node_group`/`node_tree` branches in `bounce/render/blender_render.py`).
