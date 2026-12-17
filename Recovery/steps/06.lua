local function put(parent, class, name, src)
	local s = parent:FindFirstChild(name) or Instance.new(class)
	s.Name = name s.Source = src s.Parent = parent
end
local Systems = game.ServerScriptService.Systems

put(Systems, "ModuleScript", "Guard", [==[
-- Server-side checks every player action must pass. Never trust what a client sends.
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage")

local Guard = {}
local last = {}

-- the player's root part, only if they are alive and still in the night
function Guard.root(player)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if hum and hum.Health > 0 and not player:GetAttribute("Caught") then
		return char:FindFirstChild("HumanoidRootPart")
	end
	return nil
end

function Guard.near(player, pos, dist)
	local root = Guard.root(player)
	return root ~= nil and (root.Position - pos).Magnitude <= dist
end

-- false if the same player repeats the same action faster than `interval` seconds
function Guard.rate(player, key, interval)
	local t = last[player]
	if not t then
		t = {}
		last[player] = t
	end
	local now = os.clock()
	if t[key] and now - t[key] < interval then
		return false
	end
	t[key] = now
	return true
end

-- the standard gate for an interaction: night is running, player is alive and close, and not spamming
function Guard.ok(player, key, pos, dist)
	return RS:GetAttribute("Phase") == "Night" and Guard.near(player, pos, dist) and Guard.rate(player, key, 0.2)
end

-- true only for a whole number inside [lo, hi]; rejects strings, NaN, fractions, tables
function Guard.int(v, lo, hi)
	return typeof(v) == "number" and v == v and v % 1 == 0 and v >= lo and v <= hi
end

Players.PlayerRemoving:Connect(function(player)
	last[player] = nil
end)

assert(Guard.int(2, 1, 3) and not Guard.int(2.5, 1, 3) and not Guard.int("2", 1, 3) and not Guard.int(0 / 0, 1, 3) and not Guard.int(4, 1, 3))

return Guard
]==])

put(Systems, "ModuleScript", "Shift", [==[
-- Team-wide shift state helpers: mistakes and on-screen lines.
local RS = game:GetService("ReplicatedStorage")
local Subtitle = RS.Remotes.Subtitle

local Shift = {}

function Shift.say(text, seconds, player)
	if player then
		if player.Parent then
			Subtitle:FireClient(player, text, seconds)
		end
	else
		Subtitle:FireAllClients(text, seconds)
	end
end

function Shift.mistake(reason)
	RS:SetAttribute("Mistakes", (RS:GetAttribute("Mistakes") or 0) + 1)
	Shift.say("Mistake: " .. reason, 4)
end

return Shift
]==])

put(Systems, "ModuleScript", "TaskList", [==[
-- The night's task list. Replicated to clients as StringValues in ReplicatedStorage.Tasks (read-only for them).
local RS = game:GetService("ReplicatedStorage")

local folder = RS:FindFirstChild("Tasks") or Instance.new("Folder")
folder.Name = "Tasks"
folder.Parent = RS

local TaskList = {}
local tasks = {}

local function render(t)
	t.value.Value = t.need > 1 and string.format("%s (%d/%d)", t.label, t.have, t.need) or t.label
	t.value:SetAttribute("Done", t.have >= t.need)
end

function TaskList.remove(id)
	local t = tasks[id]
	if t then
		t.value:Destroy()
		tasks[id] = nil
	end
end

function TaskList.add(id, label, need)
	TaskList.remove(id)
	local value = Instance.new("StringValue")
	value.Name = id
	local t = { label = label, need = need or 1, have = 0, value = value }
	tasks[id] = t
	render(t)
	value.Parent = folder
end

function TaskList.progress(id)
	local t = tasks[id]
	if t and t.have < t.need then
		t.have += 1
		render(t)
	end
end

function TaskList.isDone(id)
	local t = tasks[id]
	return t == nil or t.have >= t.need
end

function TaskList.unfinished()
	local out = {}
	for _, t in tasks do
		if t.have < t.need then
			table.insert(out, t.label)
		end
	end
	return out
end

function TaskList.clear()
	for id in tasks do
		TaskList.remove(id)
	end
end

return TaskList
]==])

