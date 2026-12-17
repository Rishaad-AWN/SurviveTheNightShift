# Prompt for Batch 2 — Store 2.0 Map Expansion (Model / Session Handoff)

Open a session (Claude Code, Argon, or any agent with Roblox Studio MCP + workspace access) in `C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift`, keep the Roblox place **"SURVIVE THE NIGHT SHIFT"** open in Roblox Studio (`Edit` mode), and paste everything below the line.

---

You are executing **Batch 2 (Store 2.0 Map Expansion)** of **Survive the Night Shift** in Roblox Studio (`placeId: 128525030545616`) using the connected Roblox Studio MCP.

## 1. Read Context Files First (Once)
Before editing anything in Studio, read:
1. `CLAUDE.md` — non-negotiable game rules, horror tone, NPC avatar rules, Blender-only rule (never use Roblox AI generators or Creator Store assets).
2. `Notes/expansion-plan.md` — full Batches 1–5 spec; focus strictly on **Batch 2**.
3. `Notes/project-status.md` — live build state (**v48**), Studio MCP working constraints, **Batch 1** templates already imported in `ServerStorage.BlenderModels`, and hinge/pivot math.
4. `Notes/user-preferences.md` — autonomous decisions, short replies, layout blocker checks, visual quality priority.

## 2. Studio MCP Rules (Critical)
- Call `list_roblox_studios` first to get `studio_id`.
- **Never call Roblox Studio MCP tools in parallel** — always send **one** `Roblox_Studio` tool call at a time (`execute_luau`, `screen_capture`, `save_place`, `start_stop_play`, etc.).
- **No AI mesh generators / no Creator Store imports.** All structural geometry uses clean Studio `Part`s (walls, floors, glass, curbs, fencing, ceiling) + pre-built Blender props in `ServerStorage.BlenderModels` (`existing props` + **Batch 1** assets).
- Note on lighting during Edit captures: `Lighting` is configured for pitch-black horror night (`ClockTime = 0, FogEnd = 150`). Every playable indoor room, gas pump island, exterior walkway, and dumpster alley needs subtle moody practical lights (canopy soffits, `WallPackLight` bulbs, flickering lot `StreetLamp`, ceiling fluorescents tagged `"Light"`) so visibility matches flashlight/horror play.

## 3. Ready-to-Use Batch 1 Templates (`ServerStorage.BlenderModels`)
These 12 normalized (`1:1` stud scale, `batch1_atlas` `rbxassetid://81957153129058`) Blender templates are already built, verified, and sitting in `ServerStorage.BlenderModels`:
- **Exterior / Forecourt:**
  - `GasCanopy` (`28.40 x 15.05 x 16.40` studs, NiteOwl 24/7 Fuel fascia)
  - `GasPump` (`3.54 x 2.08 x 6.55`, `$2.49 / GAL` retro pump + hose/bollards)
  - `WallPackLight` (`1.84 x 1.14 x 1.44`, add a `PointLight`/`SpotLight` inside lens)
  - `ACUnit` (`4.96 x 3.50 x 3.28`, top fan + grille, mount beside alley/back exterior wall)
  - `PineTree_A` (`10.20 x 18.40 x 10.30`), `PineTree_B` (`10.92 x 22.36 x 12.06`), `PineTree_C` (`8.77 x 16.20 x 8.69`)
- **Back Wing / Maze / Security:**
  - `TallShelf` (`10.08 x 7.80 x 2.90`, tall convenience gondola blocking cross-aisle sightlines)
  - `CoolerRack` (`7.60 x 8.40 x 1.86`, double frosted cold beverage cooler)
  - `StoragePallet` (`4.10 x 4.70 x 4.14`, wooden pallet + stacked `NITEOWL STOCK` cartons)
- **Articulated Door & Breaker Composites** (hinge/shaft pivots sit at local `(0,0,0)` on child `MeshPart`s; move/rotate via `:PivotTo(...)`!):
  - `MetalBackDoor`: `Frame` + `Leaf` (`5.10 x 8.55 x 1.24`, exterior `-Z` shows `STAFF ONLY / KEEP DOOR LOCKED`, interior `+Z` shows `PUSH BAR TO EXIT`).
  - `FuseBox`: `Body` + hinged `Door` (`MAIN BREAKER 240V`) + right-side `Lever` (ready for Batch 3 power-outage interaction; mount cleanly on the exterior alley brick wall under a `WallPackLight`).

*(Remember: Blender `(x, y, z)` maps to Roblox `(-x, z, y)`, front faces `-Z`.)*

## 4. What Batch 2 Must Build (`Workspace.Map` + Coord Sync)
Rebuild `Workspace.Map` from the cramped `60 x 44` single box into a claustrophobic **Store 2.0** (`~140 x 130` footprint total, zero empty dead filler):
1. **Front Yard & Gas Forecourt (`Z ~ +22..+78`):**
   - Keep a **clear center sightline/walkway (`X = -4..+4`)** from the highway fog through `GasCanopy` to `FrontDoor` so `3:33` (`Monster333`) and customers approach cleanly without bumping pump islands.
   - Place `GasCanopy` + `GasPump` islands cleanly on concrete curbs, painted parking stall lines, `Car`, flickering `StreetLamp`, highway edge strip, and wrap the outer yard perimeter in staggered `PineTree_A/B/C` + `Atmosphere` fog so no void/skybox cliff is visible.
