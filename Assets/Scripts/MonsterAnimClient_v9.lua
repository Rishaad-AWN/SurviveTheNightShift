-- Client-side procedural animation for the articulated monster rigs ("A4", "M333", "BR").
-- v9: legs follow measured human walk/run joint curves (hip/knee/ankle over the gait cycle), pelvis height comes from
-- leg forward kinematics (the stance foot stays on the floor), pelvis sways/yaws/rolls with a counter-rotating chest,
-- arms swing with lag, the head is stabilised, the body leans into turns and acceleration, walk/run/idle blend, idles
-- breathe, shift weight and play random idle actions, and the BR sit is alive. Root smoothing, springs, doorway
-- duck/squeeze, slam and the uncanny head layer are kept from v8.
local CS = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local SharedAudio = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("Audio"))

local TAU = math.pi * 2
local sin, cos, abs, max, min, clamp, rad = math.sin, math.cos, math.abs, math.max, math.min, math.clamp, math.rad
local SIDES = { L = 1, R = -1 }

-- spring stiffness (rad/s) and damping ratio per joint group: legs stiff (planted feet), arms/head loose (follow-through)
local SPRING = {
	root = { 18, 0.9 }, spine = { 13, 0.8 }, neck = { 9, 0.55 }, head = { 8, 0.5 }, jaw = { 22, 0.7 },
	hip = { 30, 1.0 }, knee = { 32, 1.0 }, ankle = { 30, 1.0 },
	shoulder = { 9.5, 0.5 }, elbow = { 9, 0.45 }, wrist = { 11, 0.45 },
}
local NAMES = {
	BR = { root = "RootPelvis", spine = "Waist", neck = "LowerNeck", head = "HeadJoint", jaw = "JawJoint" },
	A4 = { root = "RootTorso", neck = "Neck", jaw = "JawJoint" },
	M333 = { root = "RootTorso", neck = "Neck", jaw = "JawJoint" },
}
local HIP_DROP = { A4 = 1.99, M333 = 1.76, BR = 0.15 } -- root joint down to hip joints (studs, scale 1)
local LEG = { A4 = { 2.16, 2.36 }, M333 = { 2.05, 2.18 }, BR = { 2.15, 2.45 } } -- thigh, knee-to-sole (scale 1)
local JAW0 = { A4 = 4, M333 = 3, BR = 10 }

