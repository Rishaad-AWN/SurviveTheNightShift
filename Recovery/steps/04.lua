local map = workspace.Map
local props = map.Props
local old = map:FindFirstChild("Detail") if old then old:Destroy() end
local detail = Instance.new("Folder") detail.Name = "Detail"
local function sub(n) local f = Instance.new("Folder") f.Name = n f.Parent = detail return f end
local products, decor, signs, taskSpots = sub("Products"), sub("Decor"), sub("Signs"), sub("TaskSpots")
local rng = Random.new(7)
local M = Enum.Material

local function P(name, size, pos, color, mat, parent, tag)
	local p = Instance.new("Part")
	p.Name, p.Size, p.Position, p.Color, p.Material = name, size, pos, color, mat or M.SmoothPlastic
	p.Anchored = true p.TopSurface = Enum.SurfaceType.Smooth p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	if tag then p:AddTag(tag) end
	return p
end
local function ghost(p) p.CanCollide = false p.CanQuery = false p.CanTouch = false p.CastShadow = false return p end
local function text(part, face, str, color, font, canvas)
	local sg = Instance.new("SurfaceGui") sg.Face = face sg.CanvasSize = canvas or Vector2.new(400, 200) sg.LightInfluence = 1 sg.Parent = part
	local t = Instance.new("TextLabel") t.Size = UDim2.fromScale(1, 1) t.BackgroundTransparency = 1 t.Text = str t.TextColor3 = color
	t.Font = font or Enum.Font.GothamBold t.TextScaled = true t.TextWrapped = true t.Parent = sg
	local pad = Instance.new("UIPadding") pad.PaddingLeft = UDim.new(0.06, 0) pad.PaddingRight = UDim.new(0.06, 0) pad.PaddingTop = UDim.new(0.06, 0) pad.PaddingBottom = UDim.new(0.06, 0) pad.Parent = t
	return sg, t
end

