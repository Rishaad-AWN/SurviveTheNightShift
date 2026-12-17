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
