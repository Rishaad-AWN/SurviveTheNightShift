local SS = game.ServerStorage
local lib = SS.BlenderModels
local more = { Toilet = 108383063477149, Sink = 75957319460692, LightHousing = 100006874230638, StreetLamp = 122647246876100, Bollard = 124673457780231, MopBucket = 127622803507326, StorageRack = 137826997994339, WetFloorSign = 77095521990649 }
local out = {}
for name, id in more do
	local ok, res = pcall(function() return game:GetObjects("rbxassetid://" .. id) end)
	local mp = ok and res[1] and (res[1]:IsA("MeshPart") and res[1] or res[1]:FindFirstChildWhichIsA("MeshPart", true))
	if mp then local old = lib:FindFirstChild(name) if old then old:Destroy() end mp.Name = name mp.Anchored = true mp.Parent = lib
	else table.insert(out, name .. " FAILED") end
	task.wait()
end
local okS, resS = pcall(function() return game:GetObjects("rbxassetid://112505585513033") end)
local TEX = {}
if okS then for _, d in resS[1]:GetDescendants() do if d:IsA("MeshPart") then TEX[d.Name:gsub("Surf_", "")] = d.TextureID end end
	if resS[1]:IsA("MeshPart") then TEX[resS[1].Name:gsub("Surf_", "")] = resS[1].TextureID end end
for k, v in TEX do table.insert(out, "tex " .. k .. "=" .. v) end

-- Blender bounding boxes: minx,miny,minz,maxx,maxy,maxz (Blender axes: x right, y back, z up)
local BB = {
	Bollard = {-0.37, -0.352, 0, 0.37, 0.352, 3.1}, Boxes = {-1.119, -1.13, 0, 1.219, 1.13, 5}, Car = {-3.75, -6.75, -0.3, 3.75, 6.75, 4.7},
	Counter = {-5.1, -2, 0, 5.1, 1.6, 3.3}, Desk = {-2.35, -1.7, 0, 2.35, 1.7, 5.3}, Dumpster = {-3.3, -2.05, 0, 3.3, 2, 4.4},
	Fridge = {-3, -1.55, 0, 3, 1.35, 7.2}, IceFreezer = {-1.9, -1.6, 0, 1.9, 1.45, 6}, LightHousing = {-3.2, -1, 0, 3.2, 1, 0.5},
	MopBucket = {-0.84, -1.05, 0, 0.84, 1.05, 5.2}, Phone = {-0.65, -0.6, 0, 0.65, 0.6, 0.82}, Register = {-0.875, -1.3, 0, 0.875, 1.25, 1.9},
	ShelfA = {-3.3, -0.8, 0, 3.3, 0.8, 6.4}, ShelfB = {-3.3, -0.8, 0, 3.3, 0.8, 6.4}, Sink = {-1.25, -0.95, 0, 1.25, 0.95, 2.52},
	StorageRack = {-3.95, -0.75, 0, 4.566, 0.75, 7}, StreetLamp = {-0.75, -5.9, 0, 0.75, 0.55, 17.7}, Toilet = {-0.92, -1.416, 0, 0.92, 1.65, 3.45},
	TrashCan = {-0.98, -0.955, 0, 0.98, 0.955, 2.8}, WetFloorSign = {-0.6, -0.5, 0, 0.6, 0.5, 2.4},
}
local map = workspace.Map
for _, n in {"Models", "Blender"} do local o = map:FindFirstChild(n) if o then o:Destroy() end end
local folder = Instance.new("Folder") folder.Name = "Blender"
-- origin = where the Blender origin (floor centre) goes; front faces -Z at yaw 0. Blender (x,y,z) -> Roblox (-x, z, y).
local function place(name, origin, yaw, opts)
	opts = opts or {}
	local b = BB[name]
	local k = opts.scale or 1
	local p = lib[name]:Clone()
	p.Size = Vector3.new(b[4] - b[1], b[6] - b[3], b[5] - b[2]) * k
	local centre = Vector3.new(-(b[1] + b[4]) / 2, (b[3] + b[6]) / 2, (b[2] + b[5]) / 2) * k
	p.CFrame = CFrame.new(origin) * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.new(centre)
	p.Anchored = true
	p.CanCollide = opts.collide or false
	if opts.collide then p.CollisionFidelity = Enum.CollisionFidelity.Box else p.CanQuery = false p.CanTouch = false end
	if opts.color then p.Color = opts.color end
	if opts.noShadow then p.CastShadow = false end
	p.Material = Enum.Material.SmoothPlastic
	p.Parent = folder
	return p
