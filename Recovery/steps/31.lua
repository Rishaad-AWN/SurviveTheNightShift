local p = game.ServerStorage.BlenderModels.Bollard:Clone()
p.Name = "TintTest" p.Size = Vector3.new(1.5, 6, 1.5) p.Position = Vector3.new(-2, 3.2, 12) p.Color = Color3.fromRGB(60, 120, 255) p.Parent = workspace
local q = p:Clone() q.Color = Color3.new(1, 1, 1) q.Position = Vector3.new(1, 3.2, 12) q.Parent = workspace
return "ok"