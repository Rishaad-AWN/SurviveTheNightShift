local map = workspace.Map
local L = game.Lighting
for _, f in map.Lights:GetChildren() do
	local l = f:FindFirstChildOfClass("PointLight")
	if l then
		local small = f.Name == "BackRoomLight" or f.Name == "BathroomLight"
		local b = small and 0.8 or 1.0
		l.Brightness = b l.Range = 32
		f:SetAttribute("BaseBrightness", b)
	end
end
L.Ambient = Color3.fromRGB(26, 28, 30)
L.OutdoorAmbient = Color3.fromRGB(40, 44, 60)
L.ExposureCompensation = 0.1
L.Brightness = 1
L.ColorCorrection.Contrast = 0.12 L.ColorCorrection.Brightness = 0.02
L.Atmosphere.Density = 0.25
for _, p in map.Building:GetChildren() do
	if p.MaterialVariant == "GrimyWall" then p.Color = Color3.fromRGB(190, 185, 170)
	elseif p.Name == "Floor" then p.Color = Color3.fromRGB(175, 175, 168)
	elseif p.Name == "Ceiling" or p.Name == "RearCeiling" then p.Color = Color3.fromRGB(185, 185, 178) end
end
for _, c in map.Detail.Decor:GetChildren() do
	local s = c:FindFirstChildOfClass("SpotLight") if s then s.Brightness = 2.6 s.Range = 34 end
end
local rem = game.ReplicatedStorage.Remotes
if not rem:FindFirstChild("Look") then local e = Instance.new("UnreliableRemoteEvent") e.Name = "Look" e.Parent = rem end
if not rem:FindFirstChild("Caught") then local e = Instance.new("RemoteEvent") e.Name = "Caught" e.Parent = rem end
map.Zones.Aisle4Zone.CanQuery = false
return "ok"