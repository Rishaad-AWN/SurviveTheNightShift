local RS = game:GetService("ReplicatedStorage")
local SSS = game:GetService("ServerScriptService")
local old = workspace:FindFirstChild("Map") if old then old:Destroy() end

local map = Instance.new("Folder") map.Name = "Map"
local function folder(n) local f = Instance.new("Folder") f.Name = n f.Parent = map return f end
local building, props, lights, zones = folder("Building"), folder("Props"), folder("Lights"), folder("Zones")

local WALL = Color3.fromRGB(150, 148, 135)
local function P(name, size, pos, color, mat, parent, tag)
	local p = Instance.new("Part")
	p.Name, p.Size, p.Position, p.Color, p.Material = name, size, pos, color, mat or Enum.Material.SmoothPlastic
	p.Anchored = true p.TopSurface = Enum.SurfaceType.Smooth p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	if tag then p:AddTag(tag) end
	return p
end
-- wall segment between two points (axis aligned), from y0 to y1
local function seg(name, x1, z1, x2, z2, y0, y1, color, mat)
	local sx, sz = math.max(math.abs(x2 - x1), 1), math.max(math.abs(z2 - z1), 1)
	return P(name, Vector3.new(sx, y1 - y0, sz), Vector3.new((x1 + x2) / 2, (y0 + y1) / 2, (z1 + z2) / 2), color or WALL, mat or Enum.Material.Concrete, building)
end

-- floors + ceilings
local TILE = Color3.fromRGB(170, 170, 160)
P("Floor", Vector3.new(60, 0.2, 44), Vector3.new(0, 0.1, 0), TILE, Enum.Material.Marble, building)
P("RearFloor", Vector3.new(40, 0.2, 12), Vector3.new(-10, 0.1, -28), Color3.fromRGB(110, 110, 105), Enum.Material.Concrete, building)
P("Ceiling", Vector3.new(61, 1, 45), Vector3.new(0, 12.5, 0), Color3.fromRGB(120, 120, 115), nil, building)
P("RearCeiling", Vector3.new(41, 1, 12), Vector3.new(-10, 12.5, -28.5), Color3.fromRGB(120, 120, 115), nil, building)

-- front wall (z=22): sill + glass + header each side, door gap x -4..4
for _, s in {{-30, -4}, {4, 30}} do
	seg("FrontSill", s[1], 22, s[2], 22, 0, 3)
	local g = seg("FrontGlass", s[1], 22, s[2], 22, 3, 9, Color3.fromRGB(160, 190, 200), Enum.Material.Glass)
	g.Transparency = 0.6 g.Size = Vector3.new(g.Size.X, 6, 0.3)
	seg("FrontHeader", s[1], 22, s[2], 22, 9, 12)
end
seg("DoorHeader", -4, 22, 4, 22, 8, 12)
-- side walls
seg("LeftWall", -30, -34, -30, 22, 0, 12)
seg("RightWall", 30, -22, 30, 22, 0, 12)
-- back wall (z=-22) with back room door (x -20..-16) and bathroom door (x 1..5)
seg("BackWall", -30, -22, -20, -22, 0, 12)
seg("BackWall", -16, -22, 1, -22, 0, 12)
seg("BackWall", 5, -22, 30, -22, 0, 12)
seg("BackRoomDoorHeader", -20, -22, -16, -22, 8, 12)
seg("BathroomDoorHeader", 1, -22, 5, -22, 8, 12)
-- rear strip: back room (x -30..-4) + bathroom (x -4..10)
seg("RearWall", -30, -34, 10, -34, 0, 12)
seg("RearSide", 10, -34, 10, -22, 0, 12)
seg("RearDivider", -4, -34, -4, -22, 0, 12)

-- front door: decorative for now (no collision); latch logic comes with Regular 3:33
local door = P("FrontDoor", Vector3.new(8, 8, 0.3), Vector3.new(0, 4, 22), Color3.fromRGB(160, 190, 200), Enum.Material.Glass, building, "FrontDoor")
door.Transparency = 0.7 door.CanCollide = false door:SetAttribute("Locked", false)

