local old = workspace:FindFirstChild("ShelfRetex") if old then old:Destroy() end
local m = game.ServerStorage.PropTemplates.ShelfMesh:Clone()
m.Name = "ShelfRetex"
m:PivotTo(CFrame.new(60, 3, 60))
m.Parent = workspace
return m:FindFirstChildWhichIsA("MeshPart", true).TextureID