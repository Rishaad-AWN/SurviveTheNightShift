---
name: expansion-plan
description: Batched roadmap for Store 2.0 map expansion, outdoor play, power outages, horror audio, analog UI overhaul, and post-Batch 5 Shift overhauls
metadata:
  node_type: memory
  type: project
  modified: 2026-11-15T20:19:00+07:00
---

# Expansion Plan — Store 2.0, Outside Play & Analog UI

Turns *Survive the Night Shift* from a single bright indoor room + placeholder UI into a claustrophobic roadside gas station horror loop, split into 5 independent playable batches.

See [[Home]], [[project-status]], [[user-preferences]], [[CLAUDE]].

## Non-Negotiable Rules
- Customer NPCs & Regulars 1-3 + 5 stay Roblox avatars (`Systems.Avatars`); no workspace Tell attributes.
- All new 3D buildings/props are hand-built in Blender (`Assets/Models/store_props.blend`) + atlas textures, uploaded via Open Cloud (never Roblox AI generation or Creator Store).
- Voices (`Callum` Manager calls incl. Night 5 trap) & SFX via ElevenLabs / SoundCraft; no placeholder ping tones for horror cues.
- Solo-safe & mobile-safe: no one-way soft-lock doors; keep walkable floors flat (`Y = 0.2..0.3`), doorways >= 4 studs wide; verify zero blocked paths with `screen_capture` before shipping each batch.

---

## Batch 1 — Blender Exterior & Back-Wing Kit ✅ (Complete — v48 / v56 / v73)
**Goal:** Build and verify all new low-poly props/structures in Blender first.
- Model in `Assets/Models/store_props.blend` (`MapExpansion` scene + tight UV atlas):
  - Outdoor: `GasCanopy` (2-island illuminated fascia), `GasPump` (nozzle + faded display), `FuseBox` (metal housing + lever), `PineTree` (3 dark silhouette variants), `Car` upgrade / headlights frame.
  - Back Wing / Alley: `TallShelf`, `StoragePallet`, `CoolerRack` (frosted wired-glass pass-through), `MetalBackDoor`, `WallPackLight`, `ACUnit`.
  - Revisions & V4 additions: `TallShelf_Empty`, `TallShelf_Stock`, `ShelfAisle4_Broken` (`StoreAtlas`), `ExtBundle_V2` (`PineTree_A/B/C`, `GasPump`, `ACUnit`, `MetalBackDoor`, `FuseBox`, `Car` with `exterior_atlas_v2`), `MonsterBundle_V3_AnalogHorror`, and `FixBundle_V4` (`M333_Head`, `A4_Head`, `GasPump_Broken` — Model `81059907183146`).
- Visually inspect Blender multi-angle preview renders, update `Assets/Models/manifest.json`, export `.fbx`, upload via Open Cloud -> `ServerStorage.BlenderModels`.
- **Gate:** All new assets approved & verified in Blender + Studio Edit capture. ✅

## Batch 2 — Store 2.0 Map Expansion (`Workspace.Map`) ✅ (Complete — v52 / v56 / v73)
**Goal:** Rebuild spatial flow (`~140 x 130` studs total, 0 empty dead filler) with broken sightlines and outdoor perimeter.
- **Front Yard (`Z = 22..72`):** Gas canopy & 4 pumps, lot lines, highway strip, flickering streetlamp, dense foggy `PineTree` border + `Atmosphere` haze (eliminates black skybox edge).
- **Main Sales Floor:** Multi-aisle `80 x 44` (`X = -30..+50, Z = -22..+22`) layout with 6 gondola rows (5 shopping lanes), taller shelving endcaps blocking cross-aisle vision, dimmer flickering `Aisle 4` nook with `ShelfAisle4_Broken` shelves, framed `Staff Door` (verified clear of fridges), true empty restock shelves (`TallShelf_Empty` + aligned `TallShelf_Stock` toggled via `Transparency = 1/0`).
- **Winding Back Wing:** L-shaped dim employee hall -> `Storage Maze` (`StockPile` deeper inside) -> `Walk-In Cooler` behind drink fridges (frosted peek window into store) -> cramped single-stall `Restroom`.
- **Walled Dumpster Alley:** Fenced dark loading alley + buzzing wall light, relocated `Dumpster`, exterior `FuseBox` on side brick wall, hydraulic `MetalBackDoor` with outside pull-latch (solo-safe), side walkway loop to lot.
- **CCTV Expansion:** Expanded from 4 to 6 cameras (`Front Door`, `Register`, `Aisle 4`, `Back Storage`, `Gas Canopy`, `Dumpster Alley`) with live `CCTVScanner` threat/biometric alerts & `[SPACE]` IR Flash (`Remotes.CCTVFlash` -> `_G.CCTVRepelSector`).
- **Update Back-Room & Regular Bounds:** Updated `inBackRoom`, `Aisle4`, and `3:33` spawn path (emerge from highway fog through gas canopy + exterior/interior `NightProwler` roam) to match new coords.
- **Gate:** Edit-mode walkthrough `screen_capture` of every doorway, alley, back maze, and all 6 camera angles + `save_place`. ✅

