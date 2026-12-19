# First-person sword/mace animation: research and plan

Date: 2026-12-20. Scope: RBDOOM-3-BFG PvP game. The current setup uses static .obj blades on the fists view model's `Rfings1` joint, with procedural stab and chop motions and one trace for each hit.

Honesty note: I found no primary sources (GDC talks, dev blogs) giving exact numbers for Mordhau, Chivalry, Dying Light, Skyrim, Doom Eternal or Elden Ring. Anything below that I could not source is marked "unsourced" or left out.

---

## 1. What makes first-person melee feel good

**Phases.** Every attack goes through the same phases: ready, anticipation (wind-up), active swing (hitbox on), follow-through, recovery. Weapon trails should start with the swing, not the wind-up, and stop when the blade slows down ([MoCap Online sword guide](https://mocaponline.com/blogs/mocap-news/sword-melee-animation-guide)).

**Anticipation vs responsiveness.** Too little wind-up and an attack has no weight. Too much and the controls feel slow. Bigger attacks earn a longer wind-up (risk vs reward). Follow-through sells weight, but control should come back before the animation ends. Pick a "cancel frame" and let the tail play only if the player gives no new input ([Jonathan Cooper, *Game Anim*, via Game Developer](https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games)). In PvP the opponent's wind-up is also a telegraph, so readability matters.

**Arcs, not straight lines.** Peak blade speed should land about 60-70% of the way through the swing, not at the end. Horizontal swings should carry 30-60 degrees past center before slowing. Downward strikes should continue "into the ground" before the weapon comes back up ([MoCap Online](https://mocaponline.com/blogs/mocap-news/sword-melee-animation-guide)). The current stab is a straight 14-unit lunge, which is why it reads as a poke.

**Timings (third-person reference, 30 fps).** Light swing phase is 6-12 frames (0.2-0.4 s). Heavy swing is 12-24 frames. Light anticipation is 0.1-0.2 s. The combo input window opens at about 70% of recovery (same source). Our 0.3 s sword and 0.45 s mace are in a sensible range.

**Hit-stop (hitlag).** A short freeze on contact. MoCap Online suggests a 1-4 frame freeze, slowing the attack for 2-4 frames at contact. Vlambeer's "Art of Screenshake" talk used a "sleep" on hit, reported at about 10-20 ms ([infovore summary](https://infovore.org/?p=5275)). Fighting games go much longer: Melee caps hitlag at 20 frames, about 333 ms ([SmashWiki](https://ssbwiki.com/Hitlag)). Kotaku's review of Vermintide 2 credits its melee feel partly to the weapon visibly "sticking" at the impact point, plus enemy flinch and ragdoll that match the hit direction ([Kotaku](https://kotaku.com/warhammer-vermintide-ii-has-great-first-person-melee-c-1823704058)).

**Feedback is a stack of effects, not one.** Fatshark's lead designer credits Vermintide's punch to the combination of effects, sound and enemy stagger animations ([PC Gamer](https://www.pcgamer.com/au/with-new-enemies-new-loot-and-mod-support-warhammer-vermintide-2-is-your-next-big-co-op-game)). Players also report that Vermintide moves the camera during heavy wind-ups ([Steam thread](https://steamcommunity.com/app/552500/discussions/0/1696049513779100152)).

**Dark Messiah (Arkane GDC talk).** Raphael Colantonio described the following ([Game Developer](https://www.gamedeveloper.com/pc/gdc-arkane-s-colantonio-takes-on-first-person-melee)):
- They exaggerated first-person animations so they read on screen.
- They made the kick land in the center of view.
- They widened the FOV.
- They gave enemies generous hit zones, so near-misses counted as hits.
- They split the body into separately controlled parts that adjust with camera pitch.

**Chivalry/Mordhau (player-documented).** Camera turning during the release phase drags the weapon, and the turn rate is capped per weapon. Players call this the "turn cap" ([Steam thread](https://steamcommunity.com/app/219640/discussions/0/619574421363750094), [HyperX guide](https://blog.hyperx.com/article/2464/how-to-feint-and-drag-in-chivalry-medieval-warfare)). Mordhau uses several traces on the weapon ([UE forum](https://forums.unrealengine.com/t/mordhau/50400)). This means the blade sweeps through the world over time, so the visual arc and the hit arc are the same thing.

**Smears.** These are one or two stretched or blurred frames at the fastest point of the swing. Use them only on the fastest moments ([Wikipedia](https://en.wikipedia.org/wiki/Smear_frame), [cg-wire](https://blog.cg-wire.com/smear-frames/)). In 3D a swoosh or trail mesh does the same job.

**Combos with alternating directions** are standard practice: right-to-left, then left-to-right, then overhead. I found no primary source with numbers for this.

---

## 2. Procedural improvements we can do now (no artist)

Everything below goes in `idWeapon::UpdateViewAttachment` and `MeleeRestBlend` (or new helpers next to them).

**a) Curved swing paths.** Replace the straight lunge and the single-axis pitch with a quadratic or cubic Bezier for the blade *position*, in view space (forward/right/up). Use a slerp between three or four keyframe quaternions for *orientation*.
- Example right-to-left slash, in view units (forward, right, up):
  - P0 = wind-up (8, +14, +6)
  - P1 = control (22, +4, 0)
  - P2 = control (22, -6, -2)
  - P3 = end (10, -16, -8)
- Rotate the blade so its edge leads along the path tangent. Add 20-35 degrees of roll across the swing so it doesn't look like a turntable.
- Mirror the right component for the return swing. Swap up and right for an overhead swing.

**b) Easing curves.** Formulas from [easings.net source](https://github.com/ai/easings.net/blob/master/src/easings/easingsFunctions.ts), with c1 = 1.70158 and c3 = c1 + 1:

| Phase | Share of swing time | Easing | Formula |
|---|---|---|---|
| Wind-up | 25-30% | easeOutCubic (fast start, settle into the coil) | `1-(1-x)^3` |
| Strike | 15-25% | easeInCubic (accelerating) | `x^3` |
| Follow-through | 20% | easeOutBack (overshoots about 10% past the end, then settles) | `1 + c3(x-1)^3 + c1(x-1)^2` |
| Recover | rest | smoothstep (keep what we have now) | |

The strike phase is the short, fast part, which puts peak speed about 60-70% of the way through, matching the guidance in section 1. Use a slower strike and a bigger overshoot for the mace.

**c) Alternating directions.** Keep a `swingIndex` that cycles through right-to-left, left-to-right and overhead. Reset it after about 0.6 s idle. Mirror the Bezier per direction. Play the matching fists anim (`punch_right1` for right-to-left, `punch_left1` for left-to-right) so the hand at least moves the same way as the blade. The other fists anims can stay as they are.

**d) Hit-stop.** This is a multiplayer game, so do **not** use global slow-mo (`gameLocal` slowmo). Freeze only the attacker's own swing clock.
- On a confirmed hit, pause the procedural swing time for 60 ms (sword) or 90 ms (mace) on world hits, and 40-60 ms on player hits.
- Add about 0.3 units of random jitter to the blade position during the freeze. Fighting-game hit-stop often adds shake.
- Keep it under 100 ms. Longer starts to feel like lag, especially in netplay.
- The 10-20 ms (Vlambeer) to 1-4 frames (MoCap Online) range above is the sourced baseline. 40-90 ms is my recommendation for a heavy blade, and it needs playtesting.

**e) Camera kick and roll.** The engine already has kick plumbing.
- `idPlayerView::WeaponFireFeedback` reads `recoilTime` and `recoilAngles` from the weapon def (PlayerView.cpp:349). `g_kickTime` scales it.
- Call it at strike start with a small roll and yaw *in the swing direction*: about 1-2 degrees roll and 1 degree yaw for the sword, and double that for the mace.
- On hit, call `DamageImpulse`-style kick with the opposite sign.
- Keep it small. The opponent is aiming at you, and big camera motion hurts PvP.
- The current view bob can stay. Scale it down to about 50% while a swing is active so the arc stays clean.

**f) Swoosh/trail mesh.** The renderer already has `idRenderModelTrail` and `idRenderModelBeam` (Model_local.h:410, 456). Alternatively, build a dynamic `idRenderModelStatic` each frame.
- Each frame, store the blade base and tip world positions (sample the attachment joint plus the blade length).
- Build a ribbon from the last 6-10 samples, with alpha fading toward the tail and an additive material.
- Show it only during the strike and the first half of follow-through, and only above a speed threshold (MoCap Online's rule). This also acts as the smear frame.

**g) Swept hit detection.** Replace the single `melee_delay` trace.
- During the active window, every game frame, trace from the previous blade sample to the current one.
- Do this at 2-3 points along the blade (hilt, middle, tip). Use `gameLocal.clip.TraceBounds` with a small box (about 2-3 units) for forgiveness, as Arkane did.
- Subdivide each segment into 2-4 sub-steps when the angle change is large. Fast swings skip gaps between frames, which is the same problem UE weapon-trace plugins solve by interpolating ([UE forum](https://forums.unrealengine.com/t/support-simple-weapon-trace-system/147810)).
- Keep a hit-once list per swing. Stop on the first world (non-actor) hit and trigger hit-stop with a "clang" effect.
- This also makes the hit match the trail that players see. In MP, run it on the server from the same deterministic swing curve.

---

## 3. The proper route: keyframed hand and weapon animations

**Blender MD5 addons** (all are forks of nemyax's original `io_scene_md5`):
- [sergey-k-lapin/io_scene_md5](https://github.com/sergey-k-lapin/io_scene_md5)
  - Ported to Blender 4.0+. Last push November 2026.
  - Supports import and export of md5mesh and md5anim, plus batch export per start/end marker pair.
  - It has a single commit and no license is stated, but it's only a tool and you don't ship it.
- [KozGit / RobertBeckebans Blender-2.8-MD5-import-export-addon](https://github.com/RobertBeckebans/Blender-2.8-MD5-import-export-addon)
  - For Blender 2.8 through 3.4. It handles md5anim as Blender Actions.
  - Use Blender 3.x if the 4.x port fails.
- [nemyax original (SourceForge)](https://sourceforge.net/p/blenderbitsbobs/wiki/MD5%20exporter/): archived, for Blender 2.72 to 2.79. MD5 has no bone scaling.

**Better option in our engine: glTF.** RBDOOM-3-BFG 1.5 added glTF 2 models *and animations* ([ModDB release notes](https://www.moddb.com/mods/rbdoom-3-bfg/news/rbdoom-3-bfg-150-released)). In our source:
- `idMD5Anim::LoadAnim` accepts `.glb` and `.gltf` and compiles them to binary `.bMD5anim` (neo/d3xp/anim/Anim.cpp ~line 194).
- The animation is chosen by a name or index embedded in the file name, `file.<anim>.glb` (`gltfManager::ExtractIdentifier`, neo/idlib/gltfParser.cpp:2380).
- That means Blender's **built-in** glTF exporter works, with no third-party addon. Test this with one clip first.

**How weapon defs reference anims.** Look at `base/def/weapon_fists.def`:
- A `model viewmodel_fists { mesh ...md5mesh; anim raise .../raise.md5anim { frame 1 sound_weapon fist_raise } ... }` block defines the model.
- `entityDef weapon_fists { "model_view" "viewmodel_fists" ... }` points at it.
- The weapon script plays anims by name (raise, idle, putaway, and so on).
- Frame commands can time things to the animation. `object_call <scriptFunc>` and `sound_weapon` are parsed in Anim_Blend.cpp. Use `frame N object_call` to open and close the hit window on the exact frames.
- md5anim stores its own `frameRate` (engine default 24, Anim.cpp:61). Author at 30 or 60 fps for fast swings, because at 24 fps a 0.3 s swing is only about 7 frames.

**Rig workflow.**
1. Import `fists.md5mesh` into Blender (or use a new arms rig, see below).
2. Parent the sword to the hand bone, or add a dedicated `weapon` bone. Prefer a weapon bone, so code can attach the blade to it and animators can move the blade relative to the hand.
3. Animate with a camera at the engine's view-model origin and FOV, so poses read correctly.
4. Animate these clips: `raise`, `idle`, `swing_r2l`, `swing_l2r`, `swing_overhead`, `stab`, `hit_recoil` (bounce off a wall), `putaway`. Keep 1-2 key poses held for 2-3 frames at the strike extremes.
5. Export, then add them to a new `model viewmodel_sword` def.

**Free arm rigs and animation packs (check licenses yourself before shipping).**

| Asset | License | Notes |
|---|---|---|
| ["fps arms (rigged only)" by para, OpenGameArt](https://opengameart.org/content/fps-arms-rigged-only) | **CC0** (confirmed on page) | .blend and .fbx files, IK plus a hand handle bone and finger-curl constraints. Made from MakeHuman. Remove the constraints and bake before export. |
| ["Low poly FPS rifle and hands" by Robin Lamb, OpenGameArt](https://opengameart.org/content/low-poly-fps-rifle-and-hands) | **CC0** | glTF. The hands are posed for a rifle and would need reposing. |
| [Quaternius Universal Animation Library 1 and 2](https://quaternius.com/packs/universalanimationlibrary2.html) | **CC0** | Third-person humanoid clips (UAL2 includes melee and armed combos). Useful as reference or for retargeting arm motion. The .blend source costs extra. |
| [Mixamo](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html) | Royalty-free in games, no credit required, **no redistribution of raw files** | Doom 3 .pk4 files are easy to unpack, so shipping raw-ish md5 files may count as redistribution. Read the current Adobe terms. |
| itch.io [PSX FP arms](https://drillimpact.itch.io/psx-first-person-arms-free) and [Keyschain arms rig](https://keyschain.itch.io/first-person-arms-rig) | Not stated in search results | Check before use. |

---

## 4. Recommended plan (biggest visual gain per hour)

1. **Bezier arc, alternating directions, and easing (about half a day).** Replace the stab and chop with three mirrored slash curves using the easing table, and play the matching fists punch anim. This gives the largest single improvement because it fixes the "poke" look.
2. **Swept multi-point traces (about half a day).** Hits will match what players see, which matters for PvP fairness. Reuse the same samples for step 3.
3. **Trail ribbon and hit-stop with a clang (about half a day).** Use the blade samples from step 2. A 40-90 ms swing-clock freeze on hit.
4. **Small directional camera roll and kick (1-2 hours)** through the existing `recoilAngles` and kick code, plus view bob damping during swings.
5. **Then keyframed animations.** Try the Blender, built-in glTF exporter, RBDOOM pipeline with one test clip. Fall back to the sergey-k-lapin MD5 addon if it fails. Use the CC0 para arms rig with a weapon bone. Drive the hit window with `frame N object_call`. Keep the procedural trail, traces and hit-stop on top of the keyframed animations.
