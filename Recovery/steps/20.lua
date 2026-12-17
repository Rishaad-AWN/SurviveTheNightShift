local function put(parent, class, name, src)
	local s = parent:FindFirstChild(name) or Instance.new(class)
	s.Name = name s.Source = src s.Parent = parent
end
local Systems = game.ServerScriptService.Systems

put(Systems, "ModuleScript", "Shift", [==[
-- Team-wide shift state helpers: mistakes, on-screen lines, and catching a player.
local RS = game:GetService("ReplicatedStorage")
local Remotes = RS.Remotes

local Shift = {}

function Shift.say(text, seconds, player)
	if player then
		if player.Parent then
			Remotes.Subtitle:FireClient(player, text, seconds)
		end
	else
		Remotes.Subtitle:FireAllClients(text, seconds)
	end
end

function Shift.mistake(reason)
	RS:SetAttribute("Mistakes", (RS:GetAttribute("Mistakes") or 0) + 1)
	Shift.say("Mistake: " .. reason, 4)
end

-- The player is out for the rest of the night. NightClock brings them back when the next night starts.
function Shift.catch(player, reason)
	if not player.Parent or player:GetAttribute("Caught") or RS:GetAttribute("Phase") ~= "Night" then
		return
	end
	player:SetAttribute("Caught", true)
	Remotes.Caught:FireClient(player, reason)
	task.delay(1.2, function()
		local char = player.Character
		if char and player:GetAttribute("Caught") then
			char:Destroy()
		end
	end)
end

return Shift
]==])

put(Systems, "ModuleScript", "Look", [==[
-- Where a player is looking. Yaw comes from the character (server-known); the client only supplies camera pitch.
-- A cheater can lie about pitch, but that only lets them dodge a stare check on their own screen, nothing more.
local RS = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Guard = require(script.Parent.Guard)

local Look = {}
local pitch = {}

RS.Remotes.Look.OnServerEvent:Connect(function(player, p)
	if typeof(p) == "number" and p == p then
		pitch[player] = math.clamp(p, -1.55, 1.55)
	end
end)
Players.PlayerRemoving:Connect(function(player)
	pitch[player] = nil
end)

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { workspace:WaitForChild("Map") }
params.RespectCanCollide = true

function Look.ray(player)
	local root = Guard.root(player)
	if not root then
		return nil
	end
	local head = player.Character:FindFirstChild("Head")
	local origin = head and head.Position or root.Position + Vector3.new(0, 1.5, 0)
	local f = root.CFrame.LookVector
	local flat = Vector3.new(f.X, 0, f.Z)
	if flat.Magnitude < 0.01 then
		return nil
	end
	local p = pitch[player] or 0
	return origin, flat.Unit * math.cos(p) + Vector3.yAxis * math.sin(p)
end

-- true if the player is looking at `target` (within maxDeg of their view centre), close enough, with nothing in the way
function Look.at(player, target, maxDist, maxDeg)
	local origin, dir = Look.ray(player)
	if not origin then
		return false
	end
	local to = target - origin
	local dist = to.Magnitude
	if dist > maxDist or dist < 0.5 then
		return false
	end
	if math.deg(math.acos(math.clamp(dir:Dot(to.Unit), -1, 1))) > maxDeg then
		return false
	end
	return workspace:Raycast(origin, to, params) == nil
end

return Look
]==])

put(Systems, "Script", "NightClock", [==[
-- Runs the night clock and the win/fail flow. Publishes Night / GameMinutes / Phase as ReplicatedStorage attributes.
-- Phases: Waiting -> Night -> Dawn (won, next night) or Failed (everyone caught, same night again).
local RS = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local Config = require(RS.Shared.Config)
local Shift = require(script.Parent.Shift)

local FAIL_SECONDS = 6

local function setMinutes(m)
	RS:SetAttribute("GameMinutes", m)
	Lighting.ClockTime = (Config.START_HOUR + m / 60) % 24
end

-- caught players come back at the start of every night
local function reviveAll()
	for _, player in Players:GetPlayers() do
		if player:GetAttribute("Caught") then
			player:SetAttribute("Caught", nil)
			task.spawn(pcall, player.LoadCharacter, player)
		end
	end
end

local function allCaught()
	local list = Players:GetPlayers()
	if #list == 0 then
		return false
	end
	for _, player in list do
		if not player:GetAttribute("Caught") then
			return false
		end
	end
	return true
end

RS:SetAttribute("Night", 1)
RS:SetAttribute("Phase", "Waiting")
setMinutes(0)

if #Players:GetPlayers() == 0 then
	Players.PlayerAdded:Wait()
end

while true do
	reviveAll()
	setMinutes(0)
	RS:SetAttribute("Phase", "Night")
	local elapsed, failed = 0, false
	while elapsed < Config.NIGHT_SECONDS do
		local dt = task.wait(1)
		if allCaught() then
			failed = true
			break
		end
		-- ClockSpeed: Studio-only debug attribute to fast-forward a night
		local speed = RunService:IsStudio() and RS:GetAttribute("ClockSpeed") or 1
		elapsed = math.min(Config.NIGHT_SECONDS, elapsed + dt * speed)
		setMinutes(math.floor(elapsed / Config.NIGHT_SECONDS * Config.GAME_MINUTES))
	end
	if failed then
		RS:SetAttribute("Phase", "Failed")
		Shift.say("Everyone was caught. Night " .. RS:GetAttribute("Night") .. " starts over.", FAIL_SECONDS)
		task.wait(FAIL_SECONDS)
	else
		RS:SetAttribute("Phase", "Dawn")
		Shift.say("6:00 AM. You survived Night " .. RS:GetAttribute("Night") .. ".", 5)
		task.wait(Config.DAWN_SECONDS)
		-- shortcut: loops back to Night 1 after Night 5, replace when the shift-complete screen lands in Week 4
		RS:SetAttribute("Night", RS:GetAttribute("Night") % Config.NIGHTS + 1)
	end
end
]==])

