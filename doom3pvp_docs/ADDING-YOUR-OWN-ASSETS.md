# Adding your own weapon models

This walks through replacing the generated sword with a model you found (or made).
The same steps work for any held weapon: a new sword, an axe, a hammer, a staff.

## 0. Before you download anything: the license

We want to sell this on Steam one day, so every asset must allow **commercial use**.

| License | OK to use? | What we owe |
|---|---|---|
| **CC0** / public domain | Yes, best | Nothing (a credit is still nice) |
| **CC-BY** | Yes | Credit the author by name in our credits |
| CC-BY-SA | Avoid | Our changes would have to be shared under the same license |
| CC-BY-NC ("non-commercial") | **No** | Can't sell |
| "Free for personal use" | **No** | Can't sell |
| Asset store purchase (Unity/Unreal/Fab) | Read the license | Many forbid use outside their engine |

Good places to look: Quaternius, Kenney, Poly Pizza (all CC0), OpenGameArt (check each item),
Sketchfab (filter by "Downloadable" and check the license on each model).

Every time you add an asset, add a line to `doom3pvp_docs/ASSET-LICENSES.md`:
name, author, link, license, where it lives in our files.

## 1. Tools

- **Blender** (free, https://www.blender.org). Not installed on this PC yet.
- An image editor if you want to tweak textures (GIMP or Krita are free).

## 2. Prepare the model in Blender

1. `File > Import` the model (most downloads are .fbx, .glb/.gltf or .obj).
2. **Size.** One Doom unit is about one inch. Our sword is about 40 units long overall.
   Check with the N panel's Dimensions; scale until it's right, then `Ctrl+A > All Transforms`.
3. **Position.** Put the middle of the grip (where the hand holds it) at the origin (0, 0, 0),
   with the blade or head pointing **up (+Z)**. For a blade, the sharp edges should face +Y/-Y.
   Then `Ctrl+A > All Transforms` again.
4. **One material per texture set.** Rename each material to the name the game will use, e.g.
   `models/doom3pvp/longsword/blade`. Our OBJ loader uses the material name directly.
5. **Triangulate** is done by the exporter (next step), so you don't have to.

## 3. Export as OBJ

`File > Export > Wavefront (.obj)` with:

- Forward axis **Y**, Up axis **Z** (Blender's own axes, so nothing gets rotated)
- **Selection only** ticked, if the file has other junk in it
- Geometry: **UV Coordinates**, **Normals** and **Triangulated Mesh** all ticked
- Materials: export is fine (the game ignores the .mtl file)

Save it as `base/models/doom3pvp/<weapon name>/<weapon name>.obj`.

Our OBJ loader is strict: faces must be triangles with UVs and normals (`f 1/1/1 2/2/2 3/3/3`).
If the game stops with an OBJ error, re-export with those three boxes ticked.

## 4. Textures

Put the textures next to the model: `base/models/doom3pvp/<weapon name>/`.

- Colour (albedo / base colour / diffuse): `.tga` or `.png`
- Normal map: `.tga` or `.png` (OpenGL style, which is what Blender and most free packs use)
- PBR packs: RBDOOM can use a combined **roughness/metal/AO** map. Name it `<name>_rmao.png`
  and point `specularmap` at `<name>_s` (the engine swaps `_s` for `_rmao.png` on its own).
  Pack it as R = roughness, G = metalness, B = ambient occlusion.

## 5. Material

Add a block to `base/materials/doom3pvp_melee.mtr` (or a new `.mtr` file in that folder):

```
models/doom3pvp/longsword/blade
{
	twoSided
	diffusemap		models/doom3pvp/longsword/blade_d.tga
	bumpmap			models/doom3pvp/longsword/blade_n.tga
	specularmap		models/doom3pvp/longsword/blade_s.tga
}
```

The name in the first line must match the material name you gave it in Blender.

## 6. The weapon definition

Open `base/def/doom3pvp_melee.def`. To replace the sword's look, change two lines in `weapon_sword`:

```
	"model_view_attach"			"models/doom3pvp/longsword/longsword.obj"	// what you see in your hand
	"model_world"				"models/doom3pvp/longsword/longsword.obj"	// what others see
```

To add a **new** weapon instead, copy the whole `entityDef weapon_mace { ... }` block (it inherits
from the sword), rename it, and give it a free weapon slot in `base/def/mp.def` (see how
`def_weapon4` / `def_weapon11` are done for the sword and mace).

## 7. Make it sit right in the hand

These keys in the weapon def control the look. Change one, then in the game console run
`reloadDecls` and switch weapons to see the result (restart the map if it doesn't update).

| Key | What it does |
|---|---|
| `view_attach_scale` | Size in your view (0.55 = sword) |
| `view_attach_offset` | Move it: forward, left, up (in units) |
| `view_attach_angles` | Tilt it while attacking: pitch, yaw, roll (degrees) |
| `view_rest_angles` / `view_rest_offset` | The relaxed pose between attacks |
| `swing_style` | `stab` (lunge forward) or `chop` (overhead) |
| `swing_time`, `melee_delay` | Seconds per swing, and when in the swing the hit lands |
| `melee_distance`, `damage_*` | Reach, and damage / knockback (in the `damage_sword` block) |

## 8. Ship it

Commit, then publish as usual:

```powershell
D:\Doom3\pack\make-package.ps1 -Publish -Notes "New longsword model"
```

Your mates get it the next time they open the launcher.

## When we want real animated arms

Static models moved by code (what we have now) only go so far. The proper route is hand and
weapon animations keyframed in Blender. See `sword-animation-research.md` in this folder for
how, and which free arm rigs allow commercial use.
