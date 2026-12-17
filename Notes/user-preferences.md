---
name: user-preferences
description: "How the user wants work done on this project (tokens, autonomy, visuals, layout, monsters, hiding)"
metadata:
  type: feedback
  modified: 2026-11-15T18:50:00+07:00
---

- Use as few tokens as possible (said 2026-11-13): short replies, no long reports or tables unless asked.
- Decide design questions yourself and proceed; do not ask for approval on each revision (said 2026-11-12).
- Visual quality matters most to them. NPCs must be Roblox avatar characters (Blender NPCs were rejected 2026-11-13); Regulars must look truly scary, researched from well-rated references first. Other models and textures are hand-built in Blender (including high-detail architectural props like `Counter_V2` & `Register_V2`), never Roblox-generated (rule is in CLAUDE.md).
- Store layout & grounding (reinforced 2026-11-15): place shelves realistically like a real store with distinct non-repetitive departments (never chaotic clutter or floating boxes, never blocking the Checkout/Register lane), orient open broken Aisle 4 shelves visibly into the aisle, keep Customer NPCs steering cleanly around shelves, and align Trash props inside `TrashCan`.
- Player movement, camera & stealth feel (added 2026-11-15): first-person realism camera breathing/head-bob/strafe bank for idle/walk/run/crouch + `[C]` crouch toggle with R15 pose, dust/vignette VFX, `SFX_V5` steps, and meaningful crouch stealth LOS/detection reduction behind counters/shelves.
- Monsters & Horror Animation/Audio (reinforced 2026-11-15): keep monsters huge and imposing (`10.60` studs tall — never shrink monsters to solve doorway clipping; solve with headroom/ducking & paths instead), keep feet flush on floor surfaces, smooth out Walk/Run gait transitions, and use organic horror screams rather than synthetic/cybernetic effects.
- Hiding balance (reinforced 2026-11-15): Lockers/Barrels must punish camping via finite oxygen (`~16s` max stay -> noisy forced ejection + cooldown) and close-range cursor-slide door struggles.
- Use ElevenLabs for voices and sounds; use ArtCraft or a better connector for logo, icons, thumbnails.

**Why:** they hit usage limits repeatedly and rejected generated visuals, shrunken monsters, blocked register/doorways, floating props, and no-risk locker camping.
**How to apply:** act cleanly, verify live in Studio playtest + screenshots, report concisely. See [[project-status]].
