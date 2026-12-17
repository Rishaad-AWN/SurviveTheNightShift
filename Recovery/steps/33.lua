for _, n in {"TintTest"} do for _, c in workspace:GetChildren() do if c.Name == n then c:Destroy() end end end
local BB = { Head = {-0.61, -0.64, -0.75, 0.61, 0.56, 0.59}, FaceNormal = {-0.33, -0.556, -0.31, 0.33, -0.545, 0.254}, FaceSmiler = {-0.33, -0.556, -0.4, 0.33, -0.47, 0.312}, FaceOld = {-0.325, -0.585, -0.3, 0.325, -0.545, 0.242},
	HairShort = {-0.635, -0.62, -0.45, 0.635, 0.635, 0.641}, HairBun = {-0.635, -0.62, -0.45, 0.635, 0.74, 0.72}, HairLong = {-0.64, -0.625, -0.7, 0.64, 0.64, 0.644}, Hood = {-0.71, -0.695, -0.7, 0.71, 0.71, 0.686},
	TorsoJacket = {-0.95, -0.44, -0.85, 0.95, 0.44, 0.85}, TorsoHoodie = {-0.95, -0.44, -0.85, 0.95, 0.44, 0.85}, TorsoCardigan = {-0.95, -0.44, -0.85, 0.95, 0.44, 0.85}, TorsoShirt = {-0.95, -0.44, -0.85, 0.95, 0.44, 0.85},
	Hips = {-0.78, -0.4, -0.25, 0.78, 0.4, 0.25}, Skirt = {-1, -0.62, -2.3, 1, 0.62, 0.2}, UpperArm = {-0.3, -0.3, -0.62, 0.3, 0.3, 0.62}, LowerArm = {-0.25, -0.25, -0.56, 0.25, 0.25, 0.56},
	Hand = {-0.13, -0.27, -0.5, 0.13, 0.17, 0.14}, UpperLeg = {-0.36, -0.36, -0.68, 0.36, 0.36, 0.68}, LowerLeg = {-0.3, -0.3, -0.65, 0.3, 0.3, 0.65}, Shoe = {-0.24, -0.72, -0.155, 0.24, 0.36, 0.2}, Purse = {-0.3, -0.1, -0.78, 0.3, 0.1, 0} }
local SS = game.ServerStorage
local old = SS:FindFirstChild("CharacterParts") if old then old:Destroy() end
local lib = Instance.new("Folder") lib.Name = "CharacterParts"
local res = game:GetObjects("rbxassetid://85829522594177")
local found = 0
for _, d in res[1]:GetDescendants() do
	if d:IsA("MeshPart") then
		local name = d.Name:gsub("^C_", "")
		local b = BB[name]
		if b then
			d.Name = name
			-- a paper-thin face would import with near-zero depth; keep a minimum so the mesh is not squashed flat
			d.Size = Vector3.new(b[4] - b[1], b[6] - b[3], math.max(b[5] - b[2], 0.001))
			d:SetAttribute("Centre", Vector3.new(-(b[1] + b[4]) / 2, (b[3] + b[6]) / 2, (b[2] + b[5]) / 2))
			d.Anchored = false d.CanCollide = false d.CanQuery = false d.CanTouch = false d.Massless = true
			d.Material = Enum.Material.SmoothPlastic
			local sa = Instance.new("SurfaceAppearance") sa.ColorMap = d.TextureID sa.Parent = d
			d.Parent = lib
			found += 1
		end
	end
end
lib.Parent = SS
return found .. " character parts; tex=" .. (lib:FindFirstChild("Head") and lib.Head.TextureID or "?")