local m = workspace.BL_ShelfA
local out = {}
for _, d in m:GetDescendants() do
	local s = d.ClassName .. " " .. d.Name
	if d:IsA("MeshPart") then s ..= string.format(" size=%s tex=%s meshId=%s anchored=%s", tostring(d.Size), d.TextureID, d.MeshId, tostring(d.Anchored)) end
	if d:IsA("SurfaceAppearance") then s ..= " color=" .. d.ColorMap end
	table.insert(out, s)
end
local cf, size = m:GetBoundingBox()
m:PivotTo(CFrame.new(0, size.Y / 2 + 0.3, 34))
for _, d in m:GetDescendants() do if d:IsA("BasePart") then d.Anchored = true end end
game.Lighting.Ambient = Color3.fromRGB(190, 190, 190)
return table.concat(out, "\n") .. "\nbbox=" .. tostring(size)