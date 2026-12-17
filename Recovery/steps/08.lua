local L = game.Lighting
local map = workspace.Map
-- fixtures: downward shadow-casting tube light instead of a flat omni light
for _, f in map.Lights:GetChildren() do
	if f.Name ~= "StreetLamp" then
		for _, c in f:GetChildren() do if c:IsA("Light") then c:Destroy() end end
		local small = f.Name == "BackRoomLight" or f.Name == "BathroomLight"
		local b = small and 1.4 or 1.8
		local l = Instance.new("SurfaceLight")
		l.Face = Enum.NormalId.Bottom l.Angle = 150 l.Range = 26 l.Brightness = b l.Shadows = true
		l.Color = Color3.fromRGB(214, 236, 220)
		l.Enabled = not f:GetAttribute("Broken")
		l.Parent = f
		f:SetAttribute("BaseBrightness", b)
		if not f:GetAttribute("Broken") then f.Color = Color3.fromRGB(235, 250, 240) end
	end
end
-- no sky light leaking indoors, deep blacks, soft glow
L.Ambient = Color3.fromRGB(6, 7, 9)
L.OutdoorAmbient = Color3.fromRGB(14, 16, 24)
L.EnvironmentDiffuseScale = 0
L.EnvironmentSpecularScale = 0.35
L.Brightness = 0.6
L.ExposureCompensation = 0.25
L.ShadowSoftness = 0.35
L.GlobalShadows = true
local cc = L.ColorCorrection
cc.Contrast = 0.22 cc.Saturation = -0.22 cc.Brightness = -0.02 cc.TintColor = Color3.fromRGB(226, 240, 232)
local bloom = L.Bloom
bloom.Intensity = 0.9 bloom.Size = 32 bloom.Threshold = 0.9
local dof = L:FindFirstChildOfClass("DepthOfFieldEffect") or Instance.new("DepthOfFieldEffect")
dof.FarIntensity = 0.22 dof.NearIntensity = 0 dof.FocusDistance = 25 dof.InFocusRadius = 35 dof.Parent = L
local at = L.Atmosphere
at.Density = 0.42 at.Haze = 2.2 at.Glare = 0 at.Offset = 0 at.Color = Color3.fromRGB(28, 30, 40) at.Decay = Color3.fromRGB(10, 12, 18)
-- wet-looking asphalt
local base = workspace:FindFirstChild("Baseplate")
if base then base.Reflectance = 0.12 base.Color = Color3.fromRGB(38, 38, 42) end
local out = {}
for _, p in {"LightingStyle", "PrioritizeLightingQuality"} do
	local ok, v = pcall(function() return L[p] end)
	table.insert(out, p .. "=" .. tostring(ok and v or "unreadable"))
end
return table.concat(out, " ")