local ids = { ShelfB = 102888448705874, Counter = 108924985303516, Register = 97058021485225, Phone = 90958034949445, Desk = 88382236297045, Boxes = 137592665903194, TrashCan = 121756606836691, IceFreezer = 104571232173026, Dumpster = 80321933377310, Car = 94500730122898, Fridge = 92760144703010 }
local SS = game.ServerStorage
local lib = SS:FindFirstChild("BlenderModels") or Instance.new("Folder") lib.Name = "BlenderModels" lib.Parent = SS
local out = {}
for name, id in ids do
	local ok, res = pcall(function() return game:GetObjects("rbxassetid://" .. id) end)
	if ok and res[1] then
		local mp = res[1]:IsA("MeshPart") and res[1] or res[1]:FindFirstChildWhichIsA("MeshPart", true)
		if mp then
			local old = lib:FindFirstChild(name) if old then old:Destroy() end
			mp.Name = name mp.Anchored = true mp.Parent = lib
			table.insert(out, name .. " " .. tostring(mp.Size) .. " tex=" .. mp.TextureID)
		else table.insert(out, name .. " no meshpart") end
	else table.insert(out, name .. " FAILED " .. tostring(res)) end
	task.wait()
end
-- the shelf inserted earlier
local a = workspace:FindFirstChild("BL_ShelfA")
if a then local mp = a:FindFirstChildWhichIsA("MeshPart", true) mp.Name = "ShelfA" mp.Parent = lib a:Destroy() table.insert(out, "ShelfA moved") end
return table.concat(out, "\n")