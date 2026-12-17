local function put(parent, class, name, src)
	local s = parent:FindFirstChild(name) or Instance.new(class)
	s.Name = name s.Source = src s.Parent = parent
end
local Systems = game.ServerScriptService.Systems
local SPS = game.StarterPlayer.StarterPlayerScripts

put(Systems, "Script", "Manager", [==[
-- The Manager: phone calls and the rule note. Night 1 is the tutorial; nights 2 and 3 explain the new rule.
local RS = game:GetService("ReplicatedStorage")
local CS = game:GetService("CollectionService")
local Guard = require(script.Parent.Guard)
local Shift = require(script.Parent.Shift)
local TaskList = require(script.Parent.TaskList)

local RING_SECONDS = 30
local LINE_SECONDS = 4.5

-- `at` is game minutes after 11 PM
local CALLS = {
	[1] = {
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
			"Manager: And don't stare at anyone's face. Some of them take it personally.",
		} },
	},
	[2] = {
		{ at = 5, lines = {
			"Manager: New rule tonight. It's on the note.",
			"Manager: Only take modern money. If the coins look old, decline.",
			"Manager: Don't argue with her. Just decline.",
		} },
	},
	[3] = {
		{ at = 5, lines = {
			"Manager: One more thing.",
			"Manager: Some of them don't like noise.",
			"Manager: If something keeps repeating you... stop giving it things to repeat.",
		} },
	},
}

local RULES = {
	"1. Greet every customer.",
	"2. Never look at Aisle 4 after midnight.",
	"3. Never stare at a customer's face.",
	"4. Only accept modern coins.",
}
local RULES_ON_NIGHT = { 3, 4, 4, 4, 4 } -- how many rules the note shows each night (rules 5-7 arrive with Week 4)

local function callsFor(nightNumber)
	return CALLS[nightNumber] or { { at = math.random(40, 300), lines = { "Manager: Still there? Good.", "Manager: Keep following the rules. I'll know if you don't." } } }
end

local note = CS:GetTagged("RuleNote")[1]:FindFirstChildWhichIsA("TextLabel", true)
local function writeNote()
	local lines = { "NIGHT SHIFT RULES", "" }
	for i = 1, RULES_ON_NIGHT[RS:GetAttribute("Night")] or #RULES do
		table.insert(lines, RULES[i])
	end
	table.insert(lines, "")
	table.insert(lines, "- Management")
	note.Text = table.concat(lines, "\n")
end
RS:GetAttributeChangedSignal("Night"):Connect(writeNote)
writeNote()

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
	prompt.Enabled = false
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

put(SPS, "LocalScript", "FirstPerson", [==[
-- First person during a night (Night / Dawn phases), third person otherwise and while caught (spectating).
local RS = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local player = game:GetService("Players").LocalPlayer

local ARMS = { "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand" }
local firstPerson = false

local function update()
	local phase = RS:GetAttribute("Phase")
	firstPerson = (phase == "Night" or phase == "Dawn") and not player:GetAttribute("Caught")
	player.CameraMode = firstPerson and Enum.CameraMode.LockFirstPerson or Enum.CameraMode.Classic
end
RS:GetAttributeChangedSignal("Phase"):Connect(update)
player:GetAttributeChangedSignal("Caught"):Connect(update)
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

put(game.StarterGui.HUD, "LocalScript", "ShiftClient", [==[
-- Task list, subtitles, the change picker, the caught screen and spectating.
-- Display only: every decision is made by the server.
local RS = game:GetService("ReplicatedStorage")
local UIS = game:GetService("UserInputService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Remotes = RS:WaitForChild("Remotes")
local player = Players.LocalPlayer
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
local sub = make("TextLabel", { Name = "Subtitle", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0.84, 0), Size = UDim2.new(0.75, 0, 0, 64), BackgroundTransparency = 1, Font = Enum.Font.GothamMedium, TextSize = 22, TextWrapped = true, TextColor3 = WHITE, TextStrokeTransparency = 0.2, Text = "", ZIndex = 5 }, hud)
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
local change = make("Frame", { Name = "Change", Visible = false, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.55, 0), Size = UDim2.new(0, 400, 0, 250), BackgroundColor3 = BLACK, BackgroundTransparency = 0.25, BorderSizePixel = 0 }, hud)
local info = make("TextLabel", { Name = "Info", Size = UDim2.new(1, 0, 0, 96), BackgroundTransparency = 1, Font = Enum.Font.Code, TextSize = 18, TextWrapped = true, TextColor3 = WHITE, Text = "" }, change)
local buttons = {}
local function pick(i)
	if change.Visible then
		change.Visible = false
		Remotes.PickChange:FireServer(i)
	end
end
for i = 1, 3 do
	local b = make("TextButton", { Name = "Option" .. i, Position = UDim2.new((i - 1) / 3, 8, 0, 100), Size = UDim2.new(1 / 3, -16, 0, 76), BackgroundColor3 = Color3.fromRGB(40, 60, 45), BorderSizePixel = 0, Font = Enum.Font.Code, TextSize = 28, TextColor3 = WHITE, Modal = true, Text = "" }, change)
	b.Activated:Connect(function()
		pick(i)
	end)
	buttons[i] = b
end
local decline = make("TextButton", { Name = "Decline", Position = UDim2.new(0, 8, 0, 186), Size = UDim2.new(1, -16, 0, 54), BackgroundColor3 = Color3.fromRGB(90, 35, 30), BorderSizePixel = 0, Font = Enum.Font.Code, TextSize = 22, TextColor3 = WHITE, Text = "DECLINE PAYMENT (4)" }, change)
decline.Activated:Connect(function()
	pick(0)
end)
Remotes.ChangePrompt.OnClientEvent:Connect(function(total, paid, options, payText)
	if typeof(options) ~= "table" then
		change.Visible = false
		return
	end
	info.Text = string.format("Total $%d\nCustomer hands you $%d in %s.\nGive change (keys 1-3) or decline:", total, paid, tostring(payText))
	for i, b in buttons do
		b.Text = "$" .. tostring(options[i])
	end
	change.Visible = true
end)
local KEYS = { [Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3, [Enum.KeyCode.Four] = 0 }
UIS.InputBegan:Connect(function(input, typing)
	if not typing and KEYS[input.KeyCode] then
		pick(KEYS[input.KeyCode])
	end
end)

-- camera pitch for the server's "what are you looking at" checks (yaw it already knows)
task.spawn(function()
	while true do
		task.wait(0.2)
		local cam = workspace.CurrentCamera
		if cam then
			Remotes.Look:FireServer(math.asin(math.clamp(cam.CFrame.LookVector.Y, -1, 1)))
		end
	end
end)

-- caught screen + spectate
local overlay = make("Frame", { Name = "Caught", Visible = false, Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(90, 0, 0), BackgroundTransparency = 0.1, BorderSizePixel = 0, ZIndex = 3 }, hud)
local caughtText = make("TextLabel", { Name = "Reason", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.36), Size = UDim2.new(0.8, 0, 0, 140), BackgroundTransparency = 1, Font = Enum.Font.GothamBlack, TextSize = 34, TextWrapped = true, TextColor3 = WHITE, Text = "", ZIndex = 4 }, overlay)
local nextButton = make("TextButton", { Name = "Next", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0.96, 0), Size = UDim2.fromOffset(260, 48), BackgroundColor3 = BLACK, BackgroundTransparency = 0.3, BorderSizePixel = 0, Font = Enum.Font.Code, TextSize = 18, TextColor3 = WHITE, Text = "Spectating - next teammate", ZIndex = 4 }, overlay)
local spectateIndex = 1

local function spectate()
	local alive = {}
	for _, p in Players:GetPlayers() do
		local hum = p.Character and p.Character:FindFirstChildOfClass("Humanoid")
		if p ~= player and hum and not p:GetAttribute("Caught") then
			table.insert(alive, hum)
		end
	end
	nextButton.Visible = #alive > 0
	if #alive > 0 then
		spectateIndex = (spectateIndex - 1) % #alive + 1
		workspace.CurrentCamera.CameraSubject = alive[spectateIndex]
	end
end
nextButton.Activated:Connect(function()
	spectateIndex += 1
	spectate()
end)

Remotes.Caught.OnClientEvent:Connect(function(reason)
	caughtText.Text = "CAUGHT\n" .. tostring(reason)
	overlay.BackgroundTransparency = 0.1
	overlay.Visible = true
	change.Visible = false
	TweenService:Create(overlay, TweenInfo.new(3), { BackgroundTransparency = 0.8 }):Play()
end)
player:GetAttributeChangedSignal("Caught"):Connect(function()
	if not player:GetAttribute("Caught") then
		overlay.Visible = false
	end
end)
task.spawn(function()
	while true do
		task.wait(1.5)
		if player:GetAttribute("Caught") then
			spectate()
		end
	end
end)
]==])
return "ok"