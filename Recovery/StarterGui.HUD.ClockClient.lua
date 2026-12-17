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
