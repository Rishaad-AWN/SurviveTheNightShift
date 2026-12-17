-- NPC customers, the register, and Regulars 1-3 (The Smiler, Exact Change, The Echo).
-- Everything is decided on the server. Which customer is a Regular is never sent to clients:
-- every model is named "Customer" and carries no attributes; only the visible tell gives it away.
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")
local Players = game:GetService("Players")
local PhysicsService = game:GetService("PhysicsService")
local PathfindingService = game:GetService("PathfindingService")
local RunService = game:GetService("RunService")
local Config = require(RS.Shared.Config)
local Guard = require(script.Parent.Guard)
local Shift = require(script.Parent.Shift)
local Look = require(script.Parent.Look)
local Remotes = RS.Remotes

local PATIENCE = 75 -- seconds a customer waits at the register
local CHANGE_TIME = 20 -- seconds to pick the change
local STARE_SECONDS = 3
local WALK = "rbxassetid://507777826"
local IDLE = "rbxassetid://507766388"
local STEP_SOUND = "rbxasset://sounds/action_footsteps_plastic.mp3"
local BEEP_SOUND = "rbxasset://sounds/electronicpingshort.wav" -- shortcut: built-in beep, replace with the real register sound in Week 6
local SKIN = { Color3.fromRGB(234, 184, 146), Color3.fromRGB(204, 142, 105), Color3.fromRGB(175, 148, 131), Color3.fromRGB(124, 92, 70), Color3.fromRGB(86, 66, 54) }
local CLOTH = { Color3.fromRGB(60, 70, 90), Color3.fromRGB(90, 60, 55), Color3.fromRGB(70, 85, 70), Color3.fromRGB(110, 105, 95), Color3.fromRGB(45, 45, 50), Color3.fromRGB(120, 95, 60) }
local HAIR = { Color3.fromRGB(40, 30, 25), Color3.fromRGB(20, 20, 22), Color3.fromRGB(110, 80, 50), Color3.fromRGB(150, 125, 80) }
local REPLIES = { "Customer: Evening.", "Customer: Hey.", "Customer: Hi there.", "Customer: ...Hello." }
local PAY_TEXT = { "a crisp bill", "a couple of bills", "a bill and modern coins" }
local RUSTY = "old, rusty coins"
local KINDS = { "Smiler", "ExactChange", "Echo" } -- unlocked one per night
local LOOKS = { Smiler = "smiler", ExactChange = "oldlady", Echo = "teen" }
local ARCHETYPES = { "man", "man", "woman", "oldlady", "teen" }
local TOPS = { Color3.fromRGB(70, 84, 110), Color3.fromRGB(120, 60, 55), Color3.fromRGB(80, 110, 85), Color3.fromRGB(150, 140, 120), Color3.fromRGB(60, 60, 66), Color3.fromRGB(160, 120, 70), Color3.fromRGB(110, 90, 130) }
local WHITE = Color3.new(1, 1, 1)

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

local customers = {} -- set of live customer records
local queue = {}

-- The Echo that is inside the store and has not been set off yet
local function echoInside()
	for c in customers do
		if c.kind == "Echo" and c.inside and not c.lure then
			return c
		end
	end
	return nil
end

