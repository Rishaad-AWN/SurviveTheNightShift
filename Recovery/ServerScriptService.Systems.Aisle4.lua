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
