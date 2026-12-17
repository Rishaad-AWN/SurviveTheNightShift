local names = { sink = "SinkMesh", sedan = "CarMesh", ["ice merch"] = "IceMesh", ["commercial dumpster"] = "Dumpster2Mesh" }
local out = {}
local x = 20
for _, c in workspace:GetChildren() do
	if c:IsA("Model") and c:HasTag("AssistantAIGeneratedAsset") then
		for k, v in names do if c.Name:find(k) then c.Name = v end end
		for _, d in c:GetDescendants() do if d:IsA("BasePart") then d.Anchored = true end end
		local _, s = c:GetBoundingBox()
		c:PivotTo(CFrame.new(x + s.X / 2, s.Y / 2, 44))
		x += s.X + 1.5
		c.Parent = workspace.Staging
		table.insert(out, string.format("%s %.1f x %.1f x %.1f", c.Name, s.X, s.Y, s.Z))
	end
end
return table.concat(out, "\n")