-- ===== shelves: spine + boards + products =====
local PALETTE = { {150, 60, 55}, {170, 140, 70}, {70, 100, 130}, {90, 125, 90}, {160, 110, 70}, {120, 85, 120}, {185, 180, 165}, {60, 60, 70}, {175, 95, 45} }
local BOARD_TOPS = { 0.55, 2.0, 3.5, 5.0 }
-- restock spots: shelf x, side (+1 = +X face), z. Never on Aisle 4 faces.
local SPOTS = { {-8, 1, -6}, {-8, -1, 2}, {0, -1, -10}, {0, 1, 0}, {8, -1, 3}, {8, 1, -8}, {16, -1, -2} }
for i, x in {-8, 0, 8, 16, 28.5} do
	local spine = props["Shelf" .. i]
	spine.Size = Vector3.new(0.4, 6, 20) spine.Position = Vector3.new(x, 3.2, -4) spine.Color = Color3.fromRGB(70, 72, 76)
	for _, top in BOARD_TOPS do
		P("ShelfBoard", Vector3.new(2.8, 0.15, 20), Vector3.new(x, top - 0.075, -4), Color3.fromRGB(120, 122, 125), M.Metal, decor).CastShadow = false
	end
	P("ShelfCap", Vector3.new(3, 0.3, 20.2), Vector3.new(x, 6.3, -4), Color3.fromRGB(70, 72, 76), M.Metal, decor)
	for _, side in {-1, 1} do
		if not (i == 5 and side == 1) then
			local aisle4 = (i == 4 and side == 1) or i == 5
			for li, top in BOARD_TOPS do
				local z = -13.6
				while z < 5 do
					local len = rng:NextNumber(2.2, 3.2)
					local h = rng:NextNumber(0.7, 1.2)
					local zc = z + len / 2
					local blocked = false
					if li == 2 then for _, s in SPOTS do if s[1] == x and s[2] == side and math.abs(s[3] - zc) < 3.4 then blocked = true end end end
					if not blocked and rng:NextNumber() > (aisle4 and 0.5 or 0.08) then
						local c = PALETTE[rng:NextInteger(1, #PALETTE)]
						local k = aisle4 and 0.45 or 1
						ghost(P("Product", Vector3.new(0.9, h, len - 0.15), Vector3.new(x + side * 0.8, top + h / 2, zc), Color3.fromRGB(c[1] * k, c[2] * k, c[3] * k), nil, products))
					end
					z += len
				end
			end
		end
	end
end
for n, s in SPOTS do
	local spot = P("RestockSpot" .. n, Vector3.new(1, 1.3, 3), Vector3.new(s[1] + s[2] * 0.8, 2.65, s[3]), Color3.new(1, 1, 1), nil, taskSpots, "RestockSpot")
	spot.Transparency = 1 spot.CanCollide = false
	local stock = ghost(P("Stock", Vector3.new(0.9, 1.1, 2.8), spot.Position + Vector3.new(0, -0.1, 0), Color3.fromRGB(175, 95, 45), nil, spot))
end

-- ===== aisle signs =====
for n, ax in {-4, 4, 12, 22} do
	local s = P("AisleSign" .. n, Vector3.new(3.4, 1.3, 0.15), Vector3.new(ax, 10.3, 7), Color3.fromRGB(30, 60, 50), nil, signs)
	s.CanCollide = false
	if n == 4 then s.CFrame = CFrame.new(ax, 10.1, 7) * CFrame.Angles(0, 0, math.rad(11)) s.Color = Color3.fromRGB(25, 25, 25) end
	for _, face in {Enum.NormalId.Front, Enum.NormalId.Back} do
		text(s, face, "AISLE " .. n, n == 4 and Color3.fromRGB(90, 90, 90) or Color3.fromRGB(225, 225, 205), Enum.Font.GothamBlack, Vector2.new(340, 130))
	end
	ghost(P("SignWire", Vector3.new(0.05, 1.2, 0.05), Vector3.new(ax, 11.4, 7), Color3.fromRGB(40, 40, 40), M.Metal, signs))
end

-- ===== counter, register screen, rule note =====
P("CounterTop", Vector3.new(10.4, 0.2, 3.4), Vector3.new(-21, 3.3, 14), Color3.fromRGB(165, 160, 145), nil, decor)
props.Register.Position = Vector3.new(-21, 4.0, 14.3)
props.Phone.Position = Vector3.new(-24.6, 3.65, 14.4)
for _, c in props.Register:GetChildren() do c:Destroy() end
local rsg, rt = text(props.Register, Enum.NormalId.Back, "$0", Color3.fromRGB(110, 255, 140), Enum.Font.Code, Vector2.new(200, 120))
rsg.Name = "Screen" rsg.LightInfluence = 0 rt.BackgroundTransparency = 0 rt.BackgroundColor3 = Color3.fromRGB(8, 14, 10) rt.Name = "Total"
local note = P("RuleNote", Vector3.new(0.15, 4.2, 5), Vector3.new(-29.4, 6.2, 17.5), Color3.fromRGB(215, 205, 175), nil, signs, "RuleNote")
local _, nt = text(note, Enum.NormalId.Right, "NIGHT SHIFT RULES\n\n1. Greet every customer.\n2. Never look at Aisle 4 after midnight.\n3. Never stare at a customer's face.\n\n- Management", Color3.fromRGB(35, 30, 25), Enum.Font.SpecialElite, Vector2.new(500, 420))
nt.TextXAlignment = Enum.TextXAlignment.Left

-- ===== wall signs =====
local cam = P("CameraSign", Vector3.new(7, 1.4, 0.15), Vector3.new(12, 10.4, 21.4), Color3.fromRGB(200, 190, 60), nil, signs)
text(cam, Enum.NormalId.Front, "SMILE - YOU ARE ON CAMERA", Color3.fromRGB(20, 20, 20), nil, Vector2.new(700, 140))
local cold = P("DrinksSign", Vector3.new(12, 1.6, 0.15), Vector3.new(-19, 9.6, -21.35), Color3.fromRGB(25, 50, 80), nil, signs)
local csg = text(cold, Enum.NormalId.Back, "ICE COLD DRINKS", Color3.fromRGB(190, 230, 255), Enum.Font.GothamBlack, Vector2.new(900, 120)) csg.LightInfluence = 0.3
-- the one red accent: staff door light
local staff = P("StaffSign", Vector3.new(3.6, 1, 0.2), Vector3.new(-18, 9.1, -21.3), Color3.fromRGB(120, 10, 10), M.Neon, signs)
local ssg = text(staff, Enum.NormalId.Back, "STAFF ONLY", Color3.fromRGB(255, 220, 210), Enum.Font.GothamBlack, Vector2.new(360, 100)) ssg.LightInfluence = 0
local red = Instance.new("PointLight") red.Color = Color3.fromRGB(255, 40, 30) red.Range = 9 red.Brightness = 0.7 red.Parent = staff

-- ===== fridge: shell + shelves + bottles =====
local fr = props.Fridge
fr.Size = Vector3.new(18, 8, 0.4) fr.Position = Vector3.new(-19, 4.2, -21.2) fr.Color = Color3.fromRGB(200, 205, 210) fr.Material = M.SmoothPlastic
local DARK = Color3.fromRGB(35, 40, 45)
P("FridgeTop", Vector3.new(18, 0.5, 2.5), Vector3.new(-19, 7.95, -20.2), DARK, M.Metal, decor)
P("FridgeBase", Vector3.new(18, 0.6, 2.5), Vector3.new(-19, 0.5, -20.2), DARK, M.Metal, decor)
for _, x in {-27.9, -10.1} do P("FridgeSide", Vector3.new(0.3, 8, 2.5), Vector3.new(x, 4.2, -20.2), DARK, M.Metal, decor) end
for _, x in {-23.5, -19, -14.5} do P("FridgeFrame", Vector3.new(0.3, 7, 0.35), Vector3.new(x, 4.2, -18.9), DARK, M.Metal, decor) end
local DRINKS = { {190, 40, 40}, {40, 120, 70}, {230, 170, 40}, {50, 90, 170}, {235, 235, 235}, {110, 60, 30} }
for _, y in {0.9, 3.1, 5.3} do
	ghost(P("FridgeShelf", Vector3.new(17.4, 0.1, 1.8), Vector3.new(-19, y, -20.1), Color3.fromRGB(210, 215, 220), M.Metal, decor))
	local x = -27.3
	while x < -10.8 do
		local c = DRINKS[rng:NextInteger(1, #DRINKS)]
		if rng:NextNumber() > 0.12 then
			local b = ghost(P("Bottle", Vector3.new(0.9, 1.3, 1.2), Vector3.new(x + 0.5, y + 0.7, -20.0), Color3.fromRGB(c[1], c[2], c[3]), M.Glass, products))
			b.Transparency = 0.15
		end
		x += 1.15
	end
end
local fint = Instance.new("PointLight") fint.Color = Color3.fromRGB(190, 225, 255) fint.Range = 9 fint.Brightness = 1.2 fint.Parent = props.FridgeGlass
props.FridgeGlass.Transparency = 0.75
for _, c in props.FridgeGlass:GetChildren() do if c:IsA("SurfaceLight") then c.Brightness = 0.9 c.Range = 12 end end

-- ===== front: door frame, mullions, mat =====
local FRAME = Color3.fromRGB(55, 58, 62)
for _, x in {-4.15, 4.15} do P("DoorPost", Vector3.new(0.3, 8, 0.7), Vector3.new(x, 4, 22), FRAME, M.Metal, decor) end
P("DoorBar", Vector3.new(8.6, 0.3, 0.7), Vector3.new(0, 8.15, 22), FRAME, M.Metal, decor)
ghost(P("DoorMid", Vector3.new(0.15, 8, 0.35), Vector3.new(0, 4, 22), FRAME, M.Metal, decor))
for _, x in {-23.5, -17, -10.5, 10.5, 17, 23.5} do P("Mullion", Vector3.new(0.25, 6, 0.5), Vector3.new(x, 6, 22), FRAME, M.Metal, decor) end
ghost(P("DoorMat", Vector3.new(7, 0.06, 3.5), Vector3.new(0, 0.23, 19.5), Color3.fromRGB(30, 30, 32), M.Fabric, decor))

-- ===== task props =====
local can = P("TrashCan", Vector3.new(1.7, 2.6, 1.7), Vector3.new(7, 1.5, 20.3), Color3.fromRGB(50, 55, 55), M.Metal, taskSpots, "TrashCan")
ghost(P("TrashBag", Vector3.new(1.5, 0.5, 1.5), Vector3.new(7, 2.9, 20.3), Color3.fromRGB(15, 15, 15), M.Fabric, can))
local dump = P("Dumpster", Vector3.new(5, 4, 8), Vector3.new(-36, 2.1, 10), Color3.fromRGB(35, 65, 45), M.CorrodedMetal, taskSpots, "Dumpster")
P("DumpsterLid", Vector3.new(5.2, 0.3, 8.2), Vector3.new(-36, 4.25, 10), Color3.fromRGB(25, 25, 25), M.Metal, decor)
local BOX = Color3.fromRGB(150, 115, 75)
local pile = P("StockPile", Vector3.new(3, 2.2, 3), Vector3.new(-8, 1.3, -31), BOX, M.Cardboard, taskSpots, "StockPile")
P("StockBox", Vector3.new(2.4, 1.8, 2.4), Vector3.new(-8.2, 3.3, -31.2), BOX, M.Cardboard, decor)
P("StockBox", Vector3.new(2.6, 2, 2.6), Vector3.new(-11.2, 1.2, -31.4), BOX, M.Cardboard, decor)
P("StorageRack", Vector3.new(8, 7, 1.6), Vector3.new(-14, 3.7, -32.8), Color3.fromRGB(70, 72, 76), M.Metal, decor)
-- mop bucket (decor) + bathroom mirror
P("MopBucket", Vector3.new(1.6, 1.4, 1.6), Vector3.new(-6, 0.9, -24.5), Color3.fromRGB(190, 170, 40), nil, decor)
ghost(P("MopHandle", Vector3.new(0.15, 5, 0.15), Vector3.new(-6, 2.8, -24.2), Color3.fromRGB(120, 90, 60), M.Wood, decor))
local mirror = ghost(P("Mirror", Vector3.new(2.6, 3, 0.1), Vector3.new(8, 5.6, -22.6), Color3.fromRGB(150, 160, 165), M.Glass, decor)) mirror.Reflectance = 0.5
P("Stall", Vector3.new(0.2, 7, 5), Vector3.new(3.5, 3.7, -31.5), Color3.fromRGB(95, 110, 105), nil, decor)

-- ===== exterior =====
P("Sidewalk", Vector3.new(64, 0.3, 7), Vector3.new(0, 0.15, 25.8), Color3.fromRGB(105, 105, 100), M.Pavement, decor)
for _, x in {-13, -7, 7, 13} do P("Bollard", Vector3.new(0.7, 3, 0.7), Vector3.new(x, 1.8, 28.4), Color3.fromRGB(170, 150, 40), M.Metal, decor) end
P("RoofTrim", Vector3.new(62, 1.2, 1.4), Vector3.new(0, 12.6, 22.3), Color3.fromRGB(110, 35, 30), M.Metal, decor)
for _, f in map.Building:GetChildren() do if f.Name == "FrontSill" then f.Material = M.Brick f.Color = Color3.fromRGB(95, 70, 60) end end

detail.Parent = map

-- ===== light + post tuning =====
for _, n in {"RegisterLight", "EntranceLight", "FridgeAreaLight"} do map.Lights[n].PointLight.Shadows = true end
for _, f in map.Lights:GetChildren() do
	local l = f:FindFirstChildOfClass("PointLight")
	if l then l.Color = Color3.fromRGB(205, 235, 215) l.Range = 22 end
end
local L = game.Lighting
L.ColorCorrection.TintColor = Color3.fromRGB(218, 236, 226) L.ColorCorrection.Contrast = 0.18 L.ColorCorrection.Saturation = -0.3
L.Bloom.Intensity = 0.55 L.Bloom.Threshold = 0.95 L.Bloom.Size = 24
map.Building.Floor.Reflectance = 0.06

-- remotes
local RS = game.ReplicatedStorage
local rem = RS:FindFirstChild("Remotes") or Instance.new("Folder") rem.Name = "Remotes" rem.Parent = RS
for _, n in {"ChangePrompt", "PickChange", "Subtitle"} do
	if not rem:FindFirstChild(n) then local e = Instance.new("RemoteEvent") e.Name = n e.Parent = rem end
end
return #map:GetDescendants()