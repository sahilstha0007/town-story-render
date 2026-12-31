# Characters

The easiest way: **tell Claude who you want** ("make a gym coach with a beard and a red shirt"). It runs everything
below for you. This page is for when you're curious, or want to use your own Roblox clothes.

**126 classic characters come ready to use** (plus 11 built R15 characters — see **R15 Cast** below). See them all in `assets/cast_lineup.jpg`, or list them:

```
python make_video.py cast
```

## Way 1: Mix and match (easiest, no account, works offline)

Take a character and swap their shirt, pants, hair or skin with pieces from other characters:

```
python new_character.py coach --like dad --shirt-from principal --hair-from gary --skin brown --height 1.15
```

| option | what it does |
|---|---|
| `--like ben` | start from Ben |
| `--shirt-from mia` | wear Mia's shirt |
| `--pants-from dad` | wear Dad's pants |
| `--hair-from zoe` | Zoe's hair (and hats) |
| `--bald` | no hair or hat |
| `--skin tan` | light, fair, tan, brown, dark, yellow (classic Roblox), green, blue, or a colour like `#E0AC86` |
| `--height 1.15` | 1.0 = kid, 1.1-1.2 = grown-up |
| `--role "the coach"` | a note about who they are |

Then see them: `python tools/cast_picture.py coach` (saves `cast_lineup.png`).

> Making characters needs **Roblox installed** on your computer (free from roblox.com/download), because the body
> shapes come from it. Making videos with the existing characters doesn't need it.

## Way 2: Your own clothing picture

If you have a Roblox shirt or pants template image (a .png, 585x559 pixels; you can draw your own):

```
python new_character.py sam --like ben --shirt my_shirt.png --pants my_pants.png
```

## Way 3: Use any Roblox item (needs a free Roblox API key)

Roblox only lets programs download clothing with a key. An **API key** is Roblox's official, safe way: it is NOT
your password, it can only do what you allow, and you can delete it any time.

> **Never give anyone your password or your browser "cookie" (.ROBLOSECURITY).** Anyone who asks for those, or a
> tool that needs them, can steal your account. This project never asks for them.

**Make the key (about 3 minutes):**

1. Go to **https://create.roblox.com/dashboard/credentials** and sign in to Roblox.
2. Click **Create API Key**.
3. Name it `town-story-engine`.
4. Under **Access Permissions**, open **Select API System**, pick **legacy-asset**, click **Add API System**, then
   in **Select Operations** tick **manage**.
5. Under **Security**, in **Accepted IP Addresses**, add `0.0.0.0/0` (means "from any computer"; or your own IP
   if you know it).
6. Pick an expiration date if you like, then click **Save & Generate Key**.
7. Click **Copy Key to Clipboard**. (You only see it once.)
8. Open the file **`keys.env`** in this folder (with Notepad), paste it after `ROBLOX_API_KEY=` so the line looks
   like `ROBLOX_API_KEY=abc123...`, and save. **Don't paste it into a chat.**

It must be a key on **your own** account (keys made for a group don't work for this).

**Use it:** the catalog id is the number in an item's web address: roblox.com/catalog/**6456894334**/Cool-Shirt

```
python new_character.py sam --like ben --shirt 6456894334 --pants 6460587931 --hair 119537025570923
python new_character.py sam --copy-user SomeRobloxName      # copies what that account is wearing
```

**If it says "refused the API key":** check step 4 (legacy-asset, manage) and step 5 (IP addresses), and that the
key hasn't expired. Delete the key at the same page any time to turn it off.

## Way 4: a fully custom character (the Sahil method, advanced)

For a character who should look like a specific person — own face, own outfit
details, own hair behaviour — mix-and-match (Way 1) is only the starting point.
The worked example is **Sahil** (`sahil`, made 2026-12-15; full recipe in
[SAHIL.md](SAHIL.md)). In short:

1. **Draw the face yourself** as a 256×256 transparent PNG (supersample ×8,
   then downscale) and point the spec's `"face"` at it
   (`assets/generated/faces_classic/<name>.png`). Keep features **large and
   wide-set** — the head UV compresses them. Facial hair should be drawn as
   individual strands (varied browns), not flat shapes. Personal marks
   (moles, scars) go on the same texture.
2. **Write the spec by hand** in `avatars_classic/<name>.json`: skin colours,
   height, and catalog ids for shirt/pants/hair picked from the bundled cast
   (`--shirt-from` / `--pants-from` / `--hair-from` via `new_character.py`
   gives you a starting spec to edit).
3. **Build** with `build_avatar.build(spec, out_root="assets/avatars_classic")`
   (the CLI default writes to the wrong folder). Building needs Roblox
   installed for the body meshes — on Windows that's automatic; in WSL export
   `LOCALAPPDATA=/mnt/c/Users/gauta/AppData/Local` first.
4. **Built-only edits** (a plain rebuild wipes these — always in this order:
   build → deform → widen → paint → render):
   - reshape accessory meshes in `avatar.json` (e.g. lift a fringe so the
     eyes show, stretch hair length);
   - widen leg meshes for baggy pants **without shifting them sideways** — keep leg centres and outer edges flush under the torso so head, torso and legs form one straight column like the bundled characters (shifting both legs the same way was tried and reverted: it visibly breaks the alignment);
   - fix long-hair poke-through: hair meshes often intersect the torso/clothes.
     Delete only the faces crossing the torso sides (centroid inside the torso
     box with |x|>0.82, then >0.68) and front-draped faces below the neckline
     (centroid z<−0.48, y<−0.15). Clamping verts to the torso surface or deleting
     every inside face destroys the hair shape (see PRASHNA.md §4);
   - paint outfit details into `body.png` (buttons, hems, boots) by
     rasterising the body-part meshes with correct barycentric interpolation. Shoes need toe/heel/sole/lace detail painted on the foot faces — a flat
     colour band reads as a sock or hem, not a shoe (coach's X-lace sneakers are
     the reference). Boot tops get a stitch line so they separate from pants;
5. **Expressions:** draw extra faces the same way and save them as
   `assets/generated/faces/<character>_<expression>.png` (1024², what video
   rendering loads) plus 256² copies in `faces_classic/`. Use them in a plan
   with `{"who": "<name>", "do": "face", "face": "<character>_<expression>"}`.
   Generic expression names would replace the character's own face entirely. Outfit variants are separate cast entries sharing face/hair (e.g.
   `sahil_formal`, `prashna_tee`, `mona_gown`) — rebuild each from its spec and
   reapply the hair/leg/texture edits per variant. Picture props (bag, watch,
   necklace) are per-outfit styling: e.g. Sahil's bag only with his signature
   henley outfit.

