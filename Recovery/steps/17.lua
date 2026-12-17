local map = workspace.Map
local L = game.Lighting
for _, p in map.Building:GetChildren() do
	if p.Name == "FrontGlass" then p.Transparency = 0.88 p.Reflectance = 0.08 end
	if p.Name == "FrontDoor" then p.Transparency = 0.9 end
end
L.Atmosphere.Density = 0.3 L.Atmosphere.Haze = 1.6
L.OutdoorAmbient = Color3.fromRGB(22, 24, 36)
-- canopy lights over the sidewalk (always on)
for _, c in map.Detail.Decor:GetChildren() do if c.Name == "CanopyLight" then c:Destroy() end end
for _, x in {-20, -7, 7, 20} do
	local p = Instance.new("Part") p.Name = "CanopyLight" p.Size = Vector3.new(2.5, 0.2, 0.8) p.Position = Vector3.new(x, 11.9, 23.4)
	p.Material = Enum.Material.Neon p.Color = Color3.fromRGB(255, 235, 200) p.Anchored = true p.CanCollide = false p.CastShadow = false
	local s = Instance.new("SpotLight") s.Face = Enum.NormalId.Bottom s.Angle = 110 s.Range = 26 s.Brightness = 1.6 s.Color = Color3.fromRGB(255, 225, 180) s.Shadows = true s.Parent = p
	p.Parent = map.Detail.Decor
end
P = nil
local canopy = Instance.new("Part") canopy.Name = "CanopyLight" canopy.Size = Vector3.new(62, 0.4, 4) canopy.Position = Vector3.new(0, 12.2, 24.3)
canopy.Color = Color3.fromRGB(60, 60, 62) canopy.Material = Enum.Material.Metal canopy.Anchored = true canopy.Parent = map.Detail.Decor
local lamp = map.Lights.StreetLamp
local sl = lamp:FindFirstChildOfClass("SpotLight")
sl.Enabled = true sl.Brightness = 4 sl.Range = 60 sl.Angle = 120
lamp.Material = Enum.Material.Neon
lamp:SetAttribute("BaseBrightness", 4)
return "ok"