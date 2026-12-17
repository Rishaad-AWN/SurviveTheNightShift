local function put(parent, class, name, src)
	local s = parent:FindFirstChild(name) or Instance.new(class)
	s.Name = name s.Source = src s.Parent = parent
end
local RS, SSS = game.ReplicatedStorage, game.ServerScriptService
local SPS = game.StarterPlayer.StarterPlayerScripts

put(RS.Shared, "ModuleScript", "Config", [==[
return {
	NIGHTS = 5,
	NIGHT_SECONDS = 420, -- real seconds per night
	GAME_MINUTES = 420, -- 11 PM -> 6 AM
	START_HOUR = 23,
	MIDNIGHT_MINUTE = 60,
	DAWN_SECONDS = 10,
}
]==])

put(SSS.Systems, "Script", "NightClock", [==[
-- Runs the night clock. Publishes Night / GameMinutes / Phase as ReplicatedStorage attributes.
local RS = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local Config = require(RS.Shared.Config)

local function setMinutes(m)
	RS:SetAttribute("GameMinutes", m)
	Lighting.ClockTime = (Config.START_HOUR + m / 60) % 24
end

RS:SetAttribute("Night", 1)
RS:SetAttribute("Phase", "Waiting")
setMinutes(0)

if #Players:GetPlayers() == 0 then
	Players.PlayerAdded:Wait()
end

while true do
	setMinutes(0)
	RS:SetAttribute("Phase", "Night")
	local elapsed = 0
	while elapsed < Config.NIGHT_SECONDS do
		local dt = task.wait(1)
		-- ClockSpeed: Studio-only debug attribute to fast-forward a night
		local speed = RunService:IsStudio() and RS:GetAttribute("ClockSpeed") or 1
		elapsed = math.min(Config.NIGHT_SECONDS, elapsed + dt * speed)
		setMinutes(math.floor(elapsed / Config.NIGHT_SECONDS * Config.GAME_MINUTES))
	end
	RS:SetAttribute("Phase", "Dawn")
	task.wait(Config.DAWN_SECONDS)
	-- shortcut: loops back to Night 1 after Night 5, replace when the win/fail flow lands in Week 3
	RS:SetAttribute("Night", RS:GetAttribute("Night") % Config.NIGHTS + 1)
end
]==])

put(SSS.Systems, "Script", "LightStates", [==[
-- Lighting states for every part tagged "Light": Normal, Dim (after midnight), Blackout, Dawn.
-- Other systems force a state by setting ReplicatedStorage attribute LightOverride (e.g. "Blackout"); nil clears it.
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")
local Config = require(RS.Shared.Config)

local LEVEL = { Normal = 1, Dim = 0.6, Blackout = 0, Dawn = 1 }

local function apply(state)
	local level = LEVEL[state]
	for _, fixture in CS:GetTagged("Light") do
		local light = fixture:FindFirstChildWhichIsA("Light")
		if light and not fixture:GetAttribute("Independent") then
			local on = level > 0 and not fixture:GetAttribute("Broken")
			fixture.Material = on and Enum.Material.Neon or Enum.Material.SmoothPlastic
			light.Enabled = on
			light.Brightness = (fixture:GetAttribute("BaseBrightness") or 1) * level
		end
	end
end

local function refresh()
	local override = RS:GetAttribute("LightOverride")
	local state = LEVEL[override] and override
		or RS:GetAttribute("Phase") == "Dawn" and "Dawn"
		or (RS:GetAttribute("GameMinutes") or 0) >= Config.MIDNIGHT_MINUTE and "Dim"
		or "Normal"
	if state ~= RS:GetAttribute("LightState") then
		RS:SetAttribute("LightState", state)
		apply(state)
	end
end

for _, name in { "Phase", "GameMinutes", "LightOverride" } do
	RS:GetAttributeChangedSignal(name):Connect(refresh)
end
refresh()
]==])

put(SPS, "LocalScript", "LightFlicker", [==[
-- Flickers lights tagged "Light" with attribute Flicker. Client-side so it costs no network traffic.
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")

local function flicker(fixture)
	if not fixture:GetAttribute("Flicker") then
		return
	end
	local light = fixture:FindFirstChildWhichIsA("Light") or fixture:WaitForChild("PointLight", 5)
	if not light then
		return
	end
	local function allowed()
		return fixture:GetAttribute("Independent") or RS:GetAttribute("LightState") ~= "Blackout"
	end
	local function set(on)
		light.Enabled = on
		fixture.Material = on and Enum.Material.Neon or Enum.Material.SmoothPlastic
	end
	while fixture.Parent do
		task.wait(math.random(2, 8))
		for _ = 1, math.random(2, 5) do
			if allowed() then
				set(not light.Enabled)
			end
			task.wait(0.03 + math.random() * 0.15)
		end
		set(allowed())
	end
end

CS:GetInstanceAddedSignal("Light"):Connect(function(f)
	task.spawn(flicker, f)
end)
for _, f in CS:GetTagged("Light") do
	task.spawn(flicker, f)
end
]==])

put(SPS, "LocalScript", "FirstPerson", [==[
-- First person during a night (Night / Dawn phases), third person otherwise.
local RS = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local player = game:GetService("Players").LocalPlayer

local ARMS = { "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand" }
local firstPerson = false

local function update()
	local phase = RS:GetAttribute("Phase")
	firstPerson = phase == "Night" or phase == "Dawn"
	player.CameraMode = firstPerson and Enum.CameraMode.LockFirstPerson or Enum.CameraMode.Classic
end
RS:GetAttributeChangedSignal("Phase"):Connect(update)
update()

-- shortcut: shows the real avatar arms (seen when looking down or holding a tool), swap for a viewmodel if tools must sit in frame
RunService:BindToRenderStep("ShowArms", Enum.RenderPriority.Camera.Value + 1, function()
	local char = player.Character
	if not (firstPerson and char) then
		return
	end
	for _, name in ARMS do
		local part = char:FindFirstChild(name)
		if part then
			part.LocalTransparencyModifier = 0
		end
	end
end)
]==])

put(game.StarterGui.HUD, "LocalScript", "ClockClient", [==[
local RS = game:GetService("ReplicatedStorage")
local Config = require(RS:WaitForChild("Shared"):WaitForChild("Config"))
local label = script.Parent:WaitForChild("Clock")

local function update()
	local m = RS:GetAttribute("GameMinutes") or 0
	local h24 = (Config.START_HOUR + m // 60) % 24
	label.Text = string.format("%d:%02d %s  -  Night %d", (h24 - 1) % 12 + 1, m % 60, h24 < 12 and "AM" or "PM", RS:GetAttribute("Night") or 1)
end

RS:GetAttributeChangedSignal("GameMinutes"):Connect(update)
RS:GetAttributeChangedSignal("Night"):Connect(update)
update()
]==])
return "ok"