-- sign
local sign = P("Sign", Vector3.new(18, 3, 0.5), Vector3.new(0, 10.5, 22.8), Color3.fromRGB(15, 15, 15), nil, building)
local sg = Instance.new("SurfaceGui") sg.Face = Enum.NormalId.Back sg.LightInfluence = 0 sg.Brightness = 2 sg.CanvasSize = Vector2.new(900, 150) sg.Parent = sign
local tl = Instance.new("TextLabel") tl.Size = UDim2.fromScale(1, 1) tl.BackgroundTransparency = 1 tl.Text = "NiteOwl 24/7"
tl.TextColor3 = Color3.fromRGB(255, 205, 90) tl.Font = Enum.Font.GothamBlack tl.TextScaled = true tl.Parent = sg

-- shelves: aisles 1-3 between x -8/0/8/16, aisle 4 between x 16 and the wall shelf
local SHELF = Color3.fromRGB(95, 95, 100)
for i, x in {-8, 0, 8, 16, 28.5} do
	local s = P("Shelf" .. i, Vector3.new(2, 6, 20), Vector3.new(x, 3.2, -4), SHELF, Enum.Material.Metal, props, "Shelf")
end
local a4 = P("Aisle4Zone", Vector3.new(10.5, 8, 20), Vector3.new(22.25, 4.2, -4), Color3.new(1, 0, 0), nil, zones, "Aisle4")
a4.Transparency = 1 a4.CanCollide = false a4.CanQuery = false

-- register counter, register, phone
P("Counter", Vector3.new(10, 3, 3), Vector3.new(-21, 1.7, 14), Color3.fromRGB(70, 60, 50), Enum.Material.Wood, props)
P("Register", Vector3.new(2, 1.2, 2), Vector3.new(-21, 3.8, 14), Color3.fromRGB(40, 40, 45), nil, props, "Register")
P("Phone", Vector3.new(1, 0.5, 1.4), Vector3.new(-24.5, 3.45, 14), Color3.fromRGB(120, 25, 25), nil, props, "Phone")

-- drinks fridge on the back wall
local fr = P("Fridge", Vector3.new(18, 8, 2.5), Vector3.new(-19, 4.2, -20.2), Color3.fromRGB(35, 40, 45), Enum.Material.Metal, props, "Fridge")
local fg = P("FridgeGlass", Vector3.new(17, 7, 0.2), Vector3.new(-19, 4.2, -18.9), Color3.fromRGB(150, 200, 220), Enum.Material.Glass, props)
fg.Transparency = 0.5
local fl = Instance.new("SurfaceLight") fl.Face = Enum.NormalId.Back fl.Color = Color3.fromRGB(150, 200, 255) fl.Brightness = 0.6 fl.Range = 10 fl.Parent = fg

-- back room: desk + CCTV monitor
P("Desk", Vector3.new(3, 3, 6), Vector3.new(-27.5, 1.7, -28), Color3.fromRGB(70, 60, 50), Enum.Material.Wood, props)
local cctv = P("CCTVMonitor", Vector3.new(0.5, 2.5, 3.5), Vector3.new(-28, 4.45, -28), Color3.fromRGB(20, 30, 45), Enum.Material.Neon, props, "CCTV")
-- bathroom: sink + stall block so the room reads as a bathroom
P("Sink", Vector3.new(2.5, 3, 2), Vector3.new(8, 1.7, -24.5), Color3.fromRGB(200, 200, 195), nil, props)
P("Toilet", Vector3.new(2, 2, 3), Vector3.new(6, 1.2, -31.5), Color3.fromRGB(200, 200, 195), nil, props)

-- ceiling lights
local function fixture(name, pos, zone, opts)
	opts = opts or {}
	local f = P(name, Vector3.new(6, 0.3, 1.5), pos, Color3.fromRGB(225, 240, 230), Enum.Material.Neon, lights, "Light")
	f.CanCollide = false
	f:SetAttribute("Zone", zone) f:SetAttribute("BaseBrightness", opts.b or 0.9)
	if opts.broken then f:SetAttribute("Broken", true) f.Material = Enum.Material.SmoothPlastic f.Color = Color3.fromRGB(90, 90, 90) end
	if opts.flicker then f:SetAttribute("Flicker", true) end
	local l = Instance.new("PointLight") l.Range = 20 l.Brightness = opts.b or 0.9 l.Color = Color3.fromRGB(220, 235, 225)
	l.Shadows = opts.shadows or false l.Enabled = not opts.broken l.Parent = f
	return f
