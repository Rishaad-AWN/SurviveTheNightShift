local s = game.ServerScriptService.Systems.Customers
local src = s.Source
local n1, n2, n3
-- hold the lids directly: a customer destroyed mid-blink no longer has them under its head
src, n1 = src:gsub("task%.spawn%(function%(%)\n\t\t\twhile model%.Parent do", "local lidL, lidR = head.LidL, head.LidR\n\t\ttask.spawn(function()\n\t\t\twhile model.Parent do")
src, n2 = src:gsub("head%.LidL%.Transparency, head%.LidR%.Transparency = 0, 0", "lidL.Transparency, lidR.Transparency = 0, 0")
src, n3 = src:gsub("head%.LidL%.Transparency, head%.LidR%.Transparency = 1, 1", "lidL.Transparency, lidR.Transparency = 1, 1")
s.Source = src
return n1 .. " " .. n2 .. " " .. n3