-- Echo tell 1: it repeats the sounds players make, one second late
local function echoRepeat(line)
	for c in customers do
		if c.kind == "Echo" and c.tell == 1 and c.inside and not c.interrupt then
			task.delay(1, function()
				if not c.model.Parent then
					return
				end
				if line then
					for _, player in Players:GetPlayers() do
						if Guard.near(player, c.root.Position, 45) then
							Shift.say('"...' .. line .. '"', 2.5, player)
						end
					end
				else
					c.beep:Play()
				end
			end)
		end
	end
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
beep.SoundId = BEEP_SOUND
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
		part.Position = Vector3.new(-23.2 + i * 0.95, 3.9, 13)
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
	local c = reg.customer
	if not c or reg.pending then
		return
	end
	if reg.scanned < #reg.items then
		reg.scanned += 1
		local item = reg.items[reg.scanned]
		item.part:Destroy()
		reg.total += item.price
		screen.Text = "$" .. reg.total
		beep:Play()
		echoRepeat(nil)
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
		local payText = c.kind == "ExactChange" and RUSTY or PAY_TEXT[math.random(#PAY_TEXT)]
		Remotes.ChangePrompt:FireClient(player, reg.total, paid, options, payText)
	end
end)

-- index 1-3 = hand back that change, 0 = decline the payment
Remotes.PickChange.OnServerEvent:Connect(function(player, index)
	local p = reg.pending
	if not p or p.player ~= player or not Guard.int(index, 0, #p.options) then
		return
	end
	if not Guard.ok(player, "change", registerPart.Position, 16) then
		return
	end
	local c = reg.customer
	if c and c.kind == "ExactChange" then
		if index == 0 then
			Shift.say("She stares at you, then shuffles out.", 3, player)
		else
			c.follow = player -- the player who accepted the coins is the one she follows
		end
	elseif index == 0 then
		Shift.mistake("Refused a paying customer")
	elseif p.options[index] ~= p.correct then
		Shift.mistake("Wrong change")
	else
		Shift.say("Customer: Thanks.", 2, player)
	end
	clearRegister()
	if c then
		c.state = "leave"
	end
end)

-- ===== customer rig =====
-- The R15 rig only supplies joints and animation. Everything you see is a Blender-made part welded onto it,
-- tinted through its SurfaceAppearance (skin tone, clothing and hair colour).
local folder = Instance.new("Folder")
folder.Name = "Customers"
folder.Parent = workspace
local PARTS = game:GetService("ServerStorage").CharacterParts
local template

local function wear(model, hostName, meshName, color, shift)
	local host = model:FindFirstChild(hostName)
	if not host then
		return nil
	end
	local m = PARTS[meshName]:Clone()
	m.SurfaceAppearance.Color = color and color:Lerp(WHITE, 0.3) or WHITE
	m.CollisionGroup = "NPC"
	local w = Instance.new("Weld")
	w.Part0, w.Part1 = host, m
	w.C0 = CFrame.new((shift or Vector3.zero) + m:GetAttribute("Centre"))
	w.Parent = m
	m.Parent = model
	return m
end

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
	for _, d in model:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("Decal") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Transparency = 1
			d.CastShadow = false
		end
	end
	local hum = model:FindFirstChildOfClass("Humanoid")
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	hum.WalkSpeed = 8

	local head = model.Head
	-- eyelids: hidden until a blink
	for name, x in { LidL = 0.2, LidR = -0.2 } do
		local lid = Instance.new("Part")
		lid.Name = name
		lid.Size = Vector3.new(0.24, 0.2, 0.03)
		lid.Transparency = 1
		lid.Material = Enum.Material.SmoothPlastic
		lid.CanCollide, lid.CanQuery, lid.CanTouch, lid.Massless, lid.CastShadow = false, false, false, true, false
		local w = Instance.new("Weld")
		w.Part0, w.Part1, w.C0 = head, lid, CFrame.new(x, 0.08, -0.575)
		w.Parent = lid
		lid.Parent = head
	end
	local mouth = Instance.new("Attachment")
	mouth.Name = "Breath"
	mouth.Position = Vector3.new(0, -0.28, -0.66)
	mouth.Parent = head
	local fog = Instance.new("ParticleEmitter")
	fog.Name = "Fog"
	fog.Enabled = false
	fog.Rate = 4
	fog.Lifetime = NumberRange.new(1, 1.6)
	fog.Speed = NumberRange.new(0.8, 1.4)
	fog.SpreadAngle = Vector2.new(18, 18)
	fog.EmissionDirection = Enum.NormalId.Front
	fog.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(1, 0.9) })
	fog.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.75), NumberSequenceKeypoint.new(1, 1) })
	fog.Color = ColorSequence.new(Color3.fromRGB(225, 235, 245))
	fog.LightEmission = 0.2
	fog.Parent = mouth

	setGroup(model, "NPC")
	template = model
	return model
end

-- shortcut: straight-line walking between hand-placed waypoints; a stuck NPC snaps to its target.
-- Switch to PathfindingService if a map layout stops being a simple grid.
local function walkTo(c, pos)
	local deadline = os.clock() + 25
	while c.model.Parent and not c.interrupt and flat(c.root.Position, pos) > 1.5 do
		if os.clock() > deadline then
			c.model:PivotTo(CFrame.new(pos.X, c.root.Position.Y, pos.Z))
			break
		end
		c.hum:MoveTo(pos)
		task.wait(0.3)
	end
end

-- ===== Regular behaviour =====

-- The Smiler: looking at his face for 3 seconds in a row sets him off
local function watchSmiler(c)
	local stared = {}
	while c.model.Parent and c.inside and not c.interrupt do
		for _, player in Players:GetPlayers() do
			if Look.at(player, c.head.Position, 45, 8) then
				stared[player] = (stared[player] or 0) + 0.2
				if stared[player] >= STARE_SECONDS then
					c.hunt = player
					c.interrupt = true
					return
				end
			else
				stared[player] = nil
			end
		end
		task.wait(0.2)
	end
