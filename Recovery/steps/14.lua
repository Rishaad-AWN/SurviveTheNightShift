local map = workspace.Map
local props, detail = map.Props, map.Detail
local staging = workspace.Staging
local old = map:FindFirstChild("Models") if old then old:Destroy() end
local models = Instance.new("Folder") models.Name = "Models"

local function tpl(name) return staging[name]:FindFirstChildWhichIsA("MeshPart", true) end
-- place a copy: centre position, yaw in degrees (fronts face -Z at yaw 0), size
local function place(name, pos, yaw, size, opts)
	opts = opts or {}
	local p = tpl(name):Clone()
	p.Name = name:gsub("Mesh", "")
	p.Anchored = true
	p.Size = size
	p.CFrame = CFrame.new(pos) * CFrame.Angles(0, math.rad(yaw), 0)
	p.CanCollide = opts.collide or false
	if not opts.collide then p.CanQuery = false p.CanTouch = false end
	if opts.collide then p.CollisionFidelity = Enum.CollisionFidelity.Box end
	if opts.color then p.Color = opts.color end
	p.Parent = models
	return p
end
local function hide(part, size, pos)
	part.Transparency = 1
	if size then part.Size = size end
	if pos then part.Position = pos end
	for _, c in part:GetChildren() do if c:IsA("Decal") or c:IsA("Texture") then c:Destroy() end end
end

-- remove grey-box visuals
detail.Products:ClearAllChildren()
for _, d in detail.Decor:GetChildren() do
	local n = d.Name
	if n == "ShelfBoard" or n == "ShelfCap" or n:find("^Fridge") or n == "CounterTop" or n == "StockBox" or n == "DumpsterLid" then d:Destroy() end
end
for _, n in {"Desk", "Sink", "Toilet"} do local o = props:FindFirstChild(n) if o then o:Destroy() end end

-- shelves: back-to-back units, 3 per row
local SH = Vector3.new(6.6, 6.4, 1.6)
local DUSTY = Color3.fromRGB(105, 105, 110)
for i, x in {-8, 0, 8, 16} do
	for _, z in {-10.6, -4, 2.6} do
		place("ShelfMesh", Vector3.new(x + 0.8, 0.2 + SH.Y / 2, z), -90, SH, { color = i == 4 and DUSTY or nil })
		place("ShelfMesh", Vector3.new(x - 0.8, 0.2 + SH.Y / 2, z), 90, SH)
	end
	hide(props["Shelf" .. i], Vector3.new(3.2, 6.4, 19.8), Vector3.new(x, 3.4, -4))
end
for _, z in {-10.6, -4, 2.6} do place("ShelfMesh", Vector3.new(28.7, 0.2 + SH.Y / 2, z), 90, SH, { color = DUSTY }) end
hide(props.Shelf5, Vector3.new(1.6, 6.4, 19.8), Vector3.new(28.7, 3.4, -4))
-- restock: the box goes on top of the unit; the prompt sits on the shelf face
for _, spot in detail.TaskSpots:GetChildren() do
	if spot:HasTag("RestockSpot") then
		local sx = math.round(spot.Position.X / 8) * 8
		local side = spot.Position.X > sx and 1 or -1
		spot.Position = Vector3.new(sx + side * 1.7, 3.2, spot.Position.Z)
		local s = spot.Stock
		s.Size = Vector3.new(1.3, 1, 1.9) s.Material = Enum.Material.Cardboard s.Color = Color3.fromRGB(150, 115, 75)
		s.Position = Vector3.new(sx + side * 0.8, 7.1, spot.Position.Z)
	end
end

-- fridge wall
for _, x in {-25, -19, -13} do place("FridgeMesh", Vector3.new(x, 0.2 + 3.6, -20.15), 180, Vector3.new(6, 7.2, 2.7)) end
hide(props.Fridge, Vector3.new(18, 8, 2.7), Vector3.new(-19, 4.2, -20.15))
props.FridgeGlass.Transparency = 1 props.FridgeGlass.CanCollide = false props.FridgeGlass.Position = Vector3.new(-19, 4.2, -18.6)