put(Systems, "Script", "AntiCheat", [==[
-- Movement sanity check. The client owns its own character physics, so the server verifies it:
-- anyone moving faster than their WalkSpeed allows (speed hack / teleport) or far above the map (fly) is put back.
-- Server code that legitimately teleports a player must set attribute MoveGrace = os.clock() + seconds first.
local Players = game:GetService("Players")

local STEP = 0.5
local MAX_HEIGHT = 30 -- nothing a player can stand on is higher than the roof
local lastPos = {}

Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function()
		lastPos[player] = nil
	end)
end)
Players.PlayerRemoving:Connect(function(player)
	lastPos[player] = nil
end)

while true do
	local dt = task.wait(STEP)
	for _, player in Players:GetPlayers() do
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart")
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		if root and hum and hum.Health > 0 then
			local pos = root.Position
			local prev = lastPos[player]
			if prev and (player:GetAttribute("MoveGrace") or 0) < os.clock() then
				local moved = Vector3.new(pos.X - prev.X, 0, pos.Z - prev.Z).Magnitude
				if moved > hum.WalkSpeed * dt * 1.5 + 4 or pos.Y > MAX_HEIGHT then
					root.AssemblyLinearVelocity = Vector3.zero
					root.CFrame = root.CFrame.Rotation + prev
					pos = prev
				end
			end
			lastPos[player] = pos
		else
			lastPos[player] = nil
		end
	end
end
]==])

