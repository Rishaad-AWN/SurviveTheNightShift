local p = workspace.TintTest
local sa = Instance.new("SurfaceAppearance")
local ok, err = pcall(function() sa.ColorMap = p.TextureID sa.Color = Color3.fromRGB(60, 120, 255) end)
sa.Parent = p
return tostring(ok) .. " " .. tostring(err) .. " map=" .. sa.ColorMap