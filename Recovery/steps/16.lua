local map = workspace.Map
for _, f in map.Lights:GetChildren() do
	local l = f:FindFirstChildOfClass("PointLight")
	if l then
		local small = f.Name == "BackRoomLight" or f.Name == "BathroomLight"
		local b = small and 0.45 or 0.55
		l.Brightness = b l.Range = 26 l.Color = Color3.fromRGB(205, 232, 214)
		f:SetAttribute("BaseBrightness", b)
	end
end
game.Lighting.ExposureCompensation = -0.15
for _, p in map.Building:GetChildren() do
	if p.MaterialVariant == "GrimyWall" then p.Color = Color3.fromRGB(168, 163, 148)
	elseif p.Name == "Floor" then p.Color = Color3.fromRGB(150, 150, 142) p.Reflectance = 0.04
	elseif p.Name == "Ceiling" or p.Name == "RearCeiling" then p.Color = Color3.fromRGB(150, 150, 142) end
end
return map.Building.Floor.Material.Name .. "/" .. map.Building.Floor.MaterialVariant