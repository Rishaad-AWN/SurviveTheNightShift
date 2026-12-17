local m = game.Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
local root = m.HumanoidRootPart
local out = {}
for _, p in m:GetChildren() do
	if p:IsA("BasePart") then
		local rel = root.CFrame:ToObjectSpace(p.CFrame).Position
		table.insert(out, string.format("%s size=%.2f,%.2f,%.2f at %.2f,%.2f,%.2f", p.Name, p.Size.X, p.Size.Y, p.Size.Z, rel.X, rel.Y, rel.Z))
	end
end
table.insert(out, "hip=" .. m.Humanoid.HipHeight)
m:Destroy()
return table.concat(out, "\n")