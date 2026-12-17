local M = Enum.Material
local out = {}
for _, v in game.MaterialService:GetDescendants() do
	if v:IsA("MaterialVariant") then
		table.insert(out, v.Name .. " spt=" .. v.StudsPerTile)
		if v.Name == "StoreFloorVinyl" then v.StudsPerTile = 8 elseif v.Name == "StoreWallPaint" then v.StudsPerTile = 14 elseif v.Name == "StoreCeiling" then v.StudsPerTile = 8 end
	end
end
local n = 0
for _, p in workspace.Map.Building:GetChildren() do
	if p.MaterialVariant == "StoreWall" then p.Material = M.Plaster p.MaterialVariant = "StoreWallPaint" p.Color = Color3.fromRGB(205, 200, 185) n += 1
	elseif p.Name == "Floor" then p.MaterialVariant = "StoreFloorVinyl" p.Color = Color3.fromRGB(205, 205, 198) p.Reflectance = 0.1 end
end
local names = { gondola = "ShelfMesh", cardboard = "BoxesMesh", toilet = "ToiletMesh", sink = "SinkMesh", sedan = "CarMesh", ["ice merch"] = "IceMesh" }
for _, c in workspace:GetChildren() do
	if c:IsA("Model") and c:HasTag("AssistantAIGeneratedAsset") then
		for k, v in names do if c.Name:find(k) then c.Name = v end end
		c.Parent = workspace.Staging
	end
end
for _, c in workspace.Staging:GetChildren() do
	local _, s = c:GetBoundingBox()
	table.insert(out, string.format("%s %.1f x %.1f x %.1f", c.Name, s.X, s.Y, s.Z))
end
return n .. " walls\n" .. table.concat(out, "\n")