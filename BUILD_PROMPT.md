# Prompt to paste into the Fable 5.2 session

Open a new Claude Code session with the working folder set to
`C:\Users\Rishaad Aulia\Documents\SurviveTheNightShift`, select Fable 5.2, keep the place open in Roblox Studio, then paste everything below the line.

---

You are building my Roblox game **Survive the Night Shift** in Roblox Studio through the connected Roblox Studio MCP. Read `CLAUDE.md` in this folder first — it has the complete design (story, maps, the 5 Regulars, rules, tasks, tools, ranks, monetization, UI, sounds), the tools available, what's already configured, and the working rules. Follow it exactly; don't redesign anything without asking me.

**Start with Week 1 of the build plan:**
1. Call `list_roblox_studios` and confirm the place "SURVIVE THE NIGHT SHIFT" is open in Edit mode.
2. Inspect what's already in the place (Workspace, Lighting) before changing anything.
3. Build **Map 1 — Roadside Store**: one room with the register counter, 4 aisles of stocked shelves, a drinks fridge, a bathroom, a back room with the CCTV monitor, the front glass door, the forbidden Aisle 4 with its broken light, and a dark parking lot with one flickering streetlight. Use parts, Studio's generators and Creator Store assets; keep it light for mobile. Signs and price tags as SurfaceGui text.
4. Build the **night system**: a server clock running 11:00 PM → 6:00 AM in ~7 real minutes, night counter 1–5, and lighting states in code (normal night, blackout, 3:33 AM, 6 AM sunrise) that the clock switches between. Fluorescent lights tagged `Light` so one script can flicker them.
5. Set up the **camera**: LockFirstPerson during a night (this place is the Shift place; the Break Room lobby is a separate place built in Week 5, so no lobby camera yet); simple first-person arms holding the flashlight; a basic flashlight tool.
6. A minimal HUD: clock (top center) and night number.
7. Playtest with `start_stop_play`, read `get_console_output`, fix errors, take a `screen_capture` of the store, then `save_place`.

"Weeks" in the build plan are steps, not calendar weeks — go as fast as you can. To save tokens: take few screenshots, don't re-read files you already read, and at the end of each step write a short `## Progress` section in `CLAUDE.md` (what is built, what is next, known bugs) so a fresh session can continue from it.

When Week 1 works, show me screenshots and a short summary of what you built and what isn't done, then wait for my OK before starting Week 2. Ask me before uploading any asset to Roblox or changing game settings.