put(Systems, "Script", "Aisle4", [==[
-- Rule 2: never look into Aisle 4 after midnight. Each 3-second look makes the thing step closer; the third catches the looker.
local RS = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Config = require(RS.Shared.Config)
local Shift = require(script.Parent.Shift)
local Look = require(script.Parent.Look)

local X = 22.25
local SAMPLES = { Vector3.new(X, 4, -11), Vector3.new(X, 4, -4), Vector3.new(X, 4, 3) }
local STAGES = { -13, -6, 1 } -- z of the thing after 0, 1, 2 strikes
local LOOK_SECONDS = 3
local STEP = 0.25

-- the thing: a tall black silhouette with two dim eyes
local thing = Instance.new("Model")
thing.Name = "Aisle4Thing"
local function piece(size, offset, color, material)
	local p = Instance.new("Part")
	p.Size, p.Color, p.Material = size, color or Color3.new(0, 0, 0), material or Enum.Material.SmoothPlastic
	p.Anchored, p.CanCollide, p.CanQuery, p.CastShadow = true, false, false, false
	p.CFrame = CFrame.new(offset)
	p.Parent = thing
	return p
end
local body = piece(Vector3.new(1.5, 5.2, 0.9), Vector3.new(0, 2.8, 0))
piece(Vector3.new(1, 1.2, 1), Vector3.new(0, 6, 0))
piece(Vector3.new(0.45, 4.6, 0.45), Vector3.new(-1.05, 3, 0))
piece(Vector3.new(0.45, 4.6, 0.45), Vector3.new(1.05, 3, 0))
piece(Vector3.new(0.1, 0.1, 0.05), Vector3.new(-0.2, 6.1, 0.52), Color3.fromRGB(200, 200, 190), Enum.Material.Neon)
piece(Vector3.new(0.1, 0.1, 0.05), Vector3.new(0.2, 6.1, 0.52), Color3.fromRGB(200, 200, 190), Enum.Material.Neon)
thing.PrimaryPart = body

local strikes = 0
local looked = {}
local cooldown = {}

local function place()
	thing:PivotTo(CFrame.new(X, 2.8, STAGES[strikes + 1]))
end

local function reset()
	strikes = 0
	looked, cooldown = {}, {}
	thing.Parent = nil
end
RS:GetAttributeChangedSignal("Phase"):Connect(reset)

while true do
	task.wait(STEP)
	if RS:GetAttribute("Phase") == "Night" and (RS:GetAttribute("GameMinutes") or 0) >= Config.MIDNIGHT_MINUTE then
		if not thing.Parent then
			place()
			thing.Parent = workspace
		end
		for _, player in Players:GetPlayers() do
			local seeing = false
			if (cooldown[player] or 0) < os.clock() then
				for _, point in SAMPLES do
					if Look.at(player, point, 60, 16) then
						seeing = true
						break
					end
				end
			end
			looked[player] = seeing and (looked[player] or 0) + STEP or nil
			if (looked[player] or 0) >= LOOK_SECONDS then
				looked[player] = nil
				cooldown[player] = os.clock() + 6
				strikes += 1
				if strikes >= #STAGES then
					Shift.catch(player, "You kept looking into Aisle 4.")
					strikes = 0
				else
					Shift.say("Something in Aisle 4 moved closer.", 3, player)
				end
				place()
			end
		end
	end
end
]==])
return "ok"