put(Systems, "Script", "Tasks", [==[
-- Worker tasks: restock shelves, mop spills, take out trash, check CCTV. Scales with player count.
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")
local Players = game:GetService("Players")
local Guard = require(script.Parent.Guard)
local Shift = require(script.Parent.Shift)
local TaskList = require(script.Parent.TaskList)

local REACH = 13
local SPILL_SPOTS = { Vector3.new(-4, 0, -2), Vector3.new(4, 0, -9), Vector3.new(12, 0, 2), Vector3.new(-14, 0, 4), Vector3.new(10, 0, 12), Vector3.new(-12, 0, -12), Vector3.new(4, 0, 3) }

local function makePrompt(part, action, hold)
	local p = Instance.new("ProximityPrompt")
	p.ActionText = action
	p.HoldDuration = hold or 0
	p.MaxActivationDistance = 9
	p.RequiresLineOfSight = false
	p.Enabled = false
	p.Parent = part
	return p
end

local function setCarry(player, kind)
	local char = player.Character
	local old = char and char:FindFirstChild("Carry")
	if old then
		old:Destroy()
	end
	player:SetAttribute("Carrying", kind)
	local root = kind and char and char:FindFirstChild("HumanoidRootPart")
	if root then
		local p = Instance.new("Part")
		p.Name = "Carry"
		p.Size = kind == "Box" and Vector3.new(1.6, 1.3, 1.6) or Vector3.new(1.3, 1.5, 1.3)
		p.Color = kind == "Box" and Color3.fromRGB(150, 115, 75) or Color3.fromRGB(15, 15, 15)
		p.Material = kind == "Box" and Enum.Material.Cardboard or Enum.Material.Fabric
		p.CanCollide, p.CanQuery, p.Massless = false, false, true
		local w = Instance.new("Weld")
		w.Part0, w.Part1, w.C0 = root, p, CFrame.new(0, -0.3, -1.7)
		w.Parent = p
		p.Parent = char
	end
end

-- restock
local spots = {}
for _, spot in CS:GetTagged("RestockSpot") do
	local entry = { part = spot, stock = spot.Stock, prompt = makePrompt(spot, "Restock"), empty = false }
	table.insert(spots, entry)
	entry.prompt.Triggered:Connect(function(player)
		if not entry.empty or not Guard.ok(player, "task", spot.Position, REACH) then
			return
		end
		if player:GetAttribute("Carrying") ~= "Box" then
			Shift.say("You need a stock box from the back room.", 3, player)
			return
		end
		entry.empty = false
		entry.stock.Transparency = 0
		entry.prompt.Enabled = false
		setCarry(player, nil)
		TaskList.progress("restock")
	end)
end

local pile = CS:GetTagged("StockPile")[1]
local pilePrompt = makePrompt(pile, "Pick up box")
pilePrompt.Triggered:Connect(function(player)
	if Guard.ok(player, "task", pile.Position, REACH) and not player:GetAttribute("Carrying") and not TaskList.isDone("restock") then
		setCarry(player, "Box")
	end
end)

-- trash
local can = CS:GetTagged("TrashCan")[1]
local dumpster = CS:GetTagged("Dumpster")[1]
local canPrompt = makePrompt(can, "Take trash")
local dumpPrompt = makePrompt(dumpster, "Dump trash")
canPrompt.Triggered:Connect(function(player)
	if Guard.ok(player, "task", can.Position, REACH) and not player:GetAttribute("Carrying") then
		canPrompt.Enabled = false
		can.TrashBag.Transparency = 1
		setCarry(player, "Trash")
	end
end)
dumpPrompt.Triggered:Connect(function(player)
	if Guard.ok(player, "task", dumpster.Position, REACH) and player:GetAttribute("Carrying") == "Trash" then
		setCarry(player, nil)
		dumpPrompt.Enabled = false
		TaskList.progress("trash")
	end
end)

-- a player who leaves or dies holding the trash puts it back in the can
local function dropTrash(player)
	if player:GetAttribute("Carrying") == "Trash" and not TaskList.isDone("trash") then
		canPrompt.Enabled = true
		can.TrashBag.Transparency = 0
	end
	player:SetAttribute("Carrying", nil)
end
Players.PlayerRemoving:Connect(dropTrash)
local function watch(player)
	player.CharacterRemoving:Connect(function()
		dropTrash(player)
	end)
end
Players.PlayerAdded:Connect(watch)
for _, player in Players:GetPlayers() do
	watch(player)
end

-- CCTV
local cctv = CS:GetTagged("CCTV")[1]
local cctvPrompt = makePrompt(cctv, "Check cameras", 2)
cctvPrompt.Triggered:Connect(function(player)
	if Guard.ok(player, "task", cctv.Position, REACH) then
		cctvPrompt.Enabled = false
		TaskList.progress("cctv")
	end
end)

-- spills
local spillFolder = Instance.new("Folder")
spillFolder.Name = "Spills"
spillFolder.Parent = workspace
local spillPlan = {}

local function spawnSpill(pos)
	local s = Instance.new("Part")
	s.Name = "Spill"
	s.Shape = Enum.PartType.Cylinder
	s.Size = Vector3.new(0.08, 4.5, 4.5)
	s.CFrame = CFrame.new(pos.X, 0.25, pos.Z) * CFrame.Angles(0, 0, math.pi / 2)
	s.Color = Color3.fromRGB(45, 65, 55)
	s.Material = Enum.Material.Glass
	s.Transparency = 0.25
	s.Reflectance = 0.25
	s.Anchored, s.CanCollide = true, false
	s:AddTag("Spill")
	local prompt = makePrompt(s, "Mop up", 3)
	prompt.Enabled = true
	prompt.Triggered:Connect(function(player)
		if s.Parent and Guard.ok(player, "task", s.Position, REACH) then
			s:Destroy()
			TaskList.progress("spills")
		end
	end)
	s.Parent = spillFolder
end

local function startNight()
	local n = math.max(1, #Players:GetPlayers())
	RS:SetAttribute("Mistakes", 0)
	TaskList.clear()
	spillFolder:ClearAllChildren()
	for _, player in Players:GetPlayers() do
		setCarry(player, nil)
	end

	local restock = math.min(#spots, 1 + n)
	local order = table.clone(spots)
	for i = #order, 2, -1 do
		local j = math.random(i)
		order[i], order[j] = order[j], order[i]
	end
	for i, entry in order do
		entry.empty = i <= restock
		entry.stock.Transparency = entry.empty and 1 or 0
		entry.prompt.Enabled = entry.empty
	end
	TaskList.add("restock", "Restock shelves", restock)
	pilePrompt.Enabled = true

	local spills = math.min(#SPILL_SPOTS, 1 + n)
	spillPlan = {}
	local used = {}
	while #spillPlan < spills do
		local i = math.random(#SPILL_SPOTS)
		if not used[i] then
			used[i] = true
			table.insert(spillPlan, { at = math.random(15, 330), pos = SPILL_SPOTS[i] })
		end
	end
	TaskList.add("spills", "Mop spills", spills)

	can.TrashBag.Transparency = 0
	canPrompt.Enabled = true
	dumpPrompt.Enabled = true
	TaskList.add("trash", "Take out the trash")
	cctvPrompt.Enabled = true
	TaskList.add("cctv", "Check the cameras")
end

local function endNight()
	for _, label in TaskList.unfinished() do
		Shift.mistake("Unfinished task: " .. label)
	end
	for _, entry in spots do
		entry.prompt.Enabled = false
	end
	pilePrompt.Enabled, canPrompt.Enabled, dumpPrompt.Enabled, cctvPrompt.Enabled = false, false, false, false
	spillFolder:ClearAllChildren()
	spillPlan = {}
end

RS:GetAttributeChangedSignal("GameMinutes"):Connect(function()
	local m = RS:GetAttribute("GameMinutes")
	for i = #spillPlan, 1, -1 do
		if m >= spillPlan[i].at then
			spawnSpill(spillPlan[i].pos)
			table.remove(spillPlan, i)
		end
	end
end)

local function onPhase()
	local phase = RS:GetAttribute("Phase")
	if phase == "Night" then
		startNight()
	elseif phase == "Dawn" then
		endNight()
	end
end
RS:GetAttributeChangedSignal("Phase"):Connect(onPhase)
onPhase()
]==])
return "ok"