-- counter, register, phone
for _, x in {-23.5, -18.5} do place("CounterMesh", Vector3.new(x, 0.2 + 1.65, 14), 0, Vector3.new(5, 3.3, 3.2)) end
hide(props.Counter, Vector3.new(10, 3.3, 3.2), Vector3.new(-21, 1.85, 14))
place("RegisterMesh", Vector3.new(-20.5, 3.5 + 0.95, 14.1), 180, Vector3.new(1.75, 1.9, 2.5))
place("PhoneMesh", Vector3.new(-24.6, 3.5 + 0.42, 14.3), 180, Vector3.new(1.3, 0.85, 1.2))
hide(props.Phone, Vector3.new(1.3, 0.85, 1.2), Vector3.new(-24.6, 3.92, 14.3))
-- register logic part becomes the small total display on a pole
local reg = props.Register
reg.Size = Vector3.new(1.5, 0.7, 0.12) reg.Position = Vector3.new(-22.3, 5.1, 14.4) reg.Color = Color3.fromRGB(15, 15, 15) reg.Transparency = 0
local pole = Instance.new("Part") pole.Name = "DisplayPole" pole.Size = Vector3.new(0.15, 1.3, 0.15) pole.Position = Vector3.new(-22.3, 4.15, 14.4)
pole.Color = Color3.fromRGB(25, 25, 25) pole.Anchored = true pole.CanCollide = false pole.Parent = models

-- back room
place("DeskMesh", Vector3.new(-27.7, 0.2 + 3, -28), -90, Vector3.new(4.7, 6, 3.45), { collide = true })
local cctv = props.CCTVMonitor
hide(cctv, Vector3.new(0.3, 1.6, 1.8), Vector3.new(-26.6, 5.3, -28)) cctv.CanCollide = false
if not cctv:FindFirstChildOfClass("PointLight") then
	local g = Instance.new("PointLight") g.Color = Color3.fromRGB(150, 190, 255) g.Range = 9 g.Brightness = 0.9 g.Parent = cctv
end
place("BoxesMesh", Vector3.new(-8, 0.2 + 2.7, -31), 0, Vector3.new(2.25, 5.4, 2.25), { collide = true })
place("BoxesMesh", Vector3.new(-11.2, 0.2 + 2, -31.6), 35, Vector3.new(1.7, 4, 1.7), { collide = true })
hide(detail.TaskSpots.StockPile, Vector3.new(2.25, 5.4, 2.25), Vector3.new(-8, 2.9, -31)) detail.TaskSpots.StockPile.CanCollide = false

-- bathroom
place("ToiletMesh", Vector3.new(6, 0.2 + 1.75, -32), 180, Vector3.new(1.9, 3.5, 3.2), { collide = true })
place("SinkMesh", Vector3.new(8, 3.1, -23.5), 0, Vector3.new(2.5, 2.2, 1.9), { collide = true })

-- trash can + dumpster
place("TrashCanMesh", Vector3.new(7, 0.2 + 1.4, 20.3), 0, Vector3.new(1.95, 2.8, 1.95))
local can = detail.TaskSpots.TrashCan
hide(can, Vector3.new(1.95, 2.8, 1.95), Vector3.new(7, 1.6, 20.3))
can.TrashBag.Size = Vector3.new(1.2, 0.3, 1.2) can.TrashBag.Position = Vector3.new(7, 2.7, 20.3)
place("Dumpster2Mesh", Vector3.new(-36, 2.3, 10), 90, Vector3.new(6, 4.6, 4.2))
hide(detail.TaskSpots.Dumpster, Vector3.new(4.2, 4.6, 6), Vector3.new(-36, 2.3, 10))

-- exterior set dressing
place("CarMesh", Vector3.new(-17, 2.4, 43), 200, Vector3.new(7, 4.8, 13.1), { collide = true })
place("IceMesh", Vector3.new(-17, 0.3 + 3, 23.95), 180, Vector3.new(3.8, 6, 2.9), { collide = true })

models.Parent = map
staging.Name = "PropTemplates"
staging.Parent = game.ServerStorage
game.Lighting.Ambient = Color3.fromRGB(6, 7, 9)
local tris = 0
return #models:GetChildren() .. " models placed"