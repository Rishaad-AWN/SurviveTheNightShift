local out = {}
for _, path in {{game.ReplicatedStorage, "Shared"}, {game.ServerScriptService, "Systems"}, {game.StarterPlayer.StarterPlayerScripts}, {game.StarterGui, "HUD"}} do
	local root = path[2] and path[1]:FindFirstChild(path[2]) or path[1]
	if root then for _, d in root:GetDescendants() do
		if d:IsA("LuaSourceContainer") then table.insert(out, d:GetFullName() .. " #" .. #d.Source) end
	end else table.insert(out, "MISSING " .. tostring(path[2])) end
end
table.insert(out, "Map: " .. tostring(workspace:FindFirstChild("Map") and #workspace.Map:GetDescendants()))
return table.concat(out, "\n")