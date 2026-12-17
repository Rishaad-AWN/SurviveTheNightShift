local b = workspace.Map.Building
local M = Enum.Material
local n = 0
for _, p in b:GetChildren() do
	if p.Name == "Floor" then p.Material = M.CeramicTiles p.MaterialVariant = "StoreFloor" p.Color = Color3.fromRGB(200, 200, 190) n += 1
	elseif p.Name == "Ceiling" or p.Name == "RearCeiling" then p.Material = M.Plaster p.MaterialVariant = "StoreCeiling" p.Color = Color3.fromRGB(190, 190, 180) n += 1
	elseif p.Material == M.Concrete and p.Name ~= "RearFloor" then p.MaterialVariant = "StoreWall" p.Color = Color3.fromRGB(185, 180, 160) n += 1 end
end
local names = {}
for _, v in game.MaterialService:GetChildren() do table.insert(names, v.Name) end
return n .. " parts; variants: " .. table.concat(names, ",")