2. **Main Sales Floor:**
   - Replace/mix low aisles with `TallShelf` endcaps & tall gondolas to break cross-aisle sightlines (`players must walk down aisles or use CCTV to spot regulars`).
   - Dim/flickering **`Aisle 4` nook** with no dead-end traps.
   - Left wall (`CoolerRack` + existing `Fridge`s) — **keep all doors cleanly unblocked** (`min >= 4 studs clearance`!).
   - Register counter, phone, trash can, front glass + `FrontDoor` + `DoorLatch` + `DoorChime` preserved/re-aligned.
3. **Winding Back Wing:**
   - L-shaped dim employee hallway behind the `STAFF ONLY` door -> **Storage Maze** (`StoragePallet` / `StorageRack` / `Boxes`, relocate `TaskSpots.StockPile` deeper inside!) -> **Walk-In Cooler** area behind `CoolerRack` -> cramped single-stall **Restroom** (`Toilet`, `Sink`, `MopBucket`).
   - Place `CCTVMonitor` desk safely inside the back-office alcove.
4. **Walled Dumpster Alley & Side Loop:**
   - Hinged `MetalBackDoor` connecting the back hall to a dark fenced/walled loading alley lit by `WallPackLight`.
   - Relocate existing `Dumpster` + `TaskSpots.Dumpster` cleanly into the alley.
   - Mount exterior `FuseBox` (`ServerStorage.BlenderModels.FuseBox`) on the exterior alley brick wall + `ACUnit` outside nearby.
   - Add an interactive open/close hinged door script/prompt on `MetalBackDoor.Leaf` (or prepare its `ProximityPrompt` cleanly) **AND ensure a solo-safe return route** (never trap a player outside with a one-way locked door; unlockable/pullable from both sides + side walkway loop back toward front lot or alley gate).
5. **CCTV Expansion (4 -> 6 Cameras):**
   - Preserve existing 4 `SecurityCam` models (`Front Door`, `Register`, `Aisle 4`, `Back Storage` — repositioned for the new layout) and add 2 more tagged `SecurityCam` (`CamIndex = 5` `Gas Canopy`, `CamIndex = 6` `Dumpster Alley`).
   - Ensure `StarterGui.HUD.ShiftClient` lets PC (`1–6` keys) and mobile players view all 6 cameras (no 4-cam hardcoded cap).
6. **Synchronize All Hardcoded Script Coordinates (Do Not Skip!):**
   Inspect live scripts via `execute_luau` first, then update every hardcoded coordinate reference to match the new Store 2.0 geometry (current baseline: `Floor` `60x44` at `(0,0.1,0)`, `FrontDoor` at `(0,4,22)`, `SpawnLocation` at `(-21,0.3,18)`):
   - `ServerScriptService.Systems.Customers`: `inBackRoom(pos)` (currently `X=-30.5..-4, Z=-34.5..-22.2`), customer spawn/exit (`Z=40..44`), doorway threshold (`Z=26 -> 18`), register queue slots (`(-21, 3, 10.4 - 3.2*(i-1))`), aisle shopping waypoints `ax` (avoid `TallShelf` colliders!), `3:33` (`Monster333`) spawn `(0, 1.01, 44)` & lunge `Z=24.4 -> 17.5`.
   - `ServerScriptService.Systems.Aisle4`: `X=22.25`, `SAMPLES`, `STAGES` (`-13, -6, 1`), and `Workspace.Map.Zones.Aisle4Zone`.
   - `ServerScriptService.Systems.Tasks`: `SPILL_SPOTS` and `Workspace.Map.Detail.TaskSpots` (`RestockSpot*`, `StockPile` currently `(-8,1.3,-31)`, `Dumpster` currently `(-36,2.4,10)`, `TrashCan`).
   - `ServerScriptService.Systems.AntiCheat`: verify `MAX_HEIGHT` (`30`) and keep walkable floors flat around `Y = 0.1..0.3`.
   - `Workspace.Map.SpawnLocation`: inside safe starting counter/store floor area.

## 5. Mandatory Batch 2 Verification Gate
Do **not** stop until all checks pass:
1. Run Edit-mode `screen_capture` across: (a) aerial overview of Store 2.0 + treeline + gas lot, (b) main sales floor + register + Aisle 4, (c) winding back wing + storage maze + cooler/restroom, (d) dumpster alley + `MetalBackDoor` + `FuseBox` + `ACUnit`, and (e) **all 6 CCTV views** (or live playtest `screen_capture` switching `1–6` to confirm zero wall clipping).
2. Run a live `start_stop_play` playtest check walking through every doorway (`FrontDoor`, back office, restroom, `MetalBackDoor`, side alley loop) + checking `get_console_output` -> **0 script errors**.
3. Call `save_place` to save the new Team Create version.
4. Update `Notes/project-status.md` cleanly with the new Studio save version, updated map coordinates, and anything open before Batch 3 (`Systems.Breaker` + Tree-Line Stalker + Exterior Errands).
5. Keep your final reply concise with clickable workspace links and exact screenshot/test results.
