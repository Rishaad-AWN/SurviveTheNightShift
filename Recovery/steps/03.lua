local L = game.Lighting
local out = {"Map=" .. tostring(workspace:FindFirstChild("Map") and #workspace.Map:GetDescendants()), "scripts=" .. #game.ServerScriptService.Systems:GetChildren(),
	string.format("Ambient=%s Outdoor=%s Bright=%s Exposure=%s EnvDiff=%s EnvSpec=%s Fog=%s/%s", tostring(L.Ambient), tostring(L.OutdoorAmbient), L.Brightness, L.ExposureCompensation, L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale, L.FogStart, L.FogEnd)}
for _, c in L:GetChildren() do
	local s = c.ClassName .. " " .. c.Name
	if c:IsA("Atmosphere") then s ..= string.format(" density=%s haze=%s glare=%s color=%s", c.Density, c.Haze, c.Glare, tostring(c.Color)) end
	if c:IsA("ColorCorrectionEffect") then s ..= string.format(" b=%s c=%s s=%s tint=%s", c.Brightness, c.Contrast, c.Saturation, tostring(c.TintColor)) end
	if c:IsA("BloomEffect") then s ..= string.format(" i=%s size=%s thr=%s", c.Intensity, c.Size, c.Threshold) end
	table.insert(out, s)
end
return table.concat(out, "\n")