local out = {}
for _, c in workspace:GetChildren() do
	if c.Name ~= "Map" and c.Name ~= "Baseplate" and c.Name ~= "Camera" and c.Name ~= "Terrain" then
		local size, pos = "", ""
		if c:IsA("Model") then local cf, s = c:GetBoundingBox() size = tostring(s) pos = tostring(cf.Position) elseif c:IsA("BasePart") then size = tostring(c.Size) pos = tostring(c.Position) end
		local kids = {}
		for _, d in c:GetDescendants() do if d:IsA("BasePart") then table.insert(kids, d.ClassName .. ":" .. d.Name:sub(1, 20)) end end
		table.insert(out, string.format("%s [%s] %q size=%s pos=%s tags=%s parts=%s", c.ClassName, #c:GetDescendants(), c.Name:sub(1, 45), size, pos, table.concat(c:GetTags(), ","), table.concat(kids, ";")))
	end
end
return table.concat(out, "\n")