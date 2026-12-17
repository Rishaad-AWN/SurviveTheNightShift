-- Client-side procedural animation for the articulated monster rigs ("A4", "M333", "BR").
-- v8: (1) the server moves an anchored root ~30x/s, so the root is re-interpolated here every frame (no stutter);
-- (2) the gait phase is driven by distance actually travelled (feet do not slide); (3) every joint channel runs
-- through a damped spring, so heads/arms lag and follow through instead of snapping; (4) each rig has its own gait.
local CS = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local SharedAudio = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("Audio"))

local TAU = math.pi * 2
local sin, cos, abs, max, min, clamp, rad = math.sin, math.cos, math.abs, math.max, math.min, math.clamp, math.rad

-- distance (studs) covered by one full stride cycle, per rig and gait
local STRIDE = {
	A4 = { Walk = 8.5, Run = 13 },
	M333 = { Walk = 4.6, Run = 7.5 },
	BR = { Walk = 6.5, Run = 11.5 },
}
-- spring stiffness (rad/s) and damping ratio per joint group: legs stiff (planted feet),
-- arms/head loose and under-damped (overlap and follow-through)
local SPRING = {
	root = { 16, 0.9 }, spine = { 13, 0.8 }, neck = { 9, 0.55 }, head = { 8, 0.5 }, jaw = { 22, 0.7 },
	hip = { 26, 1.0 }, knee = { 28, 1.0 }, ankle = { 26, 1.0 },
	shoulder = { 9.5, 0.5 }, elbow = { 9, 0.45 }, wrist = { 11, 0.45 },
}
local NAMES = {
	BR = { root = "RootPelvis", spine = "Waist", neck = "LowerNeck", head = "HeadJoint", jaw = "JawJoint" },
	A4 = { root = "RootTorso", neck = "Neck", jaw = "JawJoint" },
	M333 = { root = "RootTorso", neck = "Neck", jaw = "JawJoint" },
}

-- vertical distance from the root joint down to the hip joints (studs)
local HIP_DROP = { A4 = 1.99, M333 = 1.76, BR = 0.15 }

local ST = setmetatable({}, { __mode = "k" })
local ceilParams = RaycastParams.new()
ceilParams.FilterType = Enum.RaycastFilterType.Exclude