end

local function smilerHunt(c)
	local player = c.hunt
	RS:SetAttribute("LightOverride", "Blackout")
	c.hum:MoveTo(c.root.Position)
	task.wait(1.5)
	local root = Guard.root(player)
	if root and night() then
		c.model:PivotTo(root.CFrame * CFrame.new(0, 0, 3.5)) -- right behind them
		task.wait(1.2)
		Shift.catch(player, "You looked at The Smiler's face for too long.")
		task.wait(1)
	end
	RS:SetAttribute("LightOverride", nil)
end

-- Exact Change: slowly follows the player who accepted her coins until 6 AM; her touch catches
local function exactChangeFollow(c)
	local player = c.follow
	Shift.say("She does not leave. She is looking at you.", 4, player)
	c.hum.WalkSpeed = 5
	local path = PathfindingService:CreatePath({ AgentRadius = 1.5, AgentHeight = 5, AgentCanJump = false })
	while night() and c.model.Parent do
		local root = Guard.root(player)
		if not root then
			break
		end
		if (root.Position - c.root.Position).Magnitude < 3.2 then
			Shift.catch(player, "Exact Change caught up with you.")
			break
		end
		local ok = pcall(path.ComputeAsync, path, c.root.Position, root.Position)
		local points = ok and path.Status == Enum.PathStatus.Success and path:GetWaypoints()
		c.hum:MoveTo(points and points[2] and points[2].Position or root.Position)
		task.wait(0.4)
	end
end

-- The Echo: after someone breaks the silence it waits out back wearing a teammate's name
-- (solo: the Manager's) and calls the player who made the noise.
local function echoLure(c)
	local target = c.lure
	c.interrupt = false
	walkTo(c, Vector3.new(0, 3, 18))
	walkTo(c, Vector3.new(0, 3, 26))
	c.inside = false
	c.model:PivotTo(CFrame.new(-36, 3.5, -2))
	c.hum:MoveTo(c.root.Position)
	local name = "Manager"
	for _, player in Players:GetPlayers() do
		if player ~= target then
			name = player.DisplayName
			break
		end
	end
	local tag = Instance.new("BillboardGui")
	tag.Size = UDim2.fromOffset(160, 30)
	tag.StudsOffset = Vector3.new(0, 2.2, 0)
	tag.MaxDistance = 60
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.GothamMedium
	label.TextSize = 18
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0.4
	label.Text = name
	label.Parent = tag
	tag.Parent = c.head
	for round = 1, 6 do
		if round % 2 == 1 then
			Shift.say(name .. ": Hey. Come out back by the dumpster. Quick.", 4, target)
		end
		for _ = 1, 30 do
			if not night() then
				return
			end
			for _, player in Players:GetPlayers() do
				if Guard.near(player, c.root.Position, 7) then
					Shift.catch(player, "That was not " .. name .. ". The Echo was waiting.")
					return
				end
			end
			task.wait(0.5)
		end
	end
end

-- ===== a normal visit; returns early if a Regular gets set off =====
local function visit(c)
	local root = c.root
	walkTo(c, Vector3.new(0, 3, 26))
	walkTo(c, Vector3.new(0, 3, 18))
	if c.interrupt then
		return
	end
	c.inside = true
	if echoInside() then
		-- silence rule is active: nobody inside right now has to be greeted
		for other in customers do
			if other.inside then
				other.excused = true
			end
		end
	end
	if c.kind == "Smiler" then
		task.spawn(watchSmiler, c)
	end

	local greet = Instance.new("ProximityPrompt")
	greet.ActionText = "Greet"
	greet.ObjectText = "Customer"
	greet.MaxActivationDistance = 10
	greet.RequiresLineOfSight = false
	greet.Parent = root
	c.greetPrompt = greet
	greet.Triggered:Connect(function(player)
		if c.greeted or not Guard.ok(player, "greet", root.Position, 14) then
			return
		end
		c.greeted = true
		greet.Enabled = false
		Shift.say('You: "Welcome in."', 2, player)
		echoRepeat("Welcome in.")
		local echo = echoInside()
		if echo then
			-- anti-grief: only the player who broke the silence is targeted
			echo.lure = player
			echo.interrupt = true
		elseif c.kind ~= "Echo" then
			task.delay(0.8, Shift.say, REPLIES[math.random(#REPLIES)], 2.5, player)
		end
	end)

	-- browse an aisle (1-3 only) or the fridge
	local via, at
	local fridge = math.random(4) == 1 or (c.kind == "Smiler" and c.tell == 2)
	if fridge then
		via, at = Vector3.new(-12.5, 3, 9), Vector3.new(-23.5, 3, -12)
	else
		local ax = ({ -4, 4, 12 })[math.random(3)]
		via, at = Vector3.new(ax, 3, 9), Vector3.new(ax, 3, math.random(-12, 4))
	end
	walkTo(c, via)
	if night() and not c.interrupt then
		walkTo(c, at)
		-- Smiler tell 2: no breath fog at the fridge
		c.fog.Enabled = fridge and not (c.kind == "Smiler" and c.tell == 2)
		for _ = 1, math.random(10, 20) do
			if not night() or c.interrupt then
				break
			end
			task.wait(0.5)
		end
		c.fog.Enabled = false
		walkTo(c, via)
	end

	-- queue at the register
	if night() and not c.interrupt then
		c.state = "queue"
		c.queued = true
		table.insert(queue, c)
		while night() and c.state == "queue" and c.model.Parent and not c.interrupt do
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
	end
end

local function lifecycle(c)
	visit(c)
	local i = table.find(queue, c)
	if i then
		table.remove(queue, i)
	end
	if reg.customer == c then
		clearRegister()
	end
	if c.greetPrompt then
		c.greetPrompt:Destroy()
	end

	if c.hunt then
		smilerHunt(c)
	elseif c.lure then
		echoLure(c)
	else
		if c.follow then
			exactChangeFollow(c)
		elseif c.inside and not c.greeted and not c.excused and c.kind ~= "Echo" and night() then
			Shift.mistake("A customer was not greeted")
		end
		c.hum.WalkSpeed = 8
		if c.queued then
			walkTo(c, Vector3.new(-12.5, 3, 10))
		end
		walkTo(c, Vector3.new(0, 3, 18))
		c.inside = false
		walkTo(c, Vector3.new(0, 3, 26))
		walkTo(c, Vector3.new(math.random(-8, 8), 3, 42))
	end
	customers[c] = nil
	c.model:Destroy()
end

local function spawnCustomer(kind, tell)
	local tpl = getTemplate()
	if not tpl then
		return
	end
	local model = tpl:Clone()
	model.Name = "Customer"
	local look = kind and LOOKS[kind] or ARCHETYPES[math.random(#ARCHETYPES)]
	local head = model.Head
	local skin = SKIN[math.random(#SKIN)]
	local top, pants, hairColor = TOPS[math.random(#TOPS)], CLOTH[math.random(#CLOTH)], HAIR[math.random(#HAIR)]
	local torso, hair, face, sleeves = "TorsoJacket", "HairShort", "FaceNormal", true
	if look == "smiler" then
		torso, face, top, pants = "TorsoShirt", "FaceSmiler", Color3.fromRGB(232, 232, 226), Color3.fromRGB(50, 52, 60)
	elseif look == "oldlady" then
		torso, hair, face, top, hairColor = "TorsoCardigan", "HairBun", "FaceOld", Color3.fromRGB(140, 110, 130), Color3.fromRGB(205, 205, 210)
	elseif look == "teen" then
		torso, hair, top = "TorsoHoodie", "Hood", Color3.fromRGB(52, 54, 60)
		hairColor = top
	elseif look == "woman" then
		hair, torso = "HairLong", math.random(2) == 1 and "TorsoCardigan" or "TorsoJacket"
	elseif math.random(3) == 1 then
		torso, sleeves = "TorsoShirt", false
	end

	wear(model, "Head", "Head", skin)
	wear(model, "Head", face)
	wear(model, "Head", hair, hairColor)
	wear(model, "UpperTorso", torso, top)
	if look == "oldlady" then
		wear(model, "LowerTorso", "Skirt", pants)
	else
		wear(model, "LowerTorso", "Hips", pants)
	end
	for side, sign in { Left = 1, Right = -1 } do
		local armIn, legIn = Vector3.new(0.24 * sign, 0, 0), Vector3.new(0.08 * sign, 0, 0)
		wear(model, side .. "UpperArm", "UpperArm", top, armIn)
		wear(model, side .. "LowerArm", "LowerArm", sleeves and top or skin, armIn)
		wear(model, side .. "Hand", "Hand", skin, armIn)
		if look ~= "oldlady" then
			wear(model, side .. "UpperLeg", "UpperLeg", pants, legIn)
		end
		if look ~= "oldlady" then
			wear(model, side .. "LowerLeg", "LowerLeg", pants, legIn)
		end
		wear(model, side .. "Foot", "Shoe", nil, legIn)
	end
	if look == "oldlady" then
		wear(model, "RightHand", "Purse", nil, Vector3.new(-0.24, 0, 0))
	end
	head.LidL.Color, head.LidR.Color = skin, skin

	model:PivotTo(CFrame.new(math.random(-6, 6), 3.5, 40))
	model.Parent = folder

	local root = model.HumanoidRootPart
	root:SetNetworkOwner(nil) -- the server keeps physics ownership so no client can move or fling an NPC
	local hum = model:FindFirstChildOfClass("Humanoid")
	if look == "oldlady" then
		hum.WalkSpeed = 6
	end
	local animator = hum:FindFirstChildOfClass("Animator") or Instance.new("Animator")
	animator.Parent = hum
	local function track(id)
		local a = Instance.new("Animation")
		a.AnimationId = id
		return animator:LoadAnimation(a)
	end
	local walk, idle = track(WALK), track(IDLE)
	idle:Play()

	-- footsteps; Echo tell 2 is having none of its own
	local steps
	if not (kind == "Echo" and tell == 2) then
		steps = Instance.new("Sound")
		steps.SoundId = STEP_SOUND
		steps.Looped = true
		steps.Volume = 0.35
		steps.PlaybackSpeed = 0.8
		steps.RollOffMaxDistance = 45
		steps.Parent = root
	end
	hum.Running:Connect(function(speed)
		local moving = speed > 0.5
		if moving and not walk.IsPlaying then
			walk:Play(0.2)
		elseif not moving then
			walk:Stop(0.2)
		end
		if steps then
			steps.Playing = moving
		end
	end)

	local c = { model = model, hum = hum, root = root, head = head, fog = head.Breath.Fog, kind = kind, tell = tell, greeted = false, state = "enter" }
	if kind == "Echo" then
		c.beep = Instance.new("Sound")
		c.beep.SoundId = BEEP_SOUND
		c.beep.Volume = 0.5
		c.beep.PlaybackSpeed = 0.92
		c.beep.Parent = root
	end
	customers[c] = true

	-- blinking; Smiler tell 1 is that he never does
	if not (kind == "Smiler" and tell == 1) then
		local lidL, lidR = head.LidL, head.LidR
		task.spawn(function()
			while model.Parent do
				task.wait(math.random(25, 60) / 10)
				lidL.Transparency, lidR.Transparency = 0, 0
				task.wait(0.13)
				lidL.Transparency, lidR.Transparency = 1, 1
			end
		end)
	end

	task.spawn(lifecycle, c)
end

-- ===== director =====
local visits = {} -- tonight's Regular visits: { at = game minute, kind, tell }, sorted by time

local function planNight()
	visits = {}
	local nightNumber = RS:GetAttribute("Night") or 1
	local unlocked = math.min(nightNumber, #KINDS)
	local function add(kind, from, to)
		-- shortcut: Exact Change always shows tell 1 (rusty coins); her second tell (no reflection) is not built yet
		table.insert(visits, { at = math.random(from, to), kind = kind, tell = kind == "ExactChange" and 1 or math.random(2) })
	end
	add(KINDS[unlocked], 75, 110) -- the newest Regular arrives early: first scare inside 2 minutes
	if nightNumber >= 2 then
		add(KINDS[math.random(unlocked)], 150, 330)
	end
	if #Players:GetPlayers() >= 4 then
		add(KINDS[math.random(unlocked)], 150, 330)
	end
	table.sort(visits, function(a, b)
		return a.at < b.at
	end)
end

local nextSpawn = 0
local function onPhase()
	if night() then
		nextSpawn = os.clock() + 8
		planNight()
	end
end
RS:GetAttributeChangedSignal("Phase"):Connect(onPhase)
onPhase()

while true do
	task.wait(1)
	if night() then
		local minute = RS:GetAttribute("GameMinutes") or 0
		-- ForceRegular: Studio-only debug attribute, e.g. "Echo:1", spawns that Regular now
		local force = RunService:IsStudio() and RS:GetAttribute("ForceRegular")
		if force then
			RS:SetAttribute("ForceRegular", nil)
			local kind, tell = string.match(force, "^(%a+):(%d)$")
			if table.find(KINDS, kind) then
				spawnCustomer(kind, tonumber(tell))
			end
		elseif visits[1] and minute >= visits[1].at then
			local v = table.remove(visits, 1)
			spawnCustomer(v.kind, v.tell)
		elseif minute < Config.GAME_MINUTES - 40 then
			local n = math.max(1, #Players:GetPlayers())
			if #folder:GetChildren() < 1 + n and os.clock() >= nextSpawn then
				nextSpawn = os.clock() + math.random(25, 45) / (0.75 + 0.25 * n)
				spawnCustomer(nil, nil)
			end
		end
	end
end