-- gait curves in degrees over one cycle (0 = this leg's heel strike); flexion positive, ankle dorsiflexion positive.
-- Shapes from normative gait data (walk stance ~62 %, run stance ~38 % with a flight phase).
local function K(keys, i)
	local n = #keys
	local k = keys[(i - 1) % n + 1]
	return k[1] + math.floor((i - 1) / n), k[2]
end
local function bake(keys) -- cyclic Catmull-Rom -> 128 samples (radians)
	local tab, n, seg = {}, #keys, 1
	for j = 0, 127 do
		local u = j / 128
		while seg < n and u >= (K(keys, seg + 1)) do seg += 1 end
		local u0, v0 = K(keys, seg - 1)
		local u1, v1 = K(keys, seg)
		local u2, v2 = K(keys, seg + 1)
		local u3, v3 = K(keys, seg + 2)
		local h = u2 - u1
		local m1, m2 = (v2 - v0) / (u2 - u0) * h, (v3 - v1) / (u3 - u1) * h
		local x = (u - u1) / h
		local x2, x3 = x * x, x * x * x
		tab[j] = rad((2 * x3 - 3 * x2 + 1) * v1 + (x3 - 2 * x2 + x) * m1 + (3 * x2 - 2 * x3) * v2 + (x3 - x2) * m2)
	end
	return tab
end
local function ev(tab, u)
	local f = (u % 1) * 128
	local i = math.floor(f)
	local a = tab[i]
	return a + (tab[(i + 1) % 128] - a) * (f - i)
end
local CURVES = {
	Walk = {
		hip = bake({ { 0, 25 }, { 0.12, 20 }, { 0.3, 4 }, { 0.5, -12 }, { 0.62, -4 }, { 0.75, 20 }, { 0.87, 28 } }),
		knee = bake({ { 0, 4 }, { 0.12, 17 }, { 0.3, 6 }, { 0.45, 6 }, { 0.6, 38 }, { 0.72, 60 }, { 0.86, 30 }, { 0.96, 5 } }),
		ankle = bake({ { 0, 0 }, { 0.07, -6 }, { 0.3, 6 }, { 0.47, 10 }, { 0.6, -16 }, { 0.7, -6 }, { 0.85, 1 } }),
		stance = 0.62,
	},
	Run = {
		hip = bake({ { 0, 34 }, { 0.2, 12 }, { 0.38, -14 }, { 0.52, 6 }, { 0.72, 46 }, { 0.86, 48 } }),
		knee = bake({ { 0, 20 }, { 0.14, 40 }, { 0.38, 16 }, { 0.56, 75 }, { 0.7, 105 }, { 0.86, 58 }, { 0.96, 24 } }),
		ankle = bake({ { 0, 6 }, { 0.14, 18 }, { 0.38, -26 }, { 0.56, -8 }, { 0.76, 8 }, { 0.9, 8 } }),
		stance = 0.38,
	},
}

-- per-rig character on top of the human curves (angles in degrees, distances in studs at scale 1)
-- hip/knee = curve scale, ch/ck = constant crouch, sh = arm angle from world vertical, head = head pitch in world,
-- stab = head stabilisation (1 = head floats perfectly still while the body moves), limp = {swing knee scale,
-- stance knee buckle, swing hip hike} on the left leg, quad = BR runs on all fours.
local STYLE = {
	A4 = {
		Walk = { hip = 1.2, knee = 1.15, ch = 10, ck = 18, lean = -20, pitch = 2, yaw = 7, roll = 4, rollBias = 5, lat = 0.22,
			sh = 4, swing = 14, lag = 0.14, el = 14, elSwing = 12, out = 6, head = 6, headRoll = -6, stab = 0.7,
			limp = { 0.45, 14, 9 } },
		Run = { hip = 1.1, knee = 1, ch = 16, ck = 26, lean = -38, pitch = 3, yaw = 9, roll = 3, rollBias = 4, lat = 0.1,
			sh = 25, swing = 40, lag = 0.08, el = 30, elSwing = 30, out = 12, head = 6, headRoll = -4, stab = 0.85,
			limp = { 0.75, 8, 5 }, flight = 0.45 },
	},
	M333 = { -- mannequin: hips held by the coat, arms nearly dead, no bob, head floats perfectly level
		Walk = { hip = 0.6, knee = 0.75, ch = 0, ck = 0, lean = -3, pitch = 0.5, yaw = 3, roll = 1.5, rollBias = 0, lat = 0.05,
			sh = 2, swing = 5, lag = 0.22, el = 6, elSwing = 3, out = 3, head = 0, headRoll = 0, stab = 1 },
		Run = { hip = 0.75, knee = 1, ch = 6, ck = 10, lean = -14, pitch = 1, yaw = 4, roll = 1, rollBias = 0, lat = 0.04,
			sh = 4, swing = 8, lag = 0.15, el = 14, elSwing = 4, out = 3, head = 0, headRoll = 0, stab = 1, flight = 0.3 },
	},
	BR = { -- crouched stalker; runs in a gallop using its arms as front legs
		Walk = { hip = 1, knee = 0.95, ch = 26, ck = 40, lean = -24, spine = -14, pitch = 2, yaw = 7, chestYaw = 11, roll = 5,
			rollBias = 0, lat = 0.16, sh = 6, swing = 18, lag = 0.12, el = 32, elSwing = 18, out = 9, head = 0, headRoll = 4,
			stab = 0.85 },
		Run = { hip = 1.05, knee = 0.95, ch = 24, ck = 40, lean = -56, spine = -8, flex = 12, pitch = 3, yaw = 4, chestYaw = 3,
			roll = 2, rollBias = 0, lat = 0.04, legOff = 0.12, quad = true, armOff = 0.5, armAmp = 1.25, sh = 0, out = 8,
			head = -6, headRoll = 0, stab = 0.85, flight = 0.5 },
	},
}
local STAND = {
	A4 = { ch = 8, ck = 16, lean = -18, head = 8, sh = 14, el = 18, out = 5, br = { 0.85, 1 }, ragged = 1, rollBias = 5,
		headRoll = -7, wsGap = { 3, 7 }, wsA = 1, nz = 1.2 },
	M333 = { ch = 0, ck = 3, lean = -2, head = 0, sh = 1, el = 5, out = 3, br = { 0.14, 0.35 }, ragged = 0, rollBias = 0,
		headRoll = 0, wsGap = { 9, 18 }, wsA = 0.4, nz = 0.5 },
	BR = { ch = 26, ck = 38, lean = -22, spine = -12, head = 0, sh = 30, el = 30, out = 8, br = { 0.32, 1.6 }, ragged = 0.4,
		rollBias = 0, headRoll = 4, wsGap = { 4, 9 }, wsA = 0.8, nz = 1 },
}

-- strong table: Roblox can collect an Instance's Lua wrapper between frames, so a weak-keyed table silently drops
-- the state and every spring/phase restarts (that reset was the old "clanky" jitter). Cleared when the model goes.
local ST = {}
CS:GetInstanceRemovedSignal("AnimMonster"):Connect(function(m) ST[m] = nil end)
local ceilParams = RaycastParams.new()
ceilParams.FilterType = Enum.RaycastFilterType.Exclude

local function getState(model, rig)
	local s = ST[model]
	if s then return s end
	local root = model.PrimaryPart
	if not root then return nil end
	local now = os.clock()
	s = { j = {}, ch = {}, speed = 0, duck = 0, duckT = 0, duckNext = 0, seed = math.random() * 100,
		root = root, samples = { { cf = root.CFrame, t = now } }, span = 1 / 30, writing = false,
		lastPos = root.Position, sqNext = 0, look = CFrame.identity, nextSnap = now + 2 + math.random() * 4,
		snapUntil = 0, snap = CFrame.identity, vel = Vector3.zero, amp = { Walk = 1, Run = 1 }, u = 0, runW = 0, moveW = 0, hunt = 0, sweep = 0,
		ws = 0, wsT = 1, wsNext = now + 2, actNext = now + 1.5 + math.random() * 3, yawRate = 0, acc = 0, prevSpeed = 0,
		tilt = CFrame.Angles(0, 0, rad((math.random() < 0.5 and -1 or 1) * (9 + math.random() * 7))) }
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("Motor6D") then s.j[d.Name] = d end
	end
	s.hands, s.hl = {}, { L = 0, R = 0 }
	for side, nm in pairs({ L = "Left", R = "Right" }) do
		for _, d in ipairs(model:GetDescendants()) do
			if d:IsA("BasePart") and (d.Name:match(nm .. "Hand$") or not s.hands[side] and d.Name:match(nm .. "LowerArm$")) then s.hands[side] = d end
		end
	end
	-- legs are measured so scaled copies (jumpscare rigs, ScaleTo) keep their feet on the floor
	s.scale = 1
	local hip, knee = s.j.LeftHip, s.j.LeftKnee
	if hip and knee and hip.Part0 and knee.Part0 then
		local len = ((hip.Part0.CFrame * hip.C0).Position - (knee.Part0.CFrame * knee.C0).Position).Magnitude
		if len > 0.3 then s.scale = len / LEG[rig][1] end
	end
	-- every replicated server move is recorded; our own smoothed writes are ignored
	root:GetPropertyChangedSignal("CFrame"):Connect(function()
		if s.writing or root.CFrame == s.lastWrite then return end
		local t = os.clock()
		local a = s.samples
		local last = a[#a]
		if last then s.span = s.span + (clamp(t - last.t, 1 / 90, 0.2) - s.span) * 0.2 end
		if last and (root.CFrame.Position - last.cf.Position).Magnitude > 14 then table.clear(a) end -- teleport: forget the old path
		a[#a + 1] = { cf = root.CFrame, t = t }
		while #a > 2 and t - a[1].t > 0.5 do table.remove(a, 1) end
	end)
	model.Destroying:Connect(function() ST[model] = nil end)
	ST[model] = s
	return s
end

-- server moves arrive bunched and uneven: dead-reckon with the velocity over the last ~0.2 s and spring toward the
-- newest sample, so the body glides at a steady speed (a jerky root also makes the feet slide)
local function smoothRoot(s, now, dt)
	local a = s.samples
	local last = a[#a]
	if not s.disp then s.disp = last.cf end
	local first = a[1]
	for i = #a - 1, 1, -1 do
		if last.t - a[i].t >= 0.2 then first = a[i]; break end
	end
	local vel = last.t - first.t > 0.02 and (last.cf.Position - first.cf.Position) / (last.t - first.t) or Vector3.zero
	if now - last.t > 0.12 then vel = Vector3.zero end -- no new moves: it stopped, settle exactly on the last sample
	s.vel = s.vel:Lerp(vel, min(1, dt * 6))
	local target = last.cf.Position + s.vel * min(now - last.t, 0.15)
	local cf
	if (target - s.disp.Position).Magnitude > 14 then
		cf = last.cf -- teleport: keep the snap
		s.vel = Vector3.zero
	else
		local p = s.disp.Position + s.vel * dt
		p += (target - p) * min(1, dt * 5)
		cf = CFrame.new(p) * s.disp.Rotation:Lerp(last.cf.Rotation, min(1, dt * 10))
	end
	s.disp = cf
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
	local down = workspace:Raycast(root.Position + Vector3.new(0, 2, 0), Vector3.new(0, -30, 0), ceilParams)
	s.floorY = down and down.Position.Y or nil
	for _, off in ipairs({ 0, 2.8, -1.6 }) do
		local origin = root.Position + root.CFrame.LookVector * off + Vector3.new(0, 1.5, 0)
		local hit = workspace:Raycast(origin, Vector3.new(0, 10.5, 0), ceilParams)
		if hit and hit.Instance.CanCollide then minClear = min(minClear, hit.Position.Y - origin.Y + 1.5) end
	end
	-- doorways ~8 studs, ceilings 11.8+: bend once clearance drops under 10.2
	s.duckT = (minClear < 10.2) and clamp((10.2 - minClear) / 2.6, 0.25, 1) or 0
end

-- pose: table of group -> {rx, ry, rz, py, pz, px}; sides use "L"/"R" prefix (Lhip, Rknee ...)
local function P(rx, ry, rz, py, pz, px) return { rx or 0, ry or 0, rz or 0, py or 0, pz or 0, px or 0 } end
local ZERO = P()
local function nz(s, t, ch) return math.noise(t * 0.4, ch * 3.731, s.seed) * 2 end
local function ss(a, b, x) local q = clamp((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q) end
local function env(x, a, b) return ss(0, a, x) * (1 - ss(1 - b, 1, x)) end
local function add(o, key, i, v)
	local p = o[key]
	if not p then p = P(); o[key] = p end
	p[i] += v
end
local function lerpPose(a, b, k)
	local o = {}
	for key, pa in pairs(a) do
		local pb, r = b[key] or ZERO, {}
		for i = 1, 6 do r[i] = pa[i] + (pb[i] - pa[i]) * k end
		o[key] = r
	end
	for key, pb in pairs(b) do
		if not o[key] then
			local r = {}
			for i = 1, 6 do r[i] = pb[i] * k end
			o[key] = r
		end
	end
	return o
end

-- hip flexion, knee flexion, ankle and hip hike (rad) for one leg at gait phase u
local function legAngles(st, cv, u, side, chA, ckA, amp)
	local uu = (u + (side == "R" and (st.legOff or 0.5) or 0)) % 1
	local h = ev(cv.hip, uu) * st.hip * amp + chA
	local kb = ev(cv.knee, uu) * st.knee * (1 + (amp - 1) * 0.5)
	local hike = 0
	if st.limp and side == "L" then -- stiff bad knee: swings it out from the hip, buckles a little on it
		local sc = cv.stance
		local sw = uu > sc and sin(math.pi * (uu - sc) / (1 - sc)) or 0
		local sta = uu <= sc and sin(math.pi * uu / sc) or 0
		kb = kb * (1 - (1 - st.limp[1]) * sw) + rad(st.limp[2]) * sta
		hike = rad(st.limp[3]) * sw
	end
	local k = max(rad(-2), kb + ckA)
	return h, k, ev(cv.ankle, uu) + (ckA - chA), hike
end

-- studs per full cycle, from the stance foot's travel under the hip: feet do not slide
local function strideOf(rig, s, gname, amp)
	local st, cv = STYLE[rig][gname], CURVES[gname]
	local hunt = gname == "Walk" and s.hunt or 0
	local T, S = LEG[rig][1] * s.scale, LEG[rig][2] * s.scale
	local chA, ckA = rad(st.ch + 14 * hunt), rad(st.ck + 24 * hunt)
	local tot = 0
	for side in pairs(SIDES) do
		local off = side == "R" and (st.legOff or 0.5) or 0
		local h0, k0 = legAngles(st, cv, -off, side, chA, ckA, amp)
		local h1, k1 = legAngles(st, cv, cv.stance - off, side, chA, ckA, amp)
		tot += (T * sin(h0) + S * sin(h0 - k0)) - (T * sin(h1) + S * sin(h1 - k1))
	end
	return max(0.8, tot / 2 / cv.stance)
end

local function headLayer(o, rig, nx, ny, nr)
	if rig == "BR" then
		o.neck = P(nx * 0.6, ny * 0.5, nr * 0.5)
		o.head = P(nx * 0.4, ny * 0.5, nr * 0.5)
	else
		o.neck = P(nx, ny, nr)
	end
end

-- fast movers lengthen the stride (bigger hip swing) instead of pedalling: caps steps per second like a real long-legged gait
local MAXCAD, MAXAMP = { Walk = 0.95, Run = 1.4 }, { Walk = 1.8, Run = 1.25 }
local function gaitStride(rig, s, gname, dt)
	local base = strideOf(rig, s, gname, 1)
	local a = clamp(s.speed / (base * MAXCAD[gname]), 1, MAXAMP[gname])
	s.amp[gname] += (a - s.amp[gname]) * min(1, dt * 4)
	return strideOf(rig, s, gname, s.amp[gname])
end

local function gaitPose(rig, s, gname, t, jaw)
	local st, cv = STYLE[rig][gname], CURVES[gname]
	local hunt = gname == "Walk" and s.hunt or 0
	local T, S = LEG[rig][1] * s.scale, LEG[rig][2] * s.scale
	local chA, ckA = rad(st.ch + 14 * hunt), rad(st.ck + 24 * hunt)
	local u = s.u
	local c1, s1 = cos(TAU * u), sin(TAU * u)
	local o = {}
	local ext, bump = 0, 0
	for side, sg in pairs(SIDES) do
		local h, k, a, hike = legAngles(st, cv, u, side, chA, ckA, s.amp[gname])
		o[side .. "hip"] = P(h, 0, -sg * hike)
		o[side .. "knee"] = P(-k)
		o[side .. "ankle"] = P(a)
		ext = max(ext, T * cos(h) + S * cos(h - k))
		if st.flight then
			local uu = (u + (side == "R" and (st.legOff or 0.5) or 0)) % 1
			local x = (uu - cv.stance) / (0.5 - cv.stance)
			if x > 0 and x < 1 then bump += st.flight * s.scale * sin(math.pi * x) end
		end
	end
	local py = ext - (T + S) + bump
	if st.quad then -- the front legs carry it while both hind legs are folded
		py = max(py, T * cos(chA) + S * cos(chA - ckA) - (T + S) - 0.3 * s.scale)
	end
	local constP = rad(st.lean - 10 * hunt)
	local lean = constP + rad(st.pitch) * cos(2 * TAU * u)
	-- pelvis: sways over the stance foot, rotates with the swing leg, drops on the swing side
	local rootYaw = st.spine and -rad(st.yaw) * c1 or rad(st.yaw) * c1 -- single-torso rigs follow the shoulders
	local roll = -rad(st.roll) * s1 + rad(st.rollBias)
	o.root = P(lean, rootYaw, roll, py, 0, -st.lat * s.scale * s1)
	local chestP, chestY, chestR = lean, rootYaw, roll
	if st.spine then
		local sp = rad(st.spine) + (st.flex and rad(st.flex) * cos(TAU * (u + 0.25)) or 0)
			+ (gname == "Run" and rad(1.5) * sin(t * 8.5) or 0)
		local sy = rad(st.yaw + st.chestYaw) * c1
		local sr = rad(st.roll) * s1 * 0.6
		o.spine = P(sp, sy, sr)
		constP += rad(st.spine)
		chestP, chestY, chestR = lean + sp, rootYaw + sy, roll + sr
	end
	for side, sg in pairs(SIDES) do
		local sh, el, wr
		if st.quad then -- front legs of the gallop, half a cycle after the hind legs
			local ul = (u + st.armOff + (side == "R" and st.legOff or 0)) % 1
			sh = ev(cv.hip, ul) * st.armAmp + rad(st.sh)
			el = rad(12) + ev(cv.knee, ul) * 0.5
			wr = -rad(25) + ev(cv.ankle, ul)
		else -- counter-swing to the same-side leg, lagging like a pendulum, elbow bends on the forward swing
			local sa = -cos(TAU * ((u + (side == "R" and 0.5 or 0) - st.lag) % 1))
			sh = rad(st.sh + 22 * hunt) + rad(st.swing) * sa * s.amp[gname]
			el = rad(st.el + 16 * hunt) + rad(st.elSwing) * max(0, sa)
			wr = rad(12) + rad(4) * nz(s, t, 20 + sg)
		end
		o[side .. "shoulder"] = P(sh - chestP + rad(2) * nz(s, t, 10 + sg), 0, -sg * rad(st.out) - chestR)
		o[side .. "elbow"] = P(el)
		o[side .. "wrist"] = P(wr)
	end
	local nx = rad(st.head) - constP - st.stab * (chestP - constP)
	local ny = -st.stab * chestY + s.sweep * 0.5 * hunt + rad(3) * nz(s, t, 30)
	headLayer(o, rig, nx, ny, -st.stab * chestR + rad(st.headRoll))
	o.jaw = P(-rad(JAW0[rig] + jaw * 24 + (gname == "Run" and abs(sin(TAU * u * 2)) * 14 or 2)))
	return o
end

-- standing: breathing, weight shifting from leg to leg, small drifting noise on every joint
local function standPose(rig, s, t, now, dt, jaw)
	local st = STAND[rig]
	local hunt = s.hunt
	if now >= s.wsNext then
		s.wsT = -s.wsT
		s.wsNext = now + st.wsGap[1] + math.random() * (st.wsGap[2] - st.wsGap[1])
	end
	s.ws += (s.wsT - s.ws) * min(1, dt * 1.8)
	local ws, N = s.ws * st.wsA, st.nz
	local T, S = LEG[rig][1] * s.scale, LEG[rig][2] * s.scale
	local chA, ckA = rad(st.ch + 16 * hunt), rad(st.ck + 28 * hunt)
	local b = sin(t * TAU * st.br[1]) + st.ragged * nz(s, t * 6, 40)
	local A = st.br[2]
	local o = {}
	local ext = 0
	for side, sg in pairs(SIDES) do
		local free = max(0, side == "R" and -ws or ws) -- the unloaded leg relaxes: knee bends, heel lifts
		local h = chA + rad(5) * free + rad(1.5) * nz(s, t, 50 + sg)
		local k = ckA + rad(14) * free
		o[side .. "hip"] = P(h, 0, -sg * rad(3))
		o[side .. "knee"] = P(-k)
		o[side .. "ankle"] = P(k - h - rad(6) * free)
		ext = max(ext, T * cos(h) + S * cos(h - k))
	end
	local constP = rad(st.lean - 14 * hunt)
	local lean = constP + (st.spine and 0 or rad(1.6) * A * b) + rad(1.5) * nz(s, t, 1) * N
	local yaw = rad(3) * nz(s, t, 2) * N + s.sweep * 0.25 * hunt
	local roll = rad(st.rollBias) + 0.045 * ws + rad(1) * nz(s, t, 3) * N
	o.root = P(lean, yaw, roll, ext - (T + S) + 0.02 * A * b * s.scale, 0, 0.17 * ws * s.scale)
	local chestP = lean
	if st.spine then
		local sp = rad(st.spine - 10 * hunt) + rad(1.6) * A * b
		o.spine = P(sp, yaw * 0.6, -roll * 0.5)
		constP += rad(st.spine - 10 * hunt)
		chestP = lean + sp
	end
	for side, sg in pairs(SIDES) do
		o[side .. "shoulder"] = P(rad(st.sh + 24 * hunt) - chestP - rad(1.2) * A * b + rad(2.5) * nz(s, t, 10 + sg) * N, 0,
			-sg * rad(st.out) - roll)
		o[side .. "elbow"] = P(rad(st.el + 16 * hunt) + rad(4) * nz(s, t, 12 + sg) * N)
		o[side .. "wrist"] = P(rad(12) + rad(8) * nz(s, t * 2, 14 + sg))
	end
	local nx = rad(st.head + 10 * hunt) - constP - 0.7 * (chestP - constP) + rad(3) * nz(s, t, 31) * N
	local ny = s.sweep * (rig == "BR" and 0.4 or 0.7) * hunt + rad(5) * nz(s, t * 0.6, 32) * N
	headLayer(o, rig, nx, ny, rad(st.headRoll) - roll * 0.8 + rad(3) * nz(s, t, 33) * N)
	o.jaw = P(-rad(JAW0[rig] + jaw * 24 + max(0, b) * 3 * A + hunt * abs(sin(t * 9)) * 6))
	return o
end

-- BR crouched on its haunches; agitated = trembling
local function sitPose(s, t, jaw, agit)
	local o = {}
	local b = sin(t * TAU * 0.3)
	local tw = agit > 1.2 and (sin(t * 15) * 0.06 + cos(t * 21) * 0.035) or sin(t * 1.1) * 0.032
	o.root = P(rad(-12) + rad(1.2) * nz(s, t, 1), rad(2) * nz(s, t, 2), rad(1.5) * nz(s, t, 3), -1.4 + b * 0.02, 0.2)
	o.spine = P(rad(-20) + b * 0.08, rad(3) * nz(s, t, 4), sin(t * 1.1) * 0.03)
	o.neck = P(rad(14) + rad(3) * nz(s, t, 5), tw * 0.45 + rad(6) * nz(s, t * 0.5, 6), tw)
	o.head = P(rad(12) + b * 0.04, tw, sin(t * 1.5) * 0.06)
	o.jaw = P(-rad(10 + jaw * 28 + b * 4 + abs(tw) * 16))
	for side, sg in pairs(SIDES) do
		o[side .. "hip"] = P(rad(78), sg * rad(10), sg * rad(-8))
		o[side .. "knee"] = P(rad(-80))
		o[side .. "ankle"] = P(rad(10))
		o[side .. "shoulder"] = P(rad(42) + b * 0.06 + rad(4) * nz(s, t, 7 + sg), 0, sg * rad(-10))
		o[side .. "elbow"] = P(rad(32) + rad(6) * nz(s, t, 9 + sg))
		o[side .. "wrist"] = P(rad(18) + rad(10) * nz(s, t * 2, 11 + sg))
	end
	return o
end

-- idle actions: additive clips with an envelope; x = 0..1 progress, sg = random side
local ACT = {
	tilt = function(o, x, sg) -- slow curious tilt, snapped back
		local k = env(x, 0.4, 0.05)
		add(o, "neck", 3, sg * rad(50) * k); add(o, "neck", 2, sg * rad(10) * k); add(o, "head", 3, sg * rad(12) * k)
	end,
	crack = function(o, x, sg, t) -- three jerks of the neck
		local p = x * 3
		local f = p % 1
		local v = f < 0.12 and f / 0.12 or (1 - (f - 0.12) / 0.88) ^ 2
		local dir = (math.floor(p) % 2 == 0) and sg or -sg
		add(o, "neck", 3, dir * rad(24) * v); add(o, "neck", 2, -dir * rad(10) * v); add(o, "root", 3, sin(t * 50) * 0.025 * v)
	end,
	look = function(o, x, sg) -- turns to look over its shoulder
		local k = env(x, 0.3, 0.3)
		add(o, "neck", 2, sg * rad(65) * k); add(o, "root", 2, sg * rad(14) * k)
	end,
	shudder = function(o, x, _, t)
		local k = env(x, 0.08, 0.5)
		add(o, "root", 3, sin(t * 47) * 0.05 * k); add(o, "root", 1, cos(t * 39) * 0.04 * k); add(o, "neck", 3, sin(t * 31) * 0.12 * k)
		add(o, "Lshoulder", 1, sin(t * 53) * 0.14 * k); add(o, "Rshoulder", 1, cos(t * 57) * 0.14 * k)
	end,
	twitch = function(o, x, sg, t) -- one arm spasms
		local k = env(x, 0.04, 0.6)
		local sd = sg > 0 and "L" or "R"
		add(o, sd .. "shoulder", 1, rad(38) * k + sin(t * 61) * 0.08 * k); add(o, sd .. "elbow", 1, rad(45) * k)
		add(o, sd .. "wrist", 1, -rad(40) * k)
	end,
	sniff = function(o, x) -- head pushed forward, quick short sniffs
		local k = env(x, 0.2, 0.25)
		add(o, "root", 1, -rad(6) * k); add(o, "neck", 1, -rad(10) * k + sin(x * TAU * 6) * rad(5) * k); add(o, "jaw", 1, -rad(6) * k)
	end,
	heave = function(o, x) -- one deep, slow breath
		local k = sin(math.pi * x)
		add(o, "spine", 1, rad(7) * k); add(o, "neck", 1, rad(9) * k); add(o, "jaw", 1, -rad(14) * k)
		add(o, "Lshoulder", 3, rad(6) * k); add(o, "Rshoulder", 3, -rad(6) * k)
	end,
	lean = function(o, x) -- leans toward you while the head stays level
		local k = env(x, 0.45, 0.4)
		add(o, "root", 1, -rad(14) * k); add(o, "neck", 1, rad(13) * k)
	end,
	claw = function(o, x) -- flexes its claws
		local k = env(x, 0.15, 0.3)
		for side, g in pairs(SIDES) do
			add(o, side .. "shoulder", 1, rad(22) * k); add(o, side .. "elbow", 1, rad(30) * k)
			add(o, side .. "wrist", 1, sin(x * TAU * 3 + g) * rad(35) * k)
		end
	end,
	gnaw = function(o, x) -- sit: hands to the mouth, tearing at something
		local k = env(x, 0.15, 0.2)
		add(o, "neck", 1, -rad(16) * k); add(o, "head", 1, -rad(14) * k); add(o, "head", 2, sin(x * TAU * 2.5) * rad(8) * k)
		for side, g in pairs(SIDES) do
			local pull = sin(x * TAU * 4 + (g > 0 and 0 or math.pi)) * rad(12)
			add(o, side .. "shoulder", 1, (rad(34) + pull) * k); add(o, side .. "elbow", 1, (rad(70) - pull) * k)
		end
		add(o, "jaw", 1, -rad(22) * abs(sin(x * TAU * 5)) * k)
	end,
	rock = function(o, x) -- sit: rocks back and forth
		local k = env(x, 0.2, 0.2)
		add(o, "root", 1, sin(x * TAU * 2) * rad(7) * k); add(o, "spine", 1, sin(x * TAU * 2 - 0.7) * rad(6) * k)
	end,
	listen = function(o, x, sg) -- sit: head snaps up, freezes, tilts
		local k = env(x, 0.04, 0.25)
		add(o, "spine", 1, rad(9) * k); add(o, "neck", 1, rad(22) * k); add(o, "head", 1, rad(8) * k)
		add(o, "neck", 3, sg * rad(20) * ss(0.35, 0.6, x) * k)
	end,
}
local DUR = { tilt = 3.2, crack = 0.9, look = 3, shudder = 0.7, twitch = 0.5, sniff = 1.6, heave = 2.6, lean = 4, claw = 1.8,
	gnaw = 3.5, rock = 4, listen = 2.8 }
local ACTS = {
	A4 = { "tilt", "crack", "look", "shudder", "twitch", "sniff", "heave" },
	M333 = { "tilt", "look", "lean", "twitch", "heave" },
	BR = { "tilt", "crack", "look", "shudder", "sniff", "heave", "claw" },
	BRSit = { "gnaw", "gnaw", "rock", "listen", "claw", "crack" },
}
local GAP = { A4 = { 2.5, 6 }, M333 = { 5, 11 }, BR = { 2.5, 6 } }
local MOVE_OK = { crack = true, twitch = true, tilt = true, shudder = true }

local function runActions(s, o, rig, key, now, t, moving)
	local a = s.act
	if a and a.key ~= key then a = nil; s.act = nil end
	if not a then
		if now < s.actNext or rig == "M333" and moving then return end
		local list = ACTS[key]
		local name = list[math.random(#list)]
		if s.hunt > 0.5 and table.find(list, "sniff") and math.random() < 0.5 then name = "sniff" end
		if moving and not MOVE_OK[name] then s.actNext = now + 1.5; return end
		a = { key = key, name = name, t0 = now, dur = DUR[name] * (0.85 + math.random() * 0.3), sg = math.random() < 0.5 and -1 or 1 }
		s.act = a
	end
	local x = (now - a.t0) / a.dur
	if x >= 1 then
		s.act = nil
		local g = GAP[rig]
		s.actNext = now + (g[1] + math.random() * (g[2] - g[1])) * (s.hunt > 0.5 and 0.5 or 1)
		return
	end
	ACT[a.name](o, x, a.sg, t)
end

-- hammer blows on a door / at a victim: slow raise, violent strike, recoil. u = 0..1 within one blow
local function slamPose(ph, jaw)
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
	for side, sg in pairs(SIDES) do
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
	local function to(k, i, v) if o[k] then o[k][i] = o[k][i] + (v - o[k][i]) * sq end end
	add(o, "root", 1, -0.3 * sq); add(o, "root", 2, sin(t * 1.3) * 0.22 * sq); add(o, "root", 3, sin(t * 1.9) * 0.1 * sq)
	add(o, "neck", 1, 0.35 * sq); add(o, "neck", 3, 0.35 * sq)
	for side, sg in pairs(SIDES) do
		local grip = sg > 0 and pull or 1 - pull
		to(side .. "shoulder", 1, rad(140 + grip * 16) + shake); to(side .. "shoulder", 3, sg * -rad(34 + grip * 8))
		to(side .. "elbow", 1, rad(30 + (1 - grip) * 34)); to(side .. "wrist", 1, rad(-28) + shake)
		add(o, side .. "hip", 1, 0.35 * sq); add(o, side .. "knee", 1, -0.55 * sq)
	end
end

local function lowestY(p)
	local h, lo = p.Size / 2, math.huge
	for _, c in ipairs({ Vector3.new(1, 1, 1), Vector3.new(-1, 1, 1), Vector3.new(1, -1, 1), Vector3.new(-1, -1, 1),
		Vector3.new(1, 1, -1), Vector3.new(-1, 1, -1), Vector3.new(1, -1, -1), Vector3.new(-1, -1, -1) }) do
		lo = min(lo, (p.CFrame * (h * c)).Y)
	end
	return lo
end

-- hands never sink into the floor (gallop, reaching, squeezing): bend the elbow until the hand rests on it
local function handFloor(s, pose, dt)
	if not s.floorY then return end
	for side in pairs(SIDES) do
		local hand = s.hands[side]
		if hand then
			local y = lowestY(hand) - s.floorY
			if y < 0.1 then s.hl[side] = min(1.3, s.hl[side] + (0.1 - y) * dt * 5) else s.hl[side] *= 1 - min(1, dt * 1.5) end
			if s.hl[side] > 0.001 then
				add(pose, side .. "elbow", 1, s.hl[side])
				add(pose, side .. "shoulder", 1, -s.hl[side] * 0.35)
			end
		end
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
			local rig = model:GetAttribute("AnimRig") or "A4"
			if not LEG[rig] then rig = "A4" end
			local s = getState(model, rig)
			if s then
				smoothRoot(s, now, dt)
				local state = model:GetAttribute("AnimState") or "Idle"
				local agit = tonumber(model:GetAttribute("AnimSpeed")) or 1
				local jaw = clamp(tonumber(model:GetAttribute("JawOpen")) or 0, 0, 1)
				local t = now + s.seed
				local sitting = state == "Sit" and rig == "BR"

				-- measured horizontal speed, turn rate and acceleration
				local pos = s.root.Position
				local d = Vector3.new(pos.X - s.lastPos.X, 0, pos.Z - s.lastPos.Z).Magnitude
				s.lastPos = pos
				if d > 6 then d = 0 end
				s.speed = s.speed + (d / dt - s.speed) * min(1, dt * 8)
				local lv = s.root.CFrame.LookVector
				local yaw = math.atan2(-lv.X, -lv.Z)
				local dy = ((yaw - (s.lastYaw or yaw)) + math.pi) % TAU - math.pi
				s.lastYaw = yaw
				s.yawRate += (clamp(dy / dt, -6, 6) - s.yawRate) * min(1, dt * 5)
				s.acc += (clamp((s.speed - s.prevSpeed) / dt, -40, 40) - s.acc) * min(1, dt * 4)
				s.prevSpeed = s.speed

				-- 3:33's AnimSpeed is its speed ratio, not agitation, so it never hunt-crouches while walking
				local huntT = (state == "Idle" or state == "Walk" and rig ~= "M333") and clamp((agit - 1.2) / 0.25, 0, 1) or 0
				s.hunt += (huntT - s.hunt) * min(1, dt * 2.5)
				-- a walk faster than the longest comfortable stride breaks into a run, like a real walk-run transition
				local wcap = state == "Walk" and not STYLE[rig].Run.quad and strideOf(rig, s, "Walk", MAXAMP.Walk) * MAXCAD.Walk or 0
				local runT = state == "Run" and 1 or wcap > 0 and clamp((s.speed - wcap) / (0.35 * wcap), 0, 1) or 0
				s.runW += (runT - s.runW) * min(1, dt * 4)
				s.moveW += (clamp((s.speed - 0.3) / 0.9, 0, 1) - s.moveW) * min(1, dt * 6)
				if s.hunt > 0.01 then -- hunting: the head sweeps in held steps with fast jerks between them
					local cyc = (t * 0.45) % 1
					local step = math.floor(cyc * 4) / 4 + ((cyc * 4) % 1) ^ 6 / 4
					s.sweep = sin(step * TAU) * 0.9
				end
				if s.moveW > 0.01 then
					local sw = gaitStride(rig, s, "Walk", dt)
					local stride = s.runW > 0.01 and sw + (gaitStride(rig, s, "Run", dt) - sw) * s.runW or sw
					s.u = (s.u + d / stride) % 1
				end

				if not sitting then sampleDuck(model, s, now) else s.duckT = 0 end
				s.duck = s.duck + (s.duckT - s.duck) * min(1, dt * 7)

				local pose
				if state == "Slam" then
					s.slamPh = (s.slamPh or 0) + dt * TAU * 0.9 * clamp(agit, 0.6, 2.4)
					pose = slamPose(s.slamPh, jaw)
				else
					local still
					if s.moveW < 0.99 then
						still = sitting and sitPose(s, t, jaw, agit) or standPose(rig, s, t, now, dt, jaw)
					end
					if s.moveW > 0.01 then
						local g = gaitPose(rig, s, "Walk", t, jaw)
						if s.runW > 0.01 then g = lerpPose(g, gaitPose(rig, s, "Run", t, jaw), s.runW) end
						pose = still and lerpPose(still, g, s.moveW) or g
					else
						pose = still
					end
					runActions(s, pose, rig, sitting and "BRSit" or rig, now, t, s.moveW > 0.5)
					-- lean into turns, head leads the turn, pitch with acceleration
					add(pose, "root", 3, clamp(s.yawRate * 0.05, -0.18, 0.18) * s.moveW)
					add(pose, "neck", 2, clamp(s.yawRate * 0.22, -0.5, 0.5))
					add(pose, "root", 1, -clamp(s.acc * 0.006, -0.12, 0.12))
				end
				-- doorway: drop the root and bend; squeeze when it is really tight
				if pose.root then pose.root[4] = pose.root[4] - 1.4 * s.duck; pose.root[1] = pose.root[1] - 0.2 * s.duck end
				for side in pairs(SIDES) do
					if pose[side .. "hip"] then pose[side .. "hip"][1] += 0.3 * s.duck end
					if pose[side .. "knee"] then pose[side .. "knee"][1] -= 0.5 * s.duck end
				end
				local sq = clamp((s.duck - 0.3) / 0.4, 0, 1)
				if sq > 0.01 and not sitting and state ~= "Slam" then
					squeeze(pose, sq, t)
					if sq > 0.6 and s.sqNext < now then
						s.sqNext = now + 6
						pcall(SharedAudio.playSFX, "squeeze_doorway", s.root)
					end
				end
				-- A4/M333 have no waist or head joint: fold them into root/neck
				if rig ~= "BR" then
					local sp, hd = pose.spine, pose.head
					if sp and pose.root then for i = 1, 3 do pose.root[i] += sp[i] end end
					if hd and pose.neck then for i = 1, 3 do pose.neck[i] += hd[i] end end
					pose.spine, pose.head = nil, nil
				end
				-- the torso bends, yaws, rolls and sways on top of the legs: keep the legs world-relative and feet planted
				if pose.root then
					local r = pose.root
					local L, hd = r[1], (HIP_DROP[rig] or 0) * s.scale
					r[5] += hd * sin(L)
					r[4] -= hd * (1 - cos(L))
					local legLen = (LEG[rig][1] + LEG[rig][2]) * s.scale
					for side in pairs(SIDES) do
						local hp = pose[side .. "hip"]
						if hp then
							hp[1] -= L; hp[2] -= r[2]; hp[3] -= r[3] + r[6] / legLen
						end
					end
				end

				handFloor(s, pose, dt)

				-- springs
				for key, tgt in pairs(pose) do
					local name = jointName(rig, key)
					local m = name and s.j[name]
					if m then
						local grp = SPRING[(key:gsub("^[LR]", ""))] or SPRING.root
						local ch = s.ch[name]
						if not ch then ch = { x = table.clone(tgt), v = { 0, 0, 0, 0, 0, 0 } }; s.ch[name] = ch end
						local wn, z = grp[1], grp[2]
						if state == "Slam" then wn *= 1.8 end -- strikes must land hard
						local k, cdamp = wn * wn, 2 * z * wn
						for i = 1, 6 do
							local a = k * (tgt[i] - ch.x[i]) - cdamp * ch.v[i]
							ch.v[i] += a * dt
							ch.x[i] += ch.v[i] * dt
						end
						local x = ch.x
						m.Transform = CFrame.new(x[6], x[4], x[5]) * CFrame.Angles(x[1], x[2], x[3])
					end
				end

				-- uncanny head layer on top (never fed back into the springs): wrong tilt, stares at THIS player, rare snaps
				local hName = NAMES[rig].head or NAMES[rig].neck
				local hm = s.j[hName]
				if hm and hm.Part0 and hm.Part1 and not sitting then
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
							local yw = clamp(math.atan2(-ld.X, -ld.Z), rad(-75), rad(75))
							local pitch = clamp(math.atan2(ld.Y, Vector2.new(ld.X, ld.Z).Magnitude), rad(-35), rad(35))
							want = CFrame.fromOrientation(pitch, yw, 0)
						end
					end
					s.look = s.look:Lerp(want, min(1, dt * 2.2))
					hm.Transform = hm.Transform * s.look * s.tilt * (now < s.snapUntil and s.snap or CFrame.identity)
				end
			end
		end
	end
end)
