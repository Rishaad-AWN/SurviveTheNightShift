local function put(parent, class, name, src)
	local s = parent:FindFirstChild(name) or Instance.new(class)
	s.Name = name s.Source = src s.Parent = parent
end
local Systems = game.ServerScriptService.Systems

put(Systems, "Script", "Customers", [==[
-- NPC customers + the register. Everything is decided on the server; clients only send "I pressed this".
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")
local Players = game:GetService("Players")
local PhysicsService = game:GetService("PhysicsService")
local Config = require(RS.Shared.Config)
local Guard = require(script.Parent.Guard)
local Shift = require(script.Parent.Shift)
local Remotes = RS.Remotes

local PATIENCE = 75 -- seconds a customer waits at the register
local CHANGE_TIME = 20 -- seconds to pick the change
local WALK = "rbxassetid://507777826"
local IDLE = "rbxassetid://507766388"
local SKIN = { Color3.fromRGB(234, 184, 146), Color3.fromRGB(204, 142, 105), Color3.fromRGB(175, 148, 131), Color3.fromRGB(124, 92, 70), Color3.fromRGB(86, 66, 54) }
local CLOTH = { Color3.fromRGB(60, 70, 90), Color3.fromRGB(90, 60, 55), Color3.fromRGB(70, 85, 70), Color3.fromRGB(110, 105, 95), Color3.fromRGB(45, 45, 50), Color3.fromRGB(120, 95, 60) }
local REPLIES = { "Customer: Evening.", "Customer: Hey.", "Customer: Hi there.", "Customer: ...Hello." }

local function night()
	return RS:GetAttribute("Phase") == "Night"
end
local function flat(a, b)
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

-- collision groups: customers never block players or each other (no body-blocking grief)
PhysicsService:RegisterCollisionGroup("NPC")
PhysicsService:RegisterCollisionGroup("Players")
PhysicsService:CollisionGroupSetCollidable("NPC", "Players", false)
PhysicsService:CollisionGroupSetCollidable("NPC", "NPC", false)
local function setGroup(model, name)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CollisionGroup = name
		end
	end
end
local function onCharacter(char)
	setGroup(char, "Players")
	char.DescendantAdded:Connect(function(d)
		if d:IsA("BasePart") then
			d.CollisionGroup = "Players"
		end
	end)
end
local function onPlayer(player)
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		onCharacter(player.Character)
	end
end
Players.PlayerAdded:Connect(onPlayer)
for _, player in Players:GetPlayers() do
	onPlayer(player)
end

-- ===== register =====
local registerPart = CS:GetTagged("Register")[1]
local screen = registerPart.Screen.Total
local itemFolder = Instance.new("Folder")
itemFolder.Name = "RegisterItems"
itemFolder.Parent = workspace
local reg = { customer = nil, items = {}, scanned = 0, total = 0, pending = nil }

local regPrompt = Instance.new("ProximityPrompt")
regPrompt.ObjectText = "Register"
regPrompt.ActionText = "Scan item"
regPrompt.MaxActivationDistance = 9
regPrompt.RequiresLineOfSight = false
regPrompt.Enabled = false
regPrompt.Parent = registerPart

local beep = Instance.new("Sound")
beep.SoundId = "rbxasset://sounds/electronicpingshort.wav" -- shortcut: built-in beep, replace with the real register sound in Week 6
beep.Volume = 0.6
beep.Parent = registerPart

local function clearRegister()
	itemFolder:ClearAllChildren()
	local p = reg.pending
	if p and p.player.Parent then
		Remotes.ChangePrompt:FireClient(p.player)
	end
	reg.customer, reg.items, reg.scanned, reg.total, reg.pending = nil, {}, 0, 0, nil
	regPrompt.Enabled = false
	screen.Text = "$0"
end

local function beginRegister(c)
	clearRegister()
	reg.customer = c
	for i = 1, math.random(1, 4) do
		local part = Instance.new("Part")
		part.Name = "Item"
		part.Size = Vector3.new(0.7, 0.8, 0.7)
		part.Position = Vector3.new(-23.2 + i * 0.95, 3.8, 13)
		part.Color = CLOTH[math.random(#CLOTH)]
		part.Anchored, part.CanCollide = true, false
		part.Parent = itemFolder
		table.insert(reg.items, { part = part, price = math.random(1, 9) })
	end
	regPrompt.ActionText = "Scan item"
	regPrompt.Enabled = true
end

regPrompt.Triggered:Connect(function(player)
	if not Guard.ok(player, "register", registerPart.Position, 13) then
		return
	end
	if not reg.customer or reg.pending then
		return
	end
	if reg.scanned < #reg.items then
		reg.scanned += 1
		local item = reg.items[reg.scanned]
		item.part:Destroy()
		reg.total += item.price
		screen.Text = "$" .. reg.total
		beep:Play()
		if reg.scanned == #reg.items then
			regPrompt.ActionText = "Take payment"
		end
	else
		-- the server works out the change; the client only ever learns the three choices, never which is right
		local paid = (reg.total // 10 + 1) * 10
		local correct = paid - reg.total
		local options = { correct }
		local deltas = { -3, -2, -1, 1, 2, 3, 5 }
		while #options < 3 do
			local v = correct + deltas[math.random(#deltas)]
			if v > 0 and not table.find(options, v) then
				table.insert(options, v)
			end
		end
		for i = #options, 2, -1 do
			local j = math.random(i)
			options[i], options[j] = options[j], options[i]
		end
		reg.pending = { player = player, options = options, correct = correct, expires = os.clock() + CHANGE_TIME }
		regPrompt.Enabled = false
		Remotes.ChangePrompt:FireClient(player, reg.total, paid, options)
	end
end)

Remotes.PickChange.OnServerEvent:Connect(function(player, index)
	local p = reg.pending
	if not p or p.player ~= player or not Guard.int(index, 1, #p.options) then
		return
	end
	if not Guard.ok(player, "change", registerPart.Position, 16) then
		return
	end
	local c = reg.customer
	if p.options[index] ~= p.correct then
		Shift.mistake("Wrong change")
	else
		Shift.say("Customer: Thanks.", 2, player)
	end
	clearRegister()
	if c then
		c.state = "leave"
	end
end)

-- ===== customers =====
local folder = Instance.new("Folder")
folder.Name = "Customers"
folder.Parent = workspace
local queue = {}
local template

local function getTemplate()
	if template then
		return template
	end
	local ok, model = pcall(function()
		return Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if not ok then
		warn("Customer rig failed to build:", model)
		return nil
	end
	for _, d in model:GetChildren() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		end
	end
	local hum = model:FindFirstChildOfClass("Humanoid")
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	hum.WalkSpeed = 8
	setGroup(model, "NPC")
	template = model
	return model
end

-- shortcut: straight-line walking between hand-placed waypoints; a stuck NPC snaps to its target.
-- Switch to PathfindingService if a map layout stops being a simple grid.
local function walkTo(c, pos)
	local deadline = os.clock() + 25
	while c.model.Parent and flat(c.root.Position, pos) > 1.5 do
		if os.clock() > deadline then
			c.model:PivotTo(CFrame.new(pos.X, c.root.Position.Y, pos.Z))
			break
		end
		c.hum:MoveTo(pos)
		task.wait(0.3)
	end
end

local function lifecycle(c)
	local root = c.root
	walkTo(c, Vector3.new(0, 3, 26))
	walkTo(c, Vector3.new(0, 3, 18))

	local greet = Instance.new("ProximityPrompt")
	greet.ActionText = "Greet"
	greet.ObjectText = "Customer"
	greet.MaxActivationDistance = 10
	greet.RequiresLineOfSight = false
	greet.Parent = root
	greet.Triggered:Connect(function(player)
		if c.greeted or not Guard.ok(player, "greet", root.Position, 14) then
			return
		end
		c.greeted = true
		greet.Enabled = false
		Shift.say(REPLIES[math.random(#REPLIES)], 2.5, player)
	end)

	-- browse an aisle (1-3 only) or the fridge
	local via, at
	if math.random(4) == 1 then
		via, at = Vector3.new(-12.5, 3, 9), Vector3.new(-14, 3, -15.5)
	else
		local ax = ({ -4, 4, 12 })[math.random(3)]
		via, at = Vector3.new(ax, 3, 9), Vector3.new(ax, 3, math.random(-12, 4))
	end
	walkTo(c, via)
	if night() then
		walkTo(c, at)
		for _ = 1, math.random(8, 18) do
			if not night() then
				break
			end
			task.wait(0.5)
		end
		walkTo(c, via)
	end

	-- queue at the register
	if night() then
		c.state = "queue"
		table.insert(queue, c)
		while night() and c.state == "queue" and c.model.Parent do
			local i = table.find(queue, c)
			local slot = Vector3.new(-21, 3, 10.4 - 3.2 * (i - 1))
			if flat(root.Position, slot) > 1.5 then
				walkTo(c, slot)
				root.CFrame = CFrame.lookAt(root.Position, root.Position + Vector3.zAxis)
			end
			if i == 1 then
				if reg.customer ~= c then
					beginRegister(c)
					c.deadline = os.clock() + PATIENCE
				end
				local p = reg.pending
				if p and os.clock() > p.expires then
					reg.pending = nil
					if p.player.Parent then
						Remotes.ChangePrompt:FireClient(p.player)
					end
					regPrompt.Enabled = true
				end
				if not reg.pending and os.clock() > c.deadline then
					Shift.mistake("A customer left unserved")
					c.state = "leave"
				end
			end
			task.wait(0.3)
		end
		table.remove(queue, table.find(queue, c))
		if reg.customer == c then
			clearRegister()
		end
		walkTo(c, Vector3.new(-12.5, 3, 10))
	end

	greet:Destroy()
	if not c.greeted and night() then
		Shift.mistake("A customer was not greeted")
	end
	walkTo(c, Vector3.new(0, 3, 18))
	walkTo(c, Vector3.new(0, 3, 26))
	walkTo(c, Vector3.new(math.random(-8, 8), 3, 42))
	c.model:Destroy()
end

local function spawnCustomer()
	local tpl = getTemplate()
	if not tpl then
		return
	end
	local model = tpl:Clone()
	model.Name = "Customer"
	local colors = model:FindFirstChildOfClass("BodyColors") or Instance.new("BodyColors")
	local skin, shirt, pants = SKIN[math.random(#SKIN)], CLOTH[math.random(#CLOTH)], CLOTH[math.random(#CLOTH)]
	colors.HeadColor3, colors.LeftArmColor3, colors.RightArmColor3 = skin, skin, skin
	colors.TorsoColor3, colors.LeftLegColor3, colors.RightLegColor3 = shirt, pants, pants
	colors.Parent = model
	model:PivotTo(CFrame.new(math.random(-6, 6), 3.5, 40))
	model.Parent = folder

	local root = model.HumanoidRootPart
	root:SetNetworkOwner(nil) -- the server keeps physics ownership so no client can move or fling an NPC
	local hum = model:FindFirstChildOfClass("Humanoid")
	local animator = hum:FindFirstChildOfClass("Animator") or Instance.new("Animator")
	animator.Parent = hum
	local function track(id)
		local a = Instance.new("Animation")
		a.AnimationId = id
		return animator:LoadAnimation(a)
	end
	local walk, idle = track(WALK), track(IDLE)
	idle:Play()
	hum.Running:Connect(function(speed)
		if speed > 0.5 then
			if not walk.IsPlaying then
				walk:Play(0.2)
			end
		else
			walk:Stop(0.2)
		end
	end)

	task.spawn(lifecycle, { model = model, hum = hum, root = root, greeted = false, state = "enter" })
end

local nextSpawn = 0
RS:GetAttributeChangedSignal("Phase"):Connect(function()
	if night() then
		nextSpawn = os.clock() + 8
	end
end)

while true do
	task.wait(1)
	if night() and (RS:GetAttribute("GameMinutes") or 0) < Config.GAME_MINUTES - 40 then
		local n = math.max(1, #Players:GetPlayers())
		if #folder:GetChildren() < 1 + n and os.clock() >= nextSpawn then
			nextSpawn = os.clock() + math.random(25, 45) / (0.75 + 0.25 * n)
			spawnCustomer()
		end
	end
end
]==])

put(Systems, "Script", "Manager", [==[
-- The Manager's phone calls. Night 1 is the tutorial: three calls that explain the job.
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")
local Guard = require(script.Parent.Guard)
local Shift = require(script.Parent.Shift)
local TaskList = require(script.Parent.TaskList)

local RING_SECONDS = 30
local LINE_SECONDS = 4.5

-- `at` is game minutes after 11 PM
local NIGHT1 = {
	{ at = 2, lines = {
		"Manager: You made it. Good.",
		"Manager: Customers come in, you greet them. Every one. Walk up and say hello.",
		"Manager: Scan their items at the register, take the money, hand back the right change.",
		"Manager: The rules are on the wall by the counter. Read them.",
	} },
	{ at = 30, lines = {
		"Manager: Check your task list. Shelves, spills, trash, cameras.",
		"Manager: Boxes are in the back room. The dumpster is outside, around the side.",
		"Manager: Don't leave anything unfinished by six.",
	} },
	{ at = 55, lines = {
		"Manager: It's almost midnight.",
		"Manager: After midnight, do not look into Aisle 4. Whatever you hear.",
		"Manager: That's all. I'll call again.",
	} },
}

local function callsFor(nightNumber)
	if nightNumber == 1 then
		return NIGHT1
	end
	return { { at = math.random(40, 300), lines = { "Manager: Still there? Good.", "Manager: Keep following the rules. I'll know if you don't." } } }
end

local phone = CS:GetTagged("Phone")[1]
local prompt = Instance.new("ProximityPrompt")
prompt.ActionText = "Answer"
prompt.ObjectText = "Phone"
prompt.MaxActivationDistance = 9
prompt.RequiresLineOfSight = false
prompt.Enabled = false
prompt.Parent = phone

local ring = Instance.new("Sound")
ring.SoundId = "rbxasset://sounds/electronicpingshort.wav" -- shortcut: built-in ping as the ring, replace with a real phone ring in Week 6
ring.Volume = 1
ring.RollOffMaxDistance = 90
ring.Parent = phone

local answeredBy
prompt.Triggered:Connect(function(player)
	if Guard.ok(player, "phone", phone.Position, 13) then
		answeredBy = player
	end
end)

local function night()
	return RS:GetAttribute("Phase") == "Night"
end

local function runCall(call)
	answeredBy = nil
	prompt.Enabled = true
	TaskList.add("phone", "Answer the phone")
	local deadline = os.clock() + RING_SECONDS
	local beat = 0
	while night() and not answeredBy and os.clock() < deadline do
		if beat % 8 < 2 then
			ring:Play()
		end
		beat += 1
		task.wait(0.25)
	end
	prompt.Enabled = false
	if answeredBy then
		TaskList.progress("phone")
		for _, line in call.lines do
			if not night() then
				break
			end
			Shift.say(line, LINE_SECONDS)
			task.wait(LINE_SECONDS)
		end
	elseif night() then
		Shift.mistake("Missed the Manager's call")
	end
	TaskList.remove("phone")
end

local run = 0
local function onPhase()
	run += 1
	local mine = run
	if not night() then
		return
	end
	for _, call in callsFor(RS:GetAttribute("Night")) do
		while night() and run == mine and (RS:GetAttribute("GameMinutes") or 0) < call.at do
			task.wait(0.5)
		end
		if not night() or run ~= mine then
			return
		end
		runCall(call)
	end
end
RS:GetAttributeChangedSignal("Phase"):Connect(onPhase)
task.spawn(onPhase)
]==])

put(game.StarterGui.HUD, "LocalScript", "ShiftClient", [==[
-- Task list, subtitles and the change picker. Display only: every decision is made by the server.
local RS = game:GetService("ReplicatedStorage")
local UIS = game:GetService("UserInputService")
local Remotes = RS:WaitForChild("Remotes")
local hud = script.Parent

local WHITE, GREY, BLACK = Color3.fromRGB(230, 230, 220), Color3.fromRGB(130, 130, 125), Color3.new(0, 0, 0)
local function make(class, props, parent)
	local o = Instance.new(class)
	for k, v in props do
		o[k] = v
	end
	o.Parent = parent
	return o
end

-- task list (left)
local list = make("Frame", { Name = "Tasks", Position = UDim2.new(0, 10, 0.28, 0), Size = UDim2.new(0, 240, 0, 0), AutomaticSize = Enum.AutomaticSize.Y, BackgroundColor3 = BLACK, BackgroundTransparency = 0.5, BorderSizePixel = 0 }, hud)
make("UIListLayout", { Padding = UDim.new(0, 2), SortOrder = Enum.SortOrder.LayoutOrder }, list)
make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 6) }, list)
local function line(text, order, color)
	return make("TextLabel", { Size = UDim2.new(1, 0, 0, 20), BackgroundTransparency = 1, Font = Enum.Font.Code, TextSize = 16, TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = color or WHITE, Text = text, LayoutOrder = order }, list)
end
line("TASKS", 0, GREY)
local mistakes = line("Mistakes: 0", 100, GREY)
local function updateMistakes()
	local n = RS:GetAttribute("Mistakes") or 0
	mistakes.Text = "Mistakes: " .. n
	mistakes.TextColor3 = n > 0 and Color3.fromRGB(220, 70, 60) or GREY
end
RS:GetAttributeChangedSignal("Mistakes"):Connect(updateMistakes)
updateMistakes()

local rows = {}
local function addRow(v)
	local label = line("", 1)
	rows[v] = label
	local function update()
		local done = v:GetAttribute("Done")
		label.Text = (done and "[x] " or "[ ] ") .. v.Value
		label.TextColor3 = done and GREY or WHITE
	end
	v.Changed:Connect(update)
	v:GetAttributeChangedSignal("Done"):Connect(update)
	update()
end
local tasksFolder = RS:WaitForChild("Tasks")
tasksFolder.ChildAdded:Connect(addRow)
tasksFolder.ChildRemoved:Connect(function(v)
	if rows[v] then
		rows[v]:Destroy()
		rows[v] = nil
	end
end)
for _, v in tasksFolder:GetChildren() do
	addRow(v)
end

-- subtitles (bottom)
local sub = make("TextLabel", { Name = "Subtitle", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0.84, 0), Size = UDim2.new(0.75, 0, 0, 64), BackgroundTransparency = 1, Font = Enum.Font.GothamMedium, TextSize = 22, TextWrapped = true, TextColor3 = WHITE, TextStrokeTransparency = 0.2, Text = "" }, hud)
local token = 0
Remotes.Subtitle.OnClientEvent:Connect(function(text, seconds)
	token += 1
	local mine = token
	sub.Text = tostring(text)
	task.delay(tonumber(seconds) or 3, function()
		if token == mine then
			sub.Text = ""
		end
	end)
end)

-- change picker (centre). Modal buttons free the mouse while the camera is locked in first person.
local change = make("Frame", { Name = "Change", Visible = false, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.55, 0), Size = UDim2.new(0, 380, 0, 170), BackgroundColor3 = BLACK, BackgroundTransparency = 0.25, BorderSizePixel = 0 }, hud)
local info = make("TextLabel", { Size = UDim2.new(1, 0, 0, 70), BackgroundTransparency = 1, Font = Enum.Font.Code, TextSize = 20, TextColor3 = WHITE, Text = "" }, change)
local buttons = {}
local function pick(i)
	if change.Visible then
		change.Visible = false
		Remotes.PickChange:FireServer(i)
	end
end
for i = 1, 3 do
	local b = make("TextButton", { Position = UDim2.new((i - 1) / 3, 8, 0, 80), Size = UDim2.new(1 / 3, -16, 0, 76), BackgroundColor3 = Color3.fromRGB(40, 60, 45), BorderSizePixel = 0, Font = Enum.Font.Code, TextSize = 28, TextColor3 = WHITE, Modal = true, Text = "" }, change)
	b.Activated:Connect(function()
		pick(i)
	end)
	buttons[i] = b
end
Remotes.ChangePrompt.OnClientEvent:Connect(function(total, paid, options)
	if typeof(options) ~= "table" then
		change.Visible = false
		return
	end
	info.Text = string.format("Total $%d   Customer paid $%d\nGive change (keys 1-3):", total, paid)
	for i, b in buttons do
		b.Text = "$" .. tostring(options[i])
	end
	change.Visible = true
end)
local KEYS = { [Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3 }
UIS.InputBegan:Connect(function(input, typing)
	if not typing and KEYS[input.KeyCode] then
		pick(KEYS[input.KeyCode])
	end
end)
]==])
return "ok"