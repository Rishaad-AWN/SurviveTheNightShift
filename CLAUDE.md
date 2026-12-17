# SURVIVE THE NIGHT SHIFT — Project Context

Roblox first-person co-op horror game. Players work the night shift (11 PM → 6 AM) at a convenience store. Some customers are **Regulars**: things wearing human skin. Spot them by their tells, follow the rules, survive 5 nights.

One-line pitch: *"Work the night shift with friends — but some customers aren't human."*

## Environment (already set up)
- **Roblox Studio** place "SURVIVE THE NIGHT SHIFT": placeId `128525030545616`, universeId `10776127094`. Connected via the official Studio MCP (`mcp__Roblox_Studio__*`). Always call `list_roblox_studios` first to get the `studio_id`.
- Already configured: universe PRIVATE, max players 5, API services enabled, avatar settings tuned (R15, standard R15 anims, single collider, accessory sound/VFX/emissives off), horror lighting baseline (ClockTime 0, black ambient, FogEnd 150, Atmosphere, low Bloom, desaturated ColorCorrection, LightingStyle Realistic + PrioritizeLightingQuality).
- Studio limits: AI cannot read/write some properties (e.g. old `Lighting.Technology`); cannot install plugins; `upload_image` only takes http URLs. Use `open_cloud_invoke` for universe/place settings, and for local asset uploads from approved folders.
- Plugin installed by user: Building Tools by F3X. (Moon Animator 2 later for Regular animations.)
- **Blender** connected (`mcp__Blender__*`): custom Regular models + animation.
- **ArtCraft apps** (MCP, user scope): VectorCraft (logo, UI icons), PhotoCraft (thumbnails), SoundCraft (horror sound editing), TextureCraft (paint custom models). MaterialCraft is connected but NOT useful — make textures in Blender instead (see Tool priority).
- Asset folder: `C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift\Assets\` (UI, Decals, Materials, Sounds, Models, Thumbnails). Existing: `Decals\niteowl_sign.png`.
- Import into Studio: images → Asset Manager import / drag in; models → File → Import 3D; audio → Asset Manager. No plugins needed. In-game signs/price tags/rule notes are better as SurfaceGui + TextLabel (no upload/moderation).

## Tool priority
**Never use Roblox's AI generation** (`generate_mesh`, `generate_material`, `generate_texture`, `generate_scene`, `generate_procedural_model`) or Creator Store models. The user banned it on 2026-11-13: the output was low quality and not controllable.
- **NPCs (customers and Regulars) are Roblox avatars** built from HumanoidDescription with classic catalog clothing/hair (module `Systems.Avatars`); faces are SurfaceGui frames. Regulars are scary through wrong proportions, wrong faces, motion and sound — not Blender bodies (user decision 2026-11-13: the Blender NPCs looked bad).
- **Every other model and every texture is hand-built in Blender**, then imported into Roblox. Source file: `Assets\Models\store_props.blend`. Helpers live in the Blender text block `nso_helpers` (texture-sheet drawing, mesh builder, FBX export, preview render).
- Textures are flat artwork sheets rendered in Blender: `store_atlas.png` (product packaging), `props_atlas.png` (materials, keypads, screens, car parts), `tex_floor/wall/ceiling/asphalt/concrete.png` (building surfaces). Meshes map their UVs onto these sheets so labels stay sharp.
- Import route: upload the FBX (texture embedded) with `open_cloud_invoke` to `/assets/v1/assets`, then `insert_asset`. The folder `Assets\Models` must be approved in Studio under Assistant Settings -> MCP Permissions. `Assets\Models\manifest.json` holds each model's bounding box for placement.
- Plain Roblox parts are fine for walls, floors, glass, light tubes and invisible logic parts (colliders, prompt anchors). SurfaceGui text is fine for signs.
- **Voices**: ElevenLabs (`creative_generate_speech`). Manager voice = "Callum - Husky Trickster" (`N2lVS1w4EtoT3dr4eOWO`), model `eleven_v4`.
- Other art: thumbnail (PhotoCraft), sound editing (SoundCraft), logo/icons (VectorCraft). Use a better connector if one is available.
- Layout notes: the drinks fridges stand on the LEFT wall (x = -28), never on the back wall where the STAFF ONLY door is. Restocking puts the stock box on top of a shelf unit.

## Core settings
| Setting | Value |
|---|---|
| Players | 1–5, solo works |
| Mode (V1) | Shift mode: all players are Workers vs AI Regulars |
| Nights | 5 per shift, ~7 real minutes each (11 PM → 6 AM) |
| Camera | `LockFirstPerson` during nights (show own hands/arms holding tools), third person in lobby & spectate |
| Art style | Lo-fi realistic horror: dim fluorescent lights, fog, muted colors, one red danger accent |
| Platforms | PC + mobile (mobile touch controls must work) |
| Places | Two-place structure: **Break Room** lobby (start place) → TeleportService reserved server → **Shift** place per map. The existing Studio place is used to build the Shift first; the Break Room place is created in Week 5 and becomes the start place. |
| Scaling | Customers, tasks and Regular visits scale with player count (solo = fewest; 4–5 players = one extra Regular visit per night) |

## Fail / win flow
- **Caught** = that player is out for the night. They choose: **Spectate** teammates (third person) or **Leave** to the Break Room. Spectators rejoin at the start of the next night.
- Night is won if at least one Worker is alive at 6 AM. If everyone is caught, the night fails and the team retries **that night** (not Night 1).
- Progress saves after every night, so a shift can be continued later (mobile sessions are short).
- Anti-grief: a broken rule punishes the player who broke it first (the Regular targets them), not the whole team.
- **Mistakes** (for the zero-mistake bonus): wrong change, a customer leaving unserved, a broken rule, a task unfinished at 6 AM. Never a mistake: correctly handling a Regular (declining Exact Change, not serving The Faceless, not greeting The Echo) or customers turned away by the locked door.
- **Register**: scan the customer's items, take payment, tap the correct change. Greeting is a button prompt (E / tap), never chat.

## Story (lore, delivered via notes/tapes — no cutscenes)
NiteOwl 24/7 store chain hires night clerks: "Good pay. No experience needed. Just follow the rules." Every previous clerk vanished. The **Manager** is never seen — he calls the store phone and leaves rule notes. The **Regulars** come in every night; the rules keep them calm. Hidden truth (finale, later map): the Manager is a Regular who hires clerks to feed the others.
Collectibles: CCTV tapes, manager notes, employee files (3–5 per map).

## Maps (V1 = 2 maps)
1. **Roadside Store** (starter, unlocked): one room, register, 4 aisles, drinks fridge, bathroom, back room with CCTV monitor. Aisle 4 = forbidden aisle, its light always broken. Dark parking lot, one flickering streetlight.
2. **Highway Gas Station** (unlock at Rank 3): store + outdoor pumps + car wash + diner booths. Bigger, forces players to split up.
Later updates: 24h Pharmacy → Laundromat → NiteOwl HQ (finale).

## The 5 Regulars (AI)
| # | Name | Look | Tell | Rule | Fail |
|---|---|---|---|---|---|
| 1 | The Smiler | Man with fixed grin | Never blinks | Don't look at his face > 3 sec | Lights out, he appears behind you |
| 2 | Exact Change | Old lady, coin purse | Pays with old rusty coins | Press "Decline" at register | She slowly follows the player who accepted until 6 AM; her touch = caught |
| 3 | The Echo | Teen in hoodie | Repeats the sounds players make one second late (greeting line, footsteps, register beep). No chat needed, so it works solo and on mobile | Stay silent while it's inside: no greeting, no walkie, no running | Mimics a teammate's voice and name tag to lure you (solo: mimics the Manager's phone voice) |
| 4 | 3:33 | Tall figure, raincoat | Arrives exactly 3:33 AM | Lock front door before 3:33 | Gets in and hunts, starting with whoever left or reopened the door |
| 5 | The Faceless | Office worker | No face on the CCTV monitor | Don't serve; hide in back room till it leaves | Instant catch |
Nights 1–5 introduce one new Regular each; Night 5 can spawn all. Normal NPC customers must vastly outnumber Regulars.
**Randomized every night** (replay value): which customer is the Regular and what time it arrives are random (3:33 excepted). Each Regular has a second tell and shows only one per visit: Smiler = no breath fog at the fridge · Exact Change = no reflection in the door glass · Echo = no footstep sound of its own · Faceless = door chime doesn't ring for it.
**Aisle 4**: looking into it for 3+ sec after midnight makes the thing in the aisle step closer; the third time it catches the player who looked. Tasks never spawn in Aisle 4.

## Rules note (rules appear on the night their Regular first arrives)
1. Greet every customer. 2. Never look at Aisle 4 after midnight. 3. Never stare at a customer's face. 4. Only accept modern coins. 5. Lock the front door at 3:30 AM. 6. If someone has no face on the camera, go to the back room. 7. The Manager will never ask you to open the door.
Night 1 = rules 1-3 (Smiler) · Night 2 = rule 4 (Exact Change) · Night 3 = no new written rule; the Manager hints by phone "some of them don't like noise" (Echo) · Night 4 = rule 5 (3:33) · Night 5 = rules 6-7 (Faceless). (Night 5: a fake "Manager" calls asking to open the door.)
Rule 1 vs The Echo is an intended trap: greeting it breaks the silence rule. The front door has a latch **any** Worker can use — no tool needed. No customers arrive while it is locked. 3:33 leaves at 3:45 AM, then Workers unlock the door and customers return. The Night 5 fake Manager call comes while the door is locked.

## Worker tasks
Serve at register, restock shelves, mop spills, take out trash, check CCTV, answer phone, refuel cars (Map 2). Tasks pull players away from safety.

## Tools (unlocked by rank + bought with wages)
Flashlight (start) · Walkie-talkie · Door key (locks the back room door from inside) · Pocket mirror (shows a Regular's true reflection) · Salt pouch (slows one Regular 10 s).

## Progression
Wages: ~100 per night survived, bonus for zero mistakes, ×2 for completing all 5 nights. Ranks: 1 Trainee (Map 1, flashlight) · 2 Cashier (walkie, uniform color) · 3 Shift Lead (Map 2, door key) · 4 Night Manager (mirror, hard mode) · 5 Survivor (salt, gold name tag). Grind stays short (1–3 runs per unlock). Rank goes up by total nights survived: 5 / 10 / 20 / 35 for Ranks 2 / 3 / 4 / 5. Save with DataStores (server only, pcall, retries).

## Monetization — FAIR, never pushy (user rejected aggressive/pay-to-win passes)
| Item | Price |
|---|---|
| Night Owl Supporter (badge, owl pin on uniform, thank-you note, name on the Break Room supporter wall) | 99 R$ |
| Uniform Locker (all colors of earned uniforms) | 149 R$ |
| Pocket Radio (in-game music stations; nearby teammates hear it too; never reacts to Regulars and never counts as noise for The Echo) | 79 R$ |
| Flashlight Skins pack (cosmetic; replaced Overtime Pay, which was a paid boost) | 149 R$ |
| Private servers | FREE (friends game — helps growth) |
No revives, skips, popups on death, or stat boosts for sale. No developer products, no premium currency, no countdown-timer offers, no purchase prompts during a shift. The shop is one locker in the Break Room and every pass says exactly what it gives. Income plan: passes are cosmetic/support only; playtime itself earns through Roblox's engagement-based payouts, so retention is the money-maker. Full game playable free. Shop is opened by the player, never forced.

## Replay loop (why players come back)
- **First session**: Night 1 is guided by the Manager's phone calls (no text tutorial). First scare inside 2 minutes, first wage and first unlock shown at 6 AM. Two nights = 14 min, past Roblox's 10-minute engagement mark.
- **Overtime (endless mode)**: unlocked after surviving the 5-night story. Nights continue 6 → 99 with random Regular combinations and a night modifier (power cut, storm, double customers, broken CCTV). Personal-best night on the cork board leaderboard; badges at Night 10 / 25 / 50 / 99. Reuses every existing system — no new content needed.
- **Roles** (earned with wages, never sold; pick one in the Break Room): Cashier (faster register) · Stocker (carries 2 boxes) · Janitor (mops faster, sees spills) · Security (handheld CCTV view). Gives a 5-player team reasons to coordinate and replay.
- **Reward pacing**: small and fast (wages every night) mixed with big and slow (ranks, roles, Map 2, Journal pages). Every end-of-night screen shows the next unlock and how close it is.
- **Punch card**: clock in daily; 7 punches = a cosmetic. A missed day does not reset it (no punishment).
- **Friends bonus**: +10% wages per friend in the shift (max +40%).
- **Codes**: a free wage code with every update.

## Retention hooks (ongoing content)
Daily Rule for the whole server (changes daily) · login streak · a new Regular or a variant of an existing one every 2–3 weeks · monthly new map = new story chapter · collections (Regular Journal, tapes, files). Roblox's algorithm judges D1/D2-7/D8-28 retention.

## UI
Clock (top center) · Wages (top right) · Rule note button · Task list (left). Lobby = **Break Room** (third person): lockers (uniforms), cork board (leaderboard, missing posters), elevator to start a shift, map select, shop.

## Sounds
Fluorescent buzz, door chime, rain, footsteps (normal + wrong), phone ring, register beep, a sting per Regular, 6 AM bird chirp.

## Later (not V1)
Mode 2 "Regulars" PvP (1–2 players disguised as Regulars, AI fills empty slots, cosmetics only), seasonal Shift Pass (free track meaningful, premium cosmetic).

## Build plan (~6 weeks)
1. Map 1 layout, night clock, lighting states, first-person camera
2. NPC customers + register + tasks + guided Night 1 (Manager phone calls)
3. Regulars 1–3 + rules + fail/win
4. Regulars 4–5, Night 5 finale, wages + ranks + DataStore save; roles and Overtime endless mode only if the week has time, otherwise first post-launch update
5. Map 2, tools, Break Room lobby, shop + passes
6. Sounds, polish, mobile test, playtest → launch

## Working rules
- Server-authoritative logic; validate every RemoteEvent on the server.
- Organize: ServerScriptService (systems), ReplicatedStorage (shared modules, remotes), StarterPlayerScripts (client), use CollectionService tags (e.g. `Task`, `Light`, `Shelf`).
- Playtest with `start_stop_play` and check `get_console_output` after each system.
- Keep parts/meshes light for mobile. Save with `save_place` at the end of each finished step.
- Inspirations: "Dead End Job", "The Convenience Store" and "99 Nights in the Forest" (survive-N-nights hook). Inspiration only — never use their names, characters, maps, art or sounds.

## Current State & Store 2.0 Expansion Handoff
- **Weeks 1–4, Store 2.0 Batches 1–5, Horror & Rig Overhauls, Store Expansion (`X = -30..+132, Z = -22..+38`), 9-Cam Panning CCTV, Deterministic Power (`Breaker` + `StandbyGenerator`), Locker/Barrel Hiding + Oxygen Exhaustion, Giant (`10.60`-stud) Monster Path/Animation Fixes, Calmed Non-Compounding Realism Camera + `[CTRL]` Shift-Lock Sync + `[C]` Crouch Stealth + Hidden First-Person Body/Crouch Limbs, Outward-Facing Gondola Shelves, Rotated Aisle 4 Broken Shelves, `-|` L-Shaped `Counter_V3` / `Register_V2` Rebuild + Flush `CounterClock`, `Systems.NavMove` Capsule Wall-Slide / `AgentHeight = 6.2` Pathing, and Monster Footstep Hearing** plus the 2026-11-16 pathing rewrite, V6 footstep pack, monster stare/dread pass and the V7 feedback pass (PBR monster remodel, paperwork HUD redesign, crawl vents, doorway squeeze, 333 door break, V7 SFX) are complete and saved to Team Create **v213** (v208–213: instant blast-door boom, register stares, wall-slump sit, straight 3:33 break-in + hidden latch, tier-filtered admin panel; v201–207: shelf frames visible, 4.6-stud vents, trimmed blast/locker/333 SFX, SlamAt-synced 3:33 barge, monster foot grounding, matte monster roughness, `PlayerGaitClient` for other players' walk/run/crouch; earlier v193: (V8 monsters, MonsterAnimClient v9.1 gait/idle rewrite + real-speed stride, crouch vents, Blender relief Regular faces) (`placeId: 128525030545616`, `universeId: 10776127094`).
- Key live systems beyond the original Week-1 baseline:
  - **Map & Layout:** Expanded Showroom (`X = -30..+132, Z = -22..+38`) with non-repetitive Grocery & East Hardware zones (`RestockSpot1..12`, `BrowseSpot_1..18`), outward-facing `StoreDept_MidSnacks` / `StoreDept_CheckPromo` back-to-back gondola island (`Z = 6.80 / 8.50`) & `StoreDept_CheckImpulse` endcap (`(27.50, 3.40, -3.10)` facing South), `-|` L-shaped East-wing Blender `Counter_V3` (`101036523243222` around `(-22.50, 1.85, 21.85)` with `Coll_Front`/`Coll_Wing`) + `Register_V2` (`-21.75, 4.47, 18.05`) sharing embedded `counter_register_atlas` (`124661685691038`), flush `CounterClock` (`minY = 3.5020` on `CTR3_Top`), `Phone` (`-16.70, 3.912, 22.85`), Aisle 4 Wing at `X = 123.00` with inward-facing `ShelfAisle4_Broken` shelves, `12×12` lit Back Storage (`X = -30..+84, Z = -151..-37`), Dumpster Alley with `FuseBox` + `StandbyGenerator`, and `8` `HidingSpot`s (`4` Lockers + `4` Barrels).
  - **Realism Camera, `[CTRL]` Shift Lock & `[C]` Crouch Stealth (`FirstPerson`, `Movement`, `Audio`, `SFX_V5`):** Non-compounding first-person camera (`Humanoid.CameraOffset` breathing/head-bob with `0°` idle tilt, subtle walk/sprint/crouch roll/pitch stripped via `appliedCamRotCF:Inverse()` in `RealismCamPre`, FOV `68.0` crouch / `70` walk / `74.0` sprint), `[CTRL]` Shift-Lock state enforced pre-input (`RealismCamPreInput`), pre-camera (`RealismCamPre`), post-camera, and on `WindowFocused` with accurate `HUD_MODAL_NAMES` (`RulesPanel`, `NightSummary`, `Change`, `ShiftRoster`, `OwnerAdminPanel`), full first-person hiding of body/neck/shoulder caps/legs & idle empty-handed arms with contextual `LEFT_FOREARM`/`RIGHT_FOREARM` tool/carry visibility and full third-person restoration (`Caught`/`OnCCTV`), plus `[C]` toggle (`CROUCH_SPEED = 9.5`, `-1.22` camera drop / `-0.22` Z, R15 `rootT` `-1.08` drop & `-6°` pitch / `waistT` `-6°` pose, stealth peripheral vignette, `CrouchBadge` `"CROUCHED  [C] · SILENT"`, `CrouchDustEmitter`, `SFX_V5` footsteps, and enemy LOS/range reductions in `Aisle4`, `BackroomAI`, `Customers`).
  - **Survival & Hiding (`Hiding`, `LockerClient`):** Players can hide in Lockers/Barrels with louver/rim peepholes; close hides trigger a `4.8s` cursor-slide struggle (`LockerStruggle`), while staying too long drains oxygen over `~16s` (`LockerBreath`) and forcefully gasps/ejects the player at `0%` with a `6.0s` re-entry cooldown and monster alerts.
  - **Power & 9-Cam Panning CCTV (`Breaker`, `BlastDoor`, `CCTV`, `ShiftClient`):** Deterministic `%` drain calculated from active loads (`BASE`, lights, blast doors, CCTV, broken gas pumps), preventive Spare Fuse swaps (`<= 60%`) + `StandbyGenerator` boost (`+18%`), `3` blast doors (`Main`, `Alley`, `Storage`) toggleable via in-CCTV `CCTVDoorBar`, `9` `SecurityCam`s with `A`/`D` horizontal pan (`[-54°, +54°]`), interactive `CounterClock` (`[E]`) replacing always-on HUD clock, zero-jump `[Shift]` Sprint + auto-hiding `StaminaHUD`, `[CTRL]` Shift-Lock toggle, and Owner Admin Panel (`UserId = 342187756`).
  - **Monsters, NPC Pathing & Footstep Hearing (`NavMove`, `Aisle4`, `BackroomAI`, `Customers`, `Movement`, `MonsterRig`, `MonsterAnimClient`, `Avatars`):** Regular NPCs use classic cylinder-UV `ClassicFace` decals (`FaceCards = 0`), fixed register/fridge/browse corner-safe waypoints (`(-10.5, 3, 12.5..13.0)` -> `Slot 1 (-21, 3, 13.3)`), `AgentRadius = 1.25` NavMesh pathing, non-oscillating multi-height `steerNPC`, and fast-decay stare checks (`watchRegularStare`); `Aisle4Thing`, `Monster333`, and `BackroomEntity` stand `10.60` studs tall with per-model `phaseCache` 60 FPS `Motor6D` animation, low-doorway ducking (`clearH < 10.2`), organic scream audio (`AudioBank`), shared `NavMove` `Spherecast` capsule wall-slide + `AgentHeight = 6.2` doorway-clear NavMesh followers (with West Back Storage patrol point shifted clear of `HideBarrel_StorageWest` at `(-20.50, -89.25)`), and server-authoritative Footstep Hearing (`Silent` when crouched/still `0` studs, `Walk` `24` studs, `Run`/Sprint `64` studs with wall/door attenuation & investigation).
- Live Roblox scripts and map instances live in Roblox Studio (`ServerScriptService.Systems.*`, `Workspace.Map`, `StarterGui.HUD.*`, `StarterPlayerScripts.*`, `ReplicatedFirst.LoadingScreen`, `ServerStorage.JumpscareRigs`), while `Recovery/` is only an older snapshot from 2026-11-13.
- **2026-11-19 (`v247`, `placeId: 128525030545616`, `universeId: 10776127094`):** Fast join optimization (`ServerStorage.JumpscareRigs` + `ReplicatedFirst.LoadingScreen` + `StreamingTargetRadius = 256` + lazy `PlayerGui.ScareRigCacheHost`), counter-booth locker relocation (`HideLocker_WestStore` at `(-27.80, 0.20, 26.45)`), room-gated `Occluded` task/phone/box guidance + edge compass (`TaskGuideClient` + `TaskGuideBBGui` + `TaskEdgeArrowGui`), bulletproof jumpscare faces (`ShiftClient`), harder locker/barrel struggles (`Hiding` + `LockerClient`), hunting Regular NPC locker/barrel assaults (`Customers`), and ElevenLabs V8 SFX (`SFX_V8_ID = rbxassetid://104249721823921`, `Assets/Sounds/build_audio_v8.py`).
- For the complete **v171–v247** inventory (asset IDs, audio IDs, UI IDs, coordinates, system mechanics, verification logs), read:
  - `Notes/project-status.md` (complete live IDs, script changes, coordinates, constraints, verification)
  - `Notes/expansion-plan.md` (Batches 1–5 + post-Batch 5 milestones complete)
  - `Notes/user-preferences.md`
  - `BATCH2_PROMPT.md` (archived Batch 2 handoff prompt)