end
local props, detail = map.Props, map.Detail
local function gone(parent, names) for _, c in parent:GetChildren() do if table.find(names, c.Name) then c:Destroy() end end end

-- shelves
local DUSTY = Color3.fromRGB(110, 110, 116)
local n = 0
for i, x in {-8, 0, 8, 16} do
	for _, z in {-10.6, -4, 2.6} do
		n += 1
		place(n % 2 == 0 and "ShelfA" or "ShelfB", Vector3.new(x + 0.8, 0.2, z), -90, { color = i == 4 and DUSTY or nil })
		place(n % 2 == 0 and "ShelfB" or "ShelfA", Vector3.new(x - 0.8, 0.2, z), 90)
	end
end
for j, z in {-10.6, -4, 2.6} do place(j % 2 == 0 and "ShelfA" or "ShelfB", Vector3.new(28.7, 0.2, z), 90, { color = DUSTY }) end
-- fridges on the left wall, facing +X
for _, z in {-18.4, -12.4, -6.4} do place("Fridge", Vector3.new(-28.15, 0.2, z), -90) end
-- counter, register, phone
place("Counter", Vector3.new(-21, 0.2, 14), 0)
place("Register", Vector3.new(-20.5, 3.5, 14.1), 180)
place("Phone", Vector3.new(-24.6, 3.5, 14.3), 180)
local reg = props.Register
reg.Size = Vector3.new(1.2, 0.34, 0.05) reg.Position = Vector3.new(-20.5, 5.2, 13.69) reg.Color = Color3.fromRGB(8, 14, 10) reg.Transparency = 0 reg.CanCollide = false
-- back room
place("Desk", Vector3.new(-27.8, 0.2, -28), -90, { collide = true })
props.CCTVMonitor.Position = Vector3.new(-26.6, 4.5, -27.8)
place("Boxes", Vector3.new(-8, 0.2, -31), 0, { collide = true })
place("Boxes", Vector3.new(-11.2, 0.2, -31.6), 35, { collide = true, scale = 0.75 })
place("StorageRack", Vector3.new(-15.5, 0.2, -32.7), 0, { collide = true })
place("MopBucket", Vector3.new(-6, 0.2, -24.8), 20, { collide = true })
gone(detail.Decor, {"StorageRack", "MopBucket", "MopHandle", "Bollard", "Housing"})
-- bathroom
place("Toilet", Vector3.new(6, 0.2, -31.8), 180, { collide = true })
place("Sink", Vector3.new(8, 0.2, -23.45), 0, { collide = true })
-- bin + dumpster (logic parts stay as invisible colliders / prompt anchors)
place("TrashCan", Vector3.new(7, 0.2, 20.3), 0)
place("Dumpster", Vector3.new(-36, 0.2, 10), 180)
local d = detail.TaskSpots.Dumpster d.Size = Vector3.new(6.6, 4.4, 4.05) d.Position = Vector3.new(-36, 2.4, 10)
-- exterior
place("Car", Vector3.new(-17, 0.05, 43), 200, { collide = true })
place("IceFreezer", Vector3.new(-17, 0.3, 23.95), 180, { collide = true })
for _, x in {-13, -7, 7, 13} do place("Bollard", Vector3.new(x, 0.3, 28.4), 0, { collide = true }) end
place("WetFloorSign", Vector3.new(4, 0.2, 16.5), 25, { collide = true })
place("StreetLamp", Vector3.new(20, 0, 55), 0, { collide = true })
gone(props, {"StreetPole", "StreetArm"})
local lamp = map.Lights.StreetLamp lamp.Size = Vector3.new(1.2, 0.1, 2.4) lamp.Position = Vector3.new(20, 17.18, 50.4)
-- ceiling light housings
for _, f in map.Lights:GetChildren() do
	if f.Name ~= "StreetLamp" then
		for _, c in f:GetChildren() do if c.Name == "Housing" then c:Destroy() end end
		place("LightHousing", Vector3.new(f.Position.X, 11.5, f.Position.Z), 0, { noShadow = true })
	end