## Batch 3 — Power Outages, Outside Play & Pacing (`ServerScriptService.Systems`) ✅ (Complete — v73)
**Goal:** Make outside areas, darkness, and `Flashlight` essential survival mechanics.
- **`Systems.Breaker`:** Outage events killing ceiling fluorescents to emergency glow until repaired at `Workspace.Map.Blender.FuseBox.Body.BreakerPrompt` (`"Reset Breaker"`).
- **`NightProwler` (Exterior & Interior Threat):** Roams `6` outside/inside/beyond-Aisle-4 waypoints; quickly repelled by `0.20s` active `Flashlight` beam (`-4.5` backward flinch recoil, 3-height checks + horizontal cone raycast, `0.06s` pitch reporter) or `Cam 3` IR Flash; catches players on `<= 4.8`-stud proximity (standing still or moving).
- **Exterior Tasks:** Outdoor broken pump repair (`"Fix broken gas pumps"` — swaps `GasPump_Broken` to repaired `GasPump` model, clears sparks/fault light, plays `RepairSFX`).
- **Flashlight & Carry Lockout:** Removed `StarterPack.Flashlight` from toolbar; toggled via `[F]` (`Remotes.ToggleFlashlight` via `UIS`/`ContextActionService`/HUD), uses drained battery (`1.8%/s`) with rare randomized battery pickups (`<= 2` active across `18` spawns), and carrying physical boxes (`Carrying = "Box"` / `Carrying ~= nil`) blocks/clears the flashlight.
- **Horror, Avatar & Lighting Overhaul (V4 -> v73):** Darker atmospheric interior (`Brightness = 0.35`, `ExposureCompensation = -0.42`, `FogEnd = 105`), `JumpscareRigs` rebuilt with flush curved-UV `ClassicFace` decals (`FaceSmilerV3`, `FaceOldLadyV3`, `FaceTeenV3`) and integrated `M333_Head`/`A4_Head` jaws (`0` `FaceCard`s), `4`-Regular `watchRegularStare` tracking/lunge (`StareVignette`, `Lighting.StareEffect`), and `1.35s` 3-phase stop-motion jumpscares with 6-channel DSP horror audio.
- **Night Pacing:** Set `Config.NIGHT_SECONDS = 330`.
- **Gate:** Playtest verification (`ClockSpeed`), `BreakerPrompt`, `GasPump_Broken` swaps, `NightProwler` beam pushback, `ToggleFlashlight` + carry lockout, 0 console script errors + `save_place`. ✅ (Saved Team Create **v73**)

