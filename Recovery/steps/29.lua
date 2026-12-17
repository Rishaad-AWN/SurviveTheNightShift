local L = game.Lighting
local map = workspace.Map
for _, f in map.Lights:GetChildren() do
	local l = f:FindFirstChildOfClass("PointLight")
	if l then
		local small = f.Name == "BackRoomLight" or f.Name == "BathroomLight"
		local b = small and 0.55 or 0.7
		l.Brightness = b l.Range = 30 l.Shadows = true
		f:SetAttribute("BaseBrightness", b)
	end
end
L.ExposureCompensation = -0.25
L.Ambient = Color3.fromRGB(18, 20, 22)
L.Bloom.Intensity = 0.45 L.Bloom.Threshold = 1.3 L.Bloom.Size = 24
L.ColorCorrection.Contrast = 0.2 L.ColorCorrection.Saturation = -0.12 L.ColorCorrection.Brightness = 0
L.ShadowSoftness = 0.25
return "ok"