local names = { ["cash regi"] = "RegisterMesh", ["drinks r"] = "FridgeMesh", ["checkout"] = "CounterMesh", ["garbage dump"] = "DumpsterMesh", ["trash can"] = "TrashCanMesh", ["swing%-top"] = "TrashCanMesh", ["telephone"] = "PhoneMesh", ["landline"] = "PhoneMesh", ["office desk"] = "DeskMesh", ["cardboard"] = "BoxesMesh", ["gondola"] = "ShelfMesh" }
local staging = workspace:FindFirstChild("Staging") or Instance.new("Folder") staging.Name = "Staging" staging.Parent = workspace
local x = -12
local out = {}
for _, c in workspace:GetChildren() do
	if c:IsA("Model") and c:HasTag("AssistantAIGeneratedAsset") then
		for k, v in names do if c.Name:find(k) then c.Name = v end end
		local _, s = c:GetBoundingBox()
		c:PivotTo(CFrame.new(x + s.X / 2, s.Y / 2 + 0.2, 16))
		x += s.X + 1.5
		c.Parent = staging
		local mp = c:FindFirstChildWhichIsA("MeshPart", true)
		table.insert(out, c.Name .. " tris? fidelity=" .. tostring(mp.RenderFidelity) .. " anchored=" .. tostring(mp.Anchored) .. " surfApp=" .. tostring(mp:FindFirstChildOfClass("SurfaceAppearance") ~= nil) .. " tex=" .. tostring(mp.TextureID ~= ""))
	end
end
return table.concat(out, "\n")