## Batch 4 — Horror Audio & False-Alarm Dread ✅ (Complete — v77)
**Goal:** Replace placeholder ping/step loops with real atmosphere and psychological tension.
- **Packed & Uploaded Assets (`Assets/Sounds/build_audio.py`, `Assets/Sounds/Build/audio_manifest.json`):** Copied `mgr_n1_a3.mp3` and extended `build_audio.py` (`loops_pack.ogg`), generating `38` voice clips (`148.95 s`), `18` SFX clips (`54.36 s`), and `6` seamless ambient loops uploaded via Open Cloud: `voices_pack` (`111475172588401`), `sfx_pack` (`117973389176946`), `loop_rain_out` (`123508559126457`), `loop_rain_in` (`110824539851754`), `loop_buzz` (`76909572774701`), `loop_cooler` (`130770663101454`), `loop_static` (`130344168165411`), `loop_a4_drone` (`127468286957657`).
- **Soundscape & SFX (`ReplicatedStorage.Shared.Audio`, `AudioBank`, `Remotes.AudioCue`, `StarterGui.HUD.ShiftClient`, `LightStates`, `CoolerAudioEmitter`):** Night indoor/outdoor rain crossfade (`pos.Z > 22.2 or pos.X < -30.2`, camera-aware on CCTV), fluorescent buzz cutting abruptly to `0` on `Blackout`, 3D Walk-In Cooler compressor hum (`CoolerAudioEmitter.Loop_cooler` at `(-30, 4.5, -14)` toggled by `LightStates`), heavy breaker clunk + `power_down`/`power_up`, back-door `door_clang`, `latch`, `glass_thud`, `door_chime`, pump `repair`, `flash_click`, `gravel_1..4` grounded outdoor footsteps, `sting`/`sting_soft`, and `6 AM` `dawn` cue.
- **Manager Voice (`Manager`, `Shift`, `ShiftClient`):** All Nights 1–5 + Overtime + Night 5 Fake Manager door-trap call (`275` min) wired to ElevenLabs clips playing cleanly without extra phone EQ/static overlay (already baked into MP3s), without double-playing audio.
- **Uncanny Normal Customers & `Aisle 4` Build-Up (`Avatars`, `Customers`, `Aisle4`):** Gender-matched 3D spatial `clerk_greet` / `cust_*` / `cust_thanks_*` + `Echo` `echo_lure` / repeated SFX, `25%` harmless canopy glass-stare (`Z = 27.5`), `30%` unsettling post-checkout remarks with `sting_soft`, escalating `a4_drone` driven by `Aisle4LookProgress`, and fixed missing `Guard` import in `Aisle4:346`.
- **Gate:** Live Playtest verification (`0` Server errors, `0` Client errors, `Blackout` toggling `Loop_cooler.IsPlaying = false` & `Loop_buzz.Volume = 0`, live Manager call subtitle) + `save_place` (**v77** / **v81**). ✅

## Batch 5 — Analog Horror UI Overhaul & Combat/Audio Polish ✅ (Complete — v81)
**Goal:** Eliminate every AI-looking dark `UICorner` + `UIStroke` box using handcrafted 9-sliced analog textures while keeping the in-game HUD compact and unobstructed, plus clean Manager MP3 playback and responsive `[F]` Prowler flashlight repel.
- **Handcrafted Analog UI Textures (`Assets/UI/build_ui_assets.py`, `Assets/UI/ui_manifest.json`):**
  - Uploaded 5 crisp PNG decals via Open Cloud -> Image IDs: `notepad_card` (`rbxassetid://110751304399526`, `SliceCenter 64,48,448,592`), `thermal_receipt` (`rbxassetid://96647475865924`, `SliceCenter 48,64,464,616`), `crt_overlay` (`rbxassetid://89529958568157`, `Stretch`), `dark_tag` (`rbxassetid://116021721032433`, `SliceCenter 36,36,476,124`), `ink_stamp` (`rbxassetid://78800480793239`, `SliceCenter 20,20,236,76`), preloaded via `ContentProvider:PreloadAsync`.
- **Compact Non-Crowded HUD (`StarterGui.HUD.Clock`, `ClockClient`, `ShiftClient`):**
  - Compact top-center `Clock` (`204×28`), top-right `StatsPanel` (`184×54`) + `[R] RULES` ink stamp (`104×24`), bottom-right `FlashlightHUD` (`176×40`), and top-left `[T]`-collapsible `Tasks` legal pad (`268` wide, `PaddingLeft = 44`, ASCII `[-] TASKS [T]` / `[+] TASKS [T]`, zero truncation across all 6 task rows).
  - Analog modals & CRT: `RulesPanel` (`390×320` legal pad), `Change` (`356×216` register receipt), `NightSummary` (`390×336` store receipt), and `CCTVFrame` (`CRTOverlay` scanlines/vignette, `cctvTop`, `CCTVScanner`, `cctvBar`).
- **Phone Filter Removal & Fast `NightProwler` Repel:**
  - Stripped runtime `EqualizerSoundEffect`/`DistortionSoundEffect` & `Loop_static` overlay so ElevenLabs pre-filtered phone MP3s play naturally.
  - Lowered `NightProwler` repel threshold (`0.65s -> 0.20s`), added 3-height sample points + horizontal-cone raycast + `-4.5` backward flinch recoil, and sped up `ShiftClient` look-pitch updates to `0.06s`.
- **Gate:** Studio Playtest (`0` Server errors, `0` Client errors, `TextFits = true` on all `Tasks` rows) + `screen_capture` inspection (`Batch5_RulesPanel`, `Batch5_NightSummary`, `Batch5_Final_HUD`) + `save_place` (**v81**). ✅

---