Picture-only props (a bag, a watch) can be added in Blender for a single
render via a patched `thumb_blender.py` — they are not part of the character
asset. See [SAHIL.md](SAHIL.md) §7 for that recipe and its limits.

## Where characters live

- `avatars_classic/<name>.json`: the recipe (skin colours, shirt, pants, accessories).
- `assets/avatars_classic/<name>/`: the built character the renderer uses.
- `assets/cache/`: downloaded Roblox files (everything the bundled characters need is already here).

## R15 Cast (`assets/avatars_r15/`)

R15 avatars live in `assets/avatars_r15/<name>/` (checked first by the renderer before `assets/avatars_classic/`), shaped with distinct silhouettes (`tools/r15_rig.py`), conform-wrapped 3D clothing shells & glasses (`tools/r15_clothes.py`), sculpted ribbon hairstyles (`tools/r15_hair_styles.py`), and `1024x1024` expression sheets (`tools/lookism_r15_paint.py`).

Built-in cast (`tools/r15_female.py` `FEMALE_CAST`; `tools/r15_male.py` ships presets only):

| ID | Build / Preset | Hair Style (`r15_hair_styles.py`) | 3D Outfit / Signature Details (`r15_clothes.py` + `paint`) |
|---|---|---|---|
| `prashna_r15` | female `slim` (`1.00`, tallest girl) | `lily_ugc_espresso` (espresso) | Black polka-dot dress (painted bodice + 3D dotted long skirt), 3D shoes |
| `dalli_r15` | female `mature` (`0.97`) | `dalli_wolf_ugc` (cream wolf cut) | Blue-eye glam face, goth corset/peplum outfit, plush boots, gothic bow |
| `mimi_r15` | female `petite` (`0.91`) | `mimi_long_pink` (pink hime cut + side ponytail) | Kawaii galaxy face, pink rose-lace dress, choker |

Maker characters have their own specs in `avatars_r15/<name>.json` (e.g. `bunni`, `coco`, `rini`, `srijana`, `twinp`, `twins`, `twint`); see `new_character_r15.py --help`.

Matina (Newari girl) is kept as the full-detail hero master, not a playable `avatars_r15` asset: `characters/matina/real_matina_r15_master.blend`, `matina_cookbook.md`, cookbook renders and the build code + `avatar_master.json`/textures under `characters/matina/scratch/` (~102.5k tris; decimate/LOD before promoting to `assets/avatars_r15/`).

Pokhara locals (`python3 tools/pokhara_locals.py [name] [--render]`; code in `tools/locals_<name>.py`, specs in `avatars_r15/<name>.json`):

| ID | Role / Look | Hair | Outfit / Signature Details |
|---|---|---|---|
| `ghat_priest_r15` | Tal Barahi pandit, lean older male (`model_athletic`) | `slick_back` salt-and-pepper | Woven cream kurta, saffron angavastram sash, rudraksha mala, pleated dhoti, leather sandals; tripundra tilak + stubble, `pretty_faces` pack |
| `boatman_r15` | Phewa Tal boatman, weathered male (`model_athletic`) | `swept_blonde` dark | Teal linen short-sleeve shirt (placket, flap pockets, boat patch), navy track pants with white stripes, strap sandals; bold black moustache, `pretty_faces` pack |
| `didi_r15` | Lakeside shopkeeper, warm middle-aged woman (`mature`) | `mature_bob` auburn | Crimson cholo with gold trim + necklace, maroon khasto with woven border, black haku patasi 3D skirt with red woven hem border, gold bangles, mojari flats; red tika + nose stud, glam face |
| `guide_r15` | Mountain guide, athletic young male (`model_athletic`) | `two_block` dark brown | Orange-red ripstop windbreaker (reflective bands, zip, logo patch), charcoal cargo trousers with belt, brown hiking boots; `pretty_faces` pack |

Face plates are cached under `assets/generated/faces_r15/` (filled in parallel on first build of a new face style).

- **Rebuild / tune**: `python3 tools/r15_cast.py all --render` or `python3 tools/r15_cast.py build <name> --height ... --render`.
- **New character**: `python3 new_character_r15.py <name> --like dalli` or `--male --preset model_athletic ...`.
- **Manhwa Cel & Ink Outlines (`bounce/render/manhwa_look.py`)**: `--style manhwa_cel` / `--style lookism_dramatic` + `--outlines auto|on|off` (3-band `ShaderToRGB` Webtoon shading, hair gloss sheen, thin inverted-hull Solidify outlines skipped on fingers/feet/glasses/crowds).
- **Visual QA**: `python3 tools/r15_qa.py --only turnaround,expr,lineup,strip,tod,combat,action,r6`.
- **Pokhara set**: `pokhara` (all-3D lakeside town + 3D Himalaya + Lakeside shop-street district) — see [pokhara/README.md](pokhara/README.md).