end
for i, x in {-4, 4, 12} do
	fixture("Aisle" .. i .. "LightA", Vector3.new(x, 11.8, -9), "Aisle" .. i)
	fixture("Aisle" .. i .. "LightB", Vector3.new(x, 11.8, 1), "Aisle" .. i, {flicker = i == 3})
end
fixture("Aisle4Light", Vector3.new(22, 11.8, -4), "Aisle4", {broken = true})
fixture("RegisterLight", Vector3.new(-21, 11.8, 14), "Front")
fixture("EntranceLight", Vector3.new(0, 11.8, 14), "Front")
fixture("FrontRightLight", Vector3.new(18, 11.8, 14), "Front")
fixture("FridgeAreaLight", Vector3.new(-19, 11.8, -8), "Fridge")
fixture("BackRoomLight", Vector3.new(-17, 11.8, -28), "BackRoom", {shadows = true, b = 0.7})
fixture("BathroomLight", Vector3.new(3, 11.8, -28), "Bathroom", {shadows = true, b = 0.7})

-- parking lot streetlight (flickers on the client, ignores indoor light states)
P("StreetPole", Vector3.new(0.6, 18, 0.6), Vector3.new(20, 9, 55), Color3.fromRGB(50, 50, 55), Enum.Material.Metal, props)
P("StreetArm", Vector3.new(0.4, 0.4, 5), Vector3.new(20, 17.8, 52.5), Color3.fromRGB(50, 50, 55), Enum.Material.Metal, props)
local lamp = P("StreetLamp", Vector3.new(1.5, 0.4, 2.5), Vector3.new(20, 17.5, 50.5), Color3.fromRGB(255, 220, 160), Enum.Material.Neon, lights, "Light")
lamp:SetAttribute("Independent", true) lamp:SetAttribute("Flicker", true) lamp:SetAttribute("Zone", "Lot") lamp:SetAttribute("BaseBrightness", 2)
local sl = Instance.new("SpotLight") sl.Face = Enum.NormalId.Bottom sl.Angle = 100 sl.Range = 45 sl.Brightness = 2 sl.Color = Color3.fromRGB(255, 200, 130) sl.Shadows = true sl.Parent = lamp
-- parking lines
for i = -2, 2 do P("ParkingLine", Vector3.new(0.4, 0.05, 14), Vector3.new(i * 10, 0.03, 40), Color3.fromRGB(200, 200, 190), nil, props).CanCollide = false end

-- ground + spawn
local base = workspace:FindFirstChild("Baseplate")
if base then
	base.Color = Color3.fromRGB(45, 45, 48) base.Material = Enum.Material.Asphalt base.Position = Vector3.new(0, -base.Size.Y / 2, 0)
	for _, c in base:GetChildren() do c:Destroy() end
end
local spawn = workspace:FindFirstChildOfClass("SpawnLocation") or Instance.new("SpawnLocation")
for _, c in spawn:GetChildren() do c:Destroy() end
spawn.Anchored = true spawn.Size = Vector3.new(4, 0.2, 4) spawn.Transparency = 1 spawn.CanCollide = false spawn.Neutral = true
spawn.CFrame = CFrame.new(-21, 0.3, 18) * CFrame.Angles(0, math.pi, 0) spawn.Parent = map

map.Parent = workspace

-- folders + HUD shell for the scripts
for _, d in {{RS, "Shared"}, {SSS, "Systems"}} do
	if not d[1]:FindFirstChild(d[2]) then local f = Instance.new("Folder") f.Name = d[2] f.Parent = d[1] end
end
local sgui = game.StarterGui
if sgui:FindFirstChild("HUD") then sgui.HUD:Destroy() end
local hud = Instance.new("ScreenGui") hud.Name = "HUD" hud.ResetOnSpawn = false
local clock = Instance.new("TextLabel") clock.Name = "Clock" clock.AnchorPoint = Vector2.new(0.5, 0) clock.Position = UDim2.new(0.5, 0, 0, 8)
clock.Size = UDim2.fromOffset(260, 36) clock.BackgroundColor3 = Color3.new(0, 0, 0) clock.BackgroundTransparency = 0.5
clock.TextColor3 = Color3.fromRGB(230, 230, 220) clock.Font = Enum.Font.Code clock.TextSize = 22 clock.Text = "11:00 PM" clock.Parent = hud
hud.Parent = sgui
return #map:GetDescendants()