## Post-Batch 5 Overhauls & Survival Systems ✅ (Complete — v86 -> v148)
- **Full Showroom Expansion & Clean Realistic Departments (`v124 -> v146`):** Main sales floor expanded to `X = -30..+132, Z = -22..+38` with Grocery aisles, East Hardware racks & bulk pallets, outward-facing `StoreDept_MidSnacks`/`CheckPromo`/`CheckImpulse` showroom island/endcap, relocated Aisle 4 wing (`X = 123.00`), cleared Checkout/Register lanes (`(-22.50, 1.85, 21.85)` `-|` L-counter), grounded props (`minY = 0.20`), `18` clear `BrowseSpots`, and `12` `RestockSpot`s + synced `TrashCan`.
- **9-Camera Panning CRT CCTV, Deterministic Power & `StandbyGenerator` (`v86 -> v128`):** `3` blast doors (`BackRoomBlastDoor` with capacitor charge; inside-only `AlleyBlastDoor` and `StorageBlastDoor`), in-CCTV door buttons (`CCTVDoor`), Night/Time display (`CounterClock` pickup replacing always-on HUD clock), `9` `SecurityCam`s with `A`/`D` horizontal pan (`±54°`), and deterministic load-based generator drain + Dumpster Alley `StandbyGenerator` + preventive `<= 60%` Spare Fuse swaps (`Breaker`).
- **Hiding Lockers, Barrels, Struggle & Oxygen Exhaustion (`v132 -> v135`):** `8` `HidingSpot`s (`4` Lockers + `4` Barrels) in `Workspace.Map.Detail.HidingSpots` with peephole UI, close-range cursor-slide door struggle (`4.8s`), and `~16s` oxygen exhaustion forced ejection + `6.0s` cooldown + monster sound alerts (`Hiding`, `LockerClient`).
- **Articulated `10.60`-Stud Horror Rigs, Smooth Gait, NPC Steering & Scream Audio (`v104 -> v135`):** Unified `Aisle4Thing`, dormant-static deep Back Storage `BackroomEntity`, `Monster333` (`10.60` studs tall, exact grounded `FOOT_OFFSET`s, per-instance `MonsterAnimClient` `phaseCache` + doorway ducking), Customer `steerNPC` whisker obstacle avoidance & stare faceback protection, organic scream audio (`AudioBank`), zero-jump Sprint/Stamina, `[CTRL]` Shift-Lock toggle, and Owner Admin Panel (`342187756`).
- **Realism Camera, `[CTRL]` Shift-Lock Sync, `[C]` Crouch Stealth & `-|` `Counter_V3` / `Register_V2` (`v140 -> v146`):** Non-compounding first-person breathing/head-bob/strafe-bank (`Humanoid.CameraOffset` + pre-camera rotation strip, `0°` idle tilt, FOV `68.0/70/74.0`), pre-input/pre-camera `[CTRL]` Shift-Lock + `HUD_MODAL_NAMES` sync, first-person hiding of torso/neck/shoulders/legs & idle empty-handed arms with contextual `LEFT_FOREARM`/`RIGHT_FOREARM` tool/carry display (`FirstPerson`), `[C]` crouch toggle with R15 limb pose (`-1.22` camera drop), stealth detection/LOS reductions behind counters/shelves (`Aisle4`, `BackroomAI`, `Customers`), `CrouchDustEmitter` + `CrouchStealthVignette` + `CrouchBadge`, `SFX_V5` (`78746754291597`) synced footsteps, inward-rotated `ShelfAisle4_Broken` shelving, and `-|` L-shaped East-wing Blender `Counter_V3` (`101036523243222`, `Coll_Front`/`Coll_Wing`) + `Register_V2` (`107787777282994`) sharing embedded `counter_register_atlas` (`124661685691038`).
- **Flush `CounterClock`, Collision-Swept Monster/NPC Pathing (`Systems.NavMove`) & Footstep Hearing (`v148`):** Seated `CounterClock` flush on `Counter_V3.CTR3_Top` (`minY = 3.5020`), replaced broken NPC fridge/register waypoints (`(-10.5, 3, 12.5..13.0)` -> `Slot 1 Z = 13.3`) and close-range `steerNPC` jitter, introduced shared `Systems.NavMove` (`Spherecast` body wall-slide + `AgentHeight = 6.2` doorway-clear NavMesh followers across `Aisle4`, `BackroomAI`, `Customers`/`Monster333` with Back Storage West spot shifted clear of `HideBarrel_StorageWest`), and wired server-authoritative Footstep Hearing (`Silent` crouched `0` studs, `Walk` `24` studs, `Run` `64` studs with wall/door attenuation). See [[project-status]] for full verified details through **v148**.
