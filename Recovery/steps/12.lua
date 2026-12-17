local names = { gondola = "ShelfMesh", cardboard = "BoxesMesh", toilet = "ToiletMesh", sink = "SinkMesh", sedan = "CarMesh", ["ice merch"] = "IceMesh" }
for _, c in workspace:GetChildren() do
	if c:IsA("Model") and c:HasTag("AssistantAIGeneratedAsset") then
		for k, v in names do if c.Name:find(k) then c.Name = v end end
		c.Parent = workspace.Staging
	end
end
local x = -24
local out = {}
local list = workspace.Staging:GetChildren()
table.sort(list, function(a, b) return a.Name < b.Name end)
for _, c in list do
	for _, d in c:GetDescendants() do if d:IsA("BasePart") then d.Anchored = true end end
	local _, s = c:GetBoundingBox()
	c:PivotTo(CFrame.new(x + s.X / 2, s.Y / 2, 44))
	table.insert(out, string.format("%s x=%.1f  %.1f x %.1f x %.1f", c.Name, x + s.X / 2, s.X, s.Y, s.Z))
	x += s.X + 1.2
end
game.Lighting.Ambient = Color3.fromRGB(190, 190, 190)
local wp = false
for _, v in game.MaterialService:GetDescendants() do if v.Name == "StoreWallPaint" then wp = true v.StudsPerTile = 14 end end
return table.concat(out, "\n") .. "\nwallpaint variant exists=" .. tostring(wp)