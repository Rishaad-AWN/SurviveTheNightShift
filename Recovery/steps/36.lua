local s = game.ServerScriptService.Systems.Customers
local src = s.Source
local n1, n2, n3
-- tints multiply the texture and read dark under these lights, so lift them a little
src, n1 = src:gsub("m%.SurfaceAppearance%.Color = color or WHITE", "m.SurfaceAppearance.Color = color and color:Lerp(WHITE, 0.3) or WHITE")
-- the skirt is rigid, so knees would poke through it: under a skirt only the shoes show
src, n2 = src:gsub('wear%(model, side %.%. "LowerLeg", "LowerLeg", look == "oldlady" and skin or pants, legIn%)', 'if look ~= "oldlady" then\n\t\t\twear(model, side .. "LowerLeg", "LowerLeg", pants, legIn)\n\t\tend')
s.Source = src
-- spawn should face the counter and store, not the window
local spawn = workspace.Map:FindFirstChildOfClass("SpawnLocation")
spawn.CFrame = CFrame.new(-21, 0.3, 18)
return n1 .. " " .. n2