local function getState(model)
	local s = ST[model]
	if s then return s end
	local root = model.PrimaryPart
	if not root then return nil end
	s = { j = {}, ch = {}, phase = 0, speed = 0, duck = 0, duckT = 0, duckNext = 0, seed = math.random() * 100,
		root = root, samples = { { cf = root.CFrame, t = os.clock() } }, span = 1 / 30, writing = false,
		lastPos = root.Position, sqNext = 0, look = CFrame.identity, nextSnap = os.clock() + 2 + math.random() * 4,
		snapUntil = 0, snap = CFrame.identity,
		tilt = CFrame.Angles(0, 0, rad((math.random() < 0.5 and -1 or 1) * (9 + math.random() * 7))) }
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("Motor6D") then s.j[d.Name] = d end
	end
	-- every replicated server move is recorded; our own smoothed writes are ignored
	root:GetPropertyChangedSignal("CFrame"):Connect(function()
		-- ignore our own smoothed writes (the flag covers immediate signals, lastWrite covers deferred ones)
		if s.writing or root.CFrame == s.lastWrite then return end
		local now = os.clock()
		local a = s.samples
		local last = a[#a]
		if last then s.span = s.span + (clamp(now - last.t, 1 / 90, 0.2) - s.span) * 0.2 end
		a[#a + 1] = { cf = root.CFrame, t = now }
		if #a > 2 then table.remove(a, 1) end
	end)
	ST[model] = s
	return s
end

-- interpolate between the last two server samples, one update behind: continuous motion at any frame rate
local function smoothRoot(s, now)
	local a = s.samples
	if #a < 2 then return end
	local prev, last = a[1], a[2]
	if (last.cf.Position - prev.cf.Position).Magnitude > 14 then return end -- teleport: keep the snap
	local k = clamp((now - last.t) / s.span, 0, 1)
	local cf = prev.cf:Lerp(last.cf, k)
	s.lastWrite = cf
	s.writing = true
	s.root.CFrame = cf
	s.writing = false
end

local function sampleDuck(model, s, now)
	if now < s.duckNext then return end
	s.duckNext = now + 0.08
	local ignore = { model }
	for _, pl in ipairs(Players:GetPlayers()) do
		if pl.Character then table.insert(ignore, pl.Character) end
	end
	for _, mon in ipairs(CS:GetTagged("AnimMonster")) do
		if mon ~= model then table.insert(ignore, mon) end
	end
	ceilParams.FilterDescendantsInstances = ignore
	local minClear = 15
	local root = s.root
	for _, off in ipairs({ 0, 2.8, -1.6 }) do
		local origin = root.Position + root.CFrame.LookVector * off + Vector3.new(0, 1.5, 0)
		local hit = workspace:Raycast(origin, Vector3.new(0, 10.5, 0), ceilParams)
		if hit and hit.Instance.CanCollide then minClear = min(minClear, hit.Position.Y - origin.Y + 1.5) end
	end
	-- doorways ~8 studs, ceilings 11.8+: bend once clearance drops under 10.2
	s.duckT = (minClear < 10.2) and clamp((10.2 - minClear) / 2.6, 0.25, 1) or 0
end

-- pose: table of group -> {rx, ry, rz, py, pz}; sides use "L"/"R" prefix (Lhip, Rknee ...)
local function P(rx, ry, rz, py, pz) return { rx or 0, ry or 0, rz or 0, py or 0, pz or 0 } end

local function locomotion(rig, state, ph, w, t, jaw, agit)
	-- w = 0..1 how much the legs are actually moving (from measured speed)
	local s, c = sin(ph), cos(ph)
	local o = {}
	local run = state == "Run"
	if rig == "A4" then
		-- hunched, long-armed, a hitch in the left leg; runs in a low predatory lope with arms reaching
		local hs = sin(ph + 0.35 * sin(ph))
		local lean = run and -0.72 or -0.32
		o.root = P(lean + (run and 0.06 * sin(ph * 2) or 0), (run and 0.12 or 0.07) * s * w, (run and 0.05 or 0.06) * c * w,
			-(run and 0.42 or 0.14) * hs * hs * w - (run and 0.25 or 0.05))
		o.neck = P((run and 0.82 or 0.42) + 0.05 * cos(ph * 2) * w, -0.05 * s * w, 0)
		o.jaw = P(-rad(4 + jaw * 24 + (run and abs(s) * 14 or abs(s) * 4)))
		for side, sg in pairs({ L = 1, R = -1 }) do
			local q = sg * hs
			local cq = sg * cos(ph + 0.35 * sin(ph))
			local amp = run and 0.9 or (sg > 0 and 0.5 or 0.4)
			o[side .. "hip"] = P((run and 0.35 or 0.12) + amp * q * w)
			o[side .. "knee"] = P(-(run and 1.25 or 0.62) * max(0, cq) * w - (run and 0.35 or 0.14) - 0.12 * max(0, -cq) * w)
			o[side .. "shoulder"] = P((run and 1.05 or 0.28) - sg * (run and 0.75 or 0.3) * s * w, 0, sg * -rad(run and 12 or 6))
			o[side .. "elbow"] = P((run and 0.55 or 0.18) + (run and 0.35 or 0.12) * max(0, sg * s) * w)
		end
	elseif rig == "M333" then
		-- upright and stiff; the head stays level as if carried, arms barely move: it walks like a mannequin
		local lean = run and -0.3 or -0.05
		o.root = P(lean, 0.03 * s * w, 0.015 * c * w, -(run and 0.2 or 0.035) * s * s * w - (run and 0.12 or 0))
		o.neck = P(-lean * 0.9 + (run and 0.12 or 0.04), -0.03 * s * w, 0)
		o.jaw = P(-rad(3 + jaw * 26 + (run and abs(sin(t * 11)) * 8 or 0)))
		for side, sg in pairs({ L = 1, R = -1 }) do
			local q, cq = sg * s, sg * c
			-- short swing: the thighs live inside a rigid coat, bigger swings push the knees through the hem
			o[side .. "hip"] = P((run and 0.1 or 0.02) + (run and 0.48 or 0.26) * q * w)
			o[side .. "knee"] = P(-(run and 0.85 or 0.42) * max(0, cq) * w - (run and 0.15 or 0.04))
			o[side .. "shoulder"] = P((run and 0.2 or 0.04) - sg * (run and 0.28 or 0.07) * s * w, 0, sg * -rad(3))
			o[side .. "elbow"] = P(run and 0.25 or 0.08)
		end
	else -- BR: crouched predator, knees never straight, arms out front; runs almost on all fours
		local lean = run and -0.95 or -0.42
		o.root = P(lean, (run and 0.1 or 0.06) * s * w, 0.05 * c * w, -(run and 0.5 or 0.16) * s * s * w - (run and 0.7 or 0.35))
		o.spine = P(run and -0.35 or -0.22, -(run and 0.14 or 0.08) * s * w, 0)
		o.neck = P((run and 0.75 or 0.4), 0.05 * s * w, 0)
		o.head = P((run and 0.45 or 0.25) + 0.04 * cos(ph * 2) * w, 0, 0)
		o.jaw = P(-rad(10 + jaw * 26 + (run and abs(s) * 16 or 3)))
		for side, sg in pairs({ L = 1, R = -1 }) do
			local q, cq = sg * s, sg * c
			local hip = (run and 0.75 or 0.45) + (run and 0.85 or 0.42) * q * w
			local knee = -(run and 1.2 or 0.6) * max(0, cq) * w - (run and 0.75 or 0.5)
			o[side .. "hip"] = P(hip)
			o[side .. "knee"] = P(knee)
			o[side .. "ankle"] = P(-(hip + knee) * 0.7 + 0.15 * max(0, -cq) * w - lean * 0.5)
			o[side .. "shoulder"] = P((run and 1.35 or 0.55) - sg * (run and 0.85 or 0.35) * s * w, 0, sg * -rad(10))
			o[side .. "elbow"] = P((run and 0.35 or 0.4) + 0.2 * max(0, sg * s) * w)
			o[side .. "wrist"] = P(0.3 + sin(t * 23 + sg) * 0.05 * agit)
		end
	end
	return o
end

local function idlePose(rig, state, t, jaw, agit)
	local o = {}
	local b = sin(t * 1.3)
	local search = agit > 1.25 -- Idle with high agitation = hunting: low, head sweeping in jerky steps
	local sweep = 0
	if search then
		local cyc = (t * 0.45) % 1
		local step = math.floor(cyc * 4) / 4 + ((cyc * 4) % 1) ^ 6 / 4 -- hold, then a fast jerk to the next angle
		sweep = sin(step * TAU) * 0.9
	end
	local low = search and 1 or 0
	if rig == "BR" and state == "Sit" then
		local tw = agit > 1.2 and (sin(t * 15) * 0.06 + cos(t * 21) * 0.035) or sin(t * 1.1) * 0.032
		o.root = P(rad(-12), 0, 0, -1.4 + b * 0.012, 0.2)
		o.spine = P(rad(-20) + b * 0.05, 0, sin(t * 1.1) * 0.03)
		o.neck = P(rad(14), tw * 0.45, tw)
		o.head = P(rad(12) + b * 0.04, tw, sin(t * 1.5) * 0.06)
		o.jaw = P(-rad(10 + jaw * 28 + b * 4 + abs(tw) * 16))
		for side, sg in pairs({ L = 1, R = -1 }) do
			o[side .. "hip"] = P(rad(78), sg * rad(10), sg * rad(-8))
			o[side .. "knee"] = P(rad(-80))
			o[side .. "ankle"] = P(rad(10))
			o[side .. "shoulder"] = P(rad(42) + b * 0.04, 0, sg * rad(-10))
			o[side .. "elbow"] = P(rad(32))
			o[side .. "wrist"] = P(rad(18))
		end
		return o
	end
	local sway = sin(t * 0.7)
	local a4 = rig == "A4" and 1 or 0 -- A4 stands lopsided and hunched, one shoulder dropped, arms dangling forward
	local twitch = (sin(t * 0.9) > 0.97) and sin(t * 40) * 0.12 or 0
	o.root = P((rig == "M333" and -0.02 or -0.18) - 0.24 * a4 - 0.35 * low, sway * 0.04 + sweep * 0.25,
		sway * 0.03 + 0.08 * a4, -0.45 * low + b * 0.015)
	o.spine = P(-0.15 - 0.2 * low, sweep * 0.25, 0)
	o.neck = P((rig == "M333" and 0.02 or 0.2) + 0.32 * a4 + 0.4 * low, sweep * (rig == "BR" and 0.35 or 0.6), -0.1 * a4)
	o.head = P(0.15 + 0.2 * low, sweep * 0.35, 0)
	o.jaw = P(-rad(4 + jaw * 24 + b * 3 + (search and abs(sin(t * 9)) * 6 or 0)))
	for side, sg in pairs({ L = 1, R = -1 }) do
		local shift = sg * sway * 0.04
		o[side .. "hip"] = P(0.3 * low + shift + (rig == "BR" and 0.35 or 0) + (sg > 0 and 0.1 or 0) * a4)
		o[side .. "knee"] = P(-0.08 - 0.55 * low + (rig == "BR" and -0.45 or 0) - (sg > 0 and 0.25 or 0.05) * a4)
		o[side .. "ankle"] = P(0.15 + 0.2 * low)
		o[side .. "shoulder"] = P((rig == "M333" and 0.03 or 0.15) + (sg > 0 and 0.32 or 0.12) * a4 + 0.25 * low
			+ sin(t * 1.1 + sg) * 0.02 + (sg > 0 and twitch or 0), 0, sg * -rad(4) - 0.06 * a4)
		o[side .. "elbow"] = P((rig == "M333" and 0.06 or 0.25) + (sg > 0 and 0.35 or 0.12) * a4 + 0.15 * low)
		o[side .. "wrist"] = P(0.2)
	end
	return o
end

-- hammer blows on a door / at a victim: slow raise, violent strike, recoil. u = 0..1 within one blow
local function slamPose(rig, ph, t, jaw)
	local o = {}
	local u = (ph / TAU) % 1
	local strike = (u >= 0.62 and u < 0.72) and ((u - 0.62) / 0.1) ^ 2 or 0
	local recoil = u >= 0.72 and 1 - (u - 0.72) / 0.28 or 0
	local up = u < 0.62 and (1 - cos(u / 0.62 * math.pi)) / 2 or (u < 0.72 and 1 - strike or 0)
	local hitPose = max(strike, recoil)
	local shoulder = 0.9 + up * 1.9 - hitPose * 0.1
	o.root = P(-0.1 + up * 0.18 - hitPose * 0.42, 0, 0, -0.15 - hitPose * 0.35)
	o.spine = P(up * 0.15 - hitPose * 0.3)
	o.neck = P(0.15 + hitPose * 0.25)
	o.head = P(0.1)
	o.jaw = P(-rad(18 + jaw * 20 + hitPose * 25))
	for side, sg in pairs({ L = 1, R = -1 }) do
		o[side .. "hip"] = P(sg > 0 and 0.35 or -0.1)
		o[side .. "knee"] = P(sg > 0 and -0.45 or -0.2)
		o[side .. "ankle"] = P(0.1)
		o[side .. "shoulder"] = P(shoulder, 0, sg * -rad(14 - up * 6))
		o[side .. "elbow"] = P(0.15 + up * 0.5)
		o[side .. "wrist"] = P(0.2 - hitPose * 0.3)
	end
	return o
end

-- doorway squeeze: bend deep, hands up on the frame pulling alternately, shoulders twisting through
local function squeeze(o, sq, t)
	local pull = sin(t * 2.6) * 0.5 + 0.5
	local shake = sin(t * 31) * 0.035 + cos(t * 23) * 0.025
	local function add(k, i, v) if o[k] then o[k][i] = o[k][i] + v end end
	local function to(k, i, v) if o[k] then o[k][i] = o[k][i] + (v - o[k][i]) * sq end end
	add("root", 1, -0.3 * sq); add("root", 2, sin(t * 1.3) * 0.22 * sq); add("root", 3, sin(t * 1.9) * 0.1 * sq)
	add("neck", 1, 0.35 * sq); add("neck", 3, 0.35 * sq)
	for side, sg in pairs({ L = 1, R = -1 }) do
		local grip = sg > 0 and pull or 1 - pull
		to(side .. "shoulder", 1, rad(140 + grip * 16) + shake); to(side .. "shoulder", 3, sg * -rad(34 + grip * 8))
		to(side .. "elbow", 1, rad(30 + (1 - grip) * 34)); to(side .. "wrist", 1, rad(-28) + shake)
		add(side .. "hip", 1, 0.35 * sq); add(side .. "knee", 1, -0.55 * sq)
	end
end

local function jointName(rig, key)
	local n = NAMES[rig][key]
	if n then return n end
	local side = key:sub(1, 1)
	if side == "L" or side == "R" then
		local part = key:sub(2)
		return (side == "L" and "Left" or "Right") .. part:sub(1, 1):upper() .. part:sub(2)
	end
	return nil
end

RunService.Stepped:Connect(function(_, rawDt)
	local dt = clamp(rawDt or 0.016, 0.004, 0.05)
	local now = os.clock()
	for _, model in ipairs(CS:GetTagged("AnimMonster")) do
		if model.Parent and model:IsDescendantOf(workspace) then
			local s = getState(model)
			if s then
				smoothRoot(s, now)
				local rig = model:GetAttribute("AnimRig") or "A4"
				local state = model:GetAttribute("AnimState") or "Idle"
				local agit = tonumber(model:GetAttribute("AnimSpeed")) or 1
				local jaw = clamp(tonumber(model:GetAttribute("JawOpen")) or 0, 0, 1)
				local t = now + s.seed

				-- measured horizontal speed drives the stride (no foot sliding)
				local pos = s.root.Position
				local d = Vector3.new(pos.X - s.lastPos.X, 0, pos.Z - s.lastPos.Z).Magnitude
				s.lastPos = pos
				if d > 6 then d = 0 end
				s.speed = s.speed + (d / dt - s.speed) * min(1, dt * 8)
				local gait = (state == "Run") and "Run" or "Walk"
				local stride = (STRIDE[rig] or STRIDE.A4)[gait]
				s.phase = (s.phase + d / stride * TAU) % (TAU * 64)
				local w = clamp(s.speed / (gait == "Run" and 9 or 4), 0, 1)

				if state ~= "Sit" then sampleDuck(model, s, now) else s.duckT = 0 end
				s.duck = s.duck + (s.duckT - s.duck) * min(1, dt * 7)

				local pose
				if state == "Slam" then
					s.slamPh = (s.slamPh or 0) + dt * TAU * 0.9 * clamp(agit, 0.6, 2.4)
					pose = slamPose(rig, s.slamPh, t, jaw)
				elseif state == "Walk" or state == "Run" or w > 0.15 then
					pose = locomotion(rig, (state == "Idle" or state == "Sit") and "Walk" or state, s.phase, w, t, jaw, agit)
				else
					pose = idlePose(rig, state, t, jaw, agit)
				end
				-- doorway: drop the root and bend; squeeze when it is really tight
				if pose.root then pose.root[4] = pose.root[4] - 1.4 * s.duck; pose.root[1] = pose.root[1] - 0.2 * s.duck end
				for side in pairs({ L = 1, R = 1 }) do
					if pose[side .. "hip"] then pose[side .. "hip"][1] += 0.3 * s.duck end
					if pose[side .. "knee"] then pose[side .. "knee"][1] -= 0.5 * s.duck end
				end
				local sq = clamp((s.duck - 0.3) / 0.4, 0, 1)
				if sq > 0.01 and state ~= "Sit" and state ~= "Slam" then
					squeeze(pose, sq, t)
					if sq > 0.6 and s.sqNext < now then
						s.sqNext = now + 6
						pcall(SharedAudio.playSFX, "squeeze_doorway", s.root)
					end
				end
				-- A4/M333 have no waist or head joint: fold them into root/neck
				if rig ~= "BR" then
					if pose.spine and pose.root then pose.root[1] += pose.spine[1]; pose.root[2] += pose.spine[2] end
					if pose.head and pose.neck then pose.neck[1] += pose.head[1]; pose.neck[2] += pose.head[2] end
					pose.spine, pose.head = nil, nil
				end
				-- bend at the hips: the root lean must not swing the legs, so keep hips planted and legs world-relative
				if pose.root then
					local L, hd = pose.root[1], HIP_DROP[rig] or 0
					pose.root[5] += hd * sin(L)
					pose.root[4] -= hd * (1 - cos(L))
					if pose.Lhip then pose.Lhip[1] -= L end
					if pose.Rhip then pose.Rhip[1] -= L end
				end

				-- springs
				for key, tgt in pairs(pose) do
					local name = jointName(rig, key)
					local m = name and s.j[name]
					if m then
						local grp = SPRING[(key:gsub("^[LR]", ""))] or SPRING.root
						local ch = s.ch[name]
						if not ch then ch = { x = table.clone(tgt), v = { 0, 0, 0, 0, 0 } }; s.ch[name] = ch end
						local wn, z = grp[1], grp[2]
						if state == "Slam" then wn *= 1.8 end -- strikes must land hard
						local k, cdamp = wn * wn, 2 * z * wn
						for i = 1, 5 do
							local a = k * (tgt[i] - ch.x[i]) - cdamp * ch.v[i]
							ch.v[i] += a * dt
							ch.x[i] += ch.v[i] * dt
						end
						local x = ch.x
						m.Transform = CFrame.new(0, x[4], x[5]) * CFrame.Angles(x[1], x[2], x[3])
					end
				end

				-- uncanny head layer on top (never fed back into the springs): wrong tilt, stares at THIS player, rare snaps
				local hName = NAMES[rig].head or NAMES[rig].neck
				local hm = s.j[hName]
				if hm and hm.Part0 and hm.Part1 and state ~= "Sit" then
					if now >= s.nextSnap then
						s.snapUntil = now + 0.18 + math.random() * 0.5
						s.nextSnap = now + 2.2 + math.random() * 5.5
						s.snap = CFrame.Angles(rad(math.random(-22, 22)), rad(math.random(-40, 40)), rad(math.random(-48, 48)))
					end
					local want = CFrame.identity
					local head = Players.LocalPlayer.Character and Players.LocalPlayer.Character:FindFirstChild("Head")
					if head then
						local dv = head.Position - hm.Part1.Position
						if dv.Magnitude < 48 then
							local ld = (hm.Part0.CFrame * hm.C0):VectorToObjectSpace(dv)
							local yaw = clamp(math.atan2(-ld.X, -ld.Z), rad(-75), rad(75))
							local pitch = clamp(math.atan2(ld.Y, Vector2.new(ld.X, ld.Z).Magnitude), rad(-35), rad(35))
							want = CFrame.fromOrientation(pitch, yaw, 0)
						end
					end
					s.look = s.look:Lerp(want, min(1, dt * 2.2))
					hm.Transform = hm.Transform * s.look * s.tilt * (now < s.snapUntil and s.snap or CFrame.identity)
				end
			end
		end
	end
end)