end
folder.Parent = map

-- ===== building surfaces: Blender textures on plain parts =====
local function tex(part, face, id, u, v)
	local t = Instance.new("Texture") t.Name = "BlenderTex" t.Face = face t.Texture = id t.StudsPerTileU = u t.StudsPerTileV = v t.Parent = part
end
local function clear(part) for _, c in part:GetChildren() do if c:IsA("Texture") then c:Destroy() end end part.MaterialVariant = "" part.Material = Enum.Material.SmoothPlastic end
local SIDES = { Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right }
local walls = 0
for _, p in map.Building:GetChildren() do
	if p.Name == "Floor" then clear(p) p.Color = Color3.fromRGB(172, 168, 156) p.Reflectance = 0.06 tex(p, Enum.NormalId.Top, TEX.floor, 16, 16)
	elseif p.Name == "RearFloor" then clear(p) p.Color = Color3.fromRGB(130, 128, 122) p.Reflectance = 0 tex(p, Enum.NormalId.Top, TEX.concrete, 14, 14)
	elseif p.Name == "Ceiling" or p.Name == "RearCeiling" then clear(p) p.Color = Color3.fromRGB(204, 202, 192) tex(p, Enum.NormalId.Bottom, TEX.ceiling, 8, 8)
	elseif p.MaterialVariant == "GrimyWall" or p.MaterialVariant == "StoreWall" or p.MaterialVariant == "StoreWallPaint" or (p:FindFirstChild("BlenderTex") and p.Name:find("Wall")) then
		clear(p) p.Color = Color3.fromRGB(198, 192, 174)
		for _, f in SIDES do tex(p, f, TEX.wall, 16, 12) end
		walls += 1
	end
end
local base = workspace:FindFirstChild("Baseplate")
if base then clear(base) base.Color = Color3.fromRGB(46, 46, 50) base.Reflectance = 0.08 tex(base, Enum.NormalId.Top, TEX.asphalt, 24, 24) end
local side = detail.Decor:FindFirstChild("Sidewalk")
if side then clear(side) side.Color = Color3.fromRGB(130, 128, 122) tex(side, Enum.NormalId.Top, TEX.concrete, 14, 14) tex(side, Enum.NormalId.Back, TEX.concrete, 14, 14) end

-- ===== remove everything Roblox generated =====
for _, n2 in {"PropTemplates"} do local o = SS:FindFirstChild(n2) if o then o:Destroy() end end
for _, n2 in {"ShelfRetex", "Staging"} do local o = workspace:FindFirstChild(n2) if o then o:Destroy() end end
local removed = 0
for _, v in game.MaterialService:GetChildren() do v:Destroy() removed += 1 end
local leftover = 0
for _, dsc in workspace:GetDescendants() do if dsc:HasTag("AssistantAIGeneratedAsset") then leftover += 1 end end
game.Lighting.Ambient = Color3.fromRGB(26, 28, 30)
table.insert(out, string.format("placed=%d walls=%d materialFoldersRemoved=%d generatedLeft=%d", #folder:GetChildren(), walls, removed, leftover))
return table.concat(out, "\n")