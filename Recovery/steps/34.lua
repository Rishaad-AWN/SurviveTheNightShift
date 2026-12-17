local s = game.ServerScriptService.Systems.Customers
local src = s.Source
local function cut(startMark, endMark, replacement)
	local a = src:find(startMark, 1, true)
	local b = src:find(endMark, a, true)
	assert(a and b, "marker missing: " .. startMark)
	src = src:sub(1, a - 1) .. replacement .. src:sub(b)
end

cut("local LOOKS = {", "local function night()", [==[local LOOKS = { Smiler = "smiler", ExactChange = "oldlady", Echo = "teen" }
local ARCHETYPES = { "man", "man", "woman", "oldlady", "teen" }
local TOPS = { Color3.fromRGB(70, 84, 110), Color3.fromRGB(120, 60, 55), Color3.fromRGB(80, 110, 85), Color3.fromRGB(150, 140, 120), Color3.fromRGB(60, 60, 66), Color3.fromRGB(160, 120, 70), Color3.fromRGB(110, 90, 130) }
local WHITE = Color3.new(1, 1, 1)

]==])

cut("-- ===== customer rig =====", "-- shortcut: straight-line walking", [==[-- ===== customer rig =====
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
	m.SurfaceAppearance.Color = color or WHITE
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

]==])

cut("local function spawnCustomer(kind, tell)", "-- ===== director =====", [==[local function spawnCustomer(kind, tell)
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
		wear(model, side .. "LowerLeg", "LowerLeg", look == "oldlady" and skin or pants, legIn)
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
		task.spawn(function()
			while model.Parent do
				task.wait(math.random(25, 60) / 10)
				head.LidL.Transparency, head.LidR.Transparency = 0, 0
				task.wait(0.13)
				head.LidL.Transparency, head.LidR.Transparency = 1, 1
			end
		end)
	end

	task.spawn(lifecycle, c)
end

]==])
s.Source = src
local leftovers = {}
for _, w in {"attach(", "head.Hair", "EyeL", "Mouth"} do if src:find(w, 1, true) then table.insert(leftovers, w) end end
return "patched; stale refs: " .. (#leftovers > 0 and table.concat(leftovers, ", ") or "none")