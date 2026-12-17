local map = workspace.Map
local found = {}
for _, v in game.MaterialService:GetDescendants() do
	if v:IsA("MaterialVariant") and (v.Name == "GrimyWall" or v.Name == "StoreFloorVinyl" or v.Name == "StoreWallPaint") then
		table.insert(found, v.Name .. ":" .. v.BaseMaterial.Name .. " color=" .. tostring(v.ColorMap ~= ""))
		if v.Name == "GrimyWall" then v.StudsPerTile = 16 end
		if v.Name == "StoreFloorVinyl" then v.StudsPerTile = 6 end
	end
end
local n = 0
for _, p in map.Building:GetChildren() do
	if p.MaterialVariant == "StoreWallPaint" then p.Material = Enum.Material.Plaster p.MaterialVariant = "GrimyWall" p.Color = Color3.fromRGB(215, 210, 195) n += 1 end
end
-- omni shadow lights so the ceiling and upper walls are lit too
for _, f in map.Lights:GetChildren() do
	if f.Name ~= "StreetLamp" then
		for _, c in f:GetChildren() do if c:IsA("Light") then c:Destroy() end end
		local small = f.Name == "BackRoomLight" or f.Name == "BathroomLight"
		local b = small and 1.1 or 1.35
		local l = Instance.new("PointLight")
		l.Range = 30 l.Brightness = b l.Shadows = true l.Color = Color3.fromRGB(214, 236, 220)
		l.Enabled = not f:GetAttribute("Broken")
		l.Parent = f
		f:SetAttribute("BaseBrightness", b)
		f.CastShadow = false
		f.Position = Vector3.new(f.Position.X, 11.45, f.Position.Z)
		-- fixture housing
		if not f:FindFirstChild("Housing") then
			local h = Instance.new("Part") h.Name = "Housing" h.Size = Vector3.new(6.4, 0.4, 2) h.Position = f.Position + Vector3.new(0, 0.35, 0)
			h.Color = Color3.fromRGB(190, 190, 185) h.Material = Enum.Material.Metal h.Anchored = true h.CanCollide = false h.CastShadow = false h.Parent = f
		end
	end
end
return n .. " walls; " .. table.concat(found, " | ")