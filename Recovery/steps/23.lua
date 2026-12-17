local map = workspace.Map
local props = map.Props
-- move the drinks fridges off the back wall (they covered the STAFF ONLY door) onto the left wall
local zs = { -18.4, -12.4, -6.4 }
local i = 0
for _, m in map.Models:GetChildren() do
	if m.Name == "Fridge" then
		i += 1
		m.CFrame = CFrame.new(-28.15, 0.2 + 3.6, zs[i]) * CFrame.Angles(0, math.rad(-90), 0)
	end
end
props.Fridge.Size = Vector3.new(2.7, 8, 18) props.Fridge.Position = Vector3.new(-28.15, 4.2, -12.4)
local g = props.FridgeGlass
g.Size = Vector3.new(0.2, 7, 17) g.Position = Vector3.new(-26.7, 4.2, -12.4)
for _, c in g:GetChildren() do if c:IsA("SurfaceLight") then c.Face = Enum.NormalId.Right end end
local sign = map.Detail.Signs.DrinksSign
sign.CFrame = CFrame.new(-29.35, 9.6, -12.4) * CFrame.Angles(0, math.rad(90), 0)
-- customers browse the fridge at its new spot
local s = game.ServerScriptService.Systems.Customers
local src, n = s.Source:gsub("Vector3%.new%(%-14, 3, %-15%.5%)", "Vector3.new(-23.5, 3, -12)")
s.Source = src
return i .. " fridges moved, script edits=" .. n