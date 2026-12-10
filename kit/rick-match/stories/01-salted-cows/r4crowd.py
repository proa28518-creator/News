"""r4 t6: CROWD - nothing passes through anything (2026-11-30).
User: "the cows go through the character, there should be no character, item, or cow that goes through each other".
Every runner is simulated in 2D with a body footprint (discs along its spine). It steers round people, props, standing
cows and the other runners and never overlaps them (positional correction every substep). It stops on a spaced resting
spot, and its gait is driven by the distance it actually covered (animated NLA strip time), so the hooves stay planted."""
import bpy, math
from mathutils import Vector
from r4lib import cow_act, top_of, _strip


def cow_footprint(arm, yaw):
    """discs (offset along the heading, radius) covering the cow's body, from its mesh bounds at the current pose"""
    top = top_of(arm); bpy.context.view_layer.update()
    body = next((o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)), None)
    F = Vector((math.cos(yaw), math.sin(yaw), 0)); Sd = Vector((-F.y, F.x, 0)); c = Vector((top.location.x, top.location.y, 0))
    if body is None: return [(-0.6, 0.48), (0.0, 0.5), (0.6, 0.48), (1.05, 0.28)]
    mw = body.matrix_world; W = [mw @ Vector(b) for b in body.bound_box]
    fs = [(Vector((p.x, p.y, 0)) - c).dot(F) for p in W]; ss = [abs((Vector((p.x, p.y, 0)) - c).dot(Sd)) for p in W]
    back, front, half = min(fs), max(fs), max(ss) * 0.82
    r = max(0.25, half); discs = []; x = back + r
    while x < front - r * 0.6: discs.append((x, r)); x += r * 0.9
    discs.append((front - r * 0.55, r * 0.55))   # head / muzzle: narrower
    return discs


SKIP = ("cow", "toon", "card", "ground", "terrain", "sky", "grass", "straw", "grain", "cam", "dust", "cloud", "hill", "field", "sun", "moon")


def prop_discs(center, radius, skip=SKIP, extra_skip=()):
    """2D discs covering every solid prop (mesh) near the action: its world bbox footprint, the long axis covered by discs"""
    out = []; c2 = Vector((center[0], center[1], 0))
    for o in bpy.data.objects:
        nm = o.name.lower()
        if o.type != "MESH" or o.hide_render or any(k in nm for k in skip + tuple(extra_skip)): continue
        if any(m.type == "ARMATURE" for m in o.modifiers): continue
        anc = o.parent; rigged = False
        while anc:
            if anc.type == "ARMATURE" or anc.name.startswith(("AnimalArmature", "cow")): rigged = True; break
            anc = anc.parent
        if rigged or nm.endswith("_ink") or "_ink." in nm or nm.startswith(("animalarmature", "gt", "gl", "corn_plant", "salt_pile_anim")): continue   # grass tufts / ground litter / crops are walk-through
        if o.data and len(o.data.users_collection if hasattr(o.data, "users_collection") else []) > 0: pass
        W = [o.matrix_world @ Vector(b) for b in o.bound_box]
        P = [Vector((p.x, p.y, 0)) for p in W]; mid = sum(P, Vector()) / 8
        if (mid - c2).length > radius: continue
        hz = max(p.z for p in W) - min(p.z for p in W)
        if hz < 0.15 or hz > 6.0: continue
        best = None
        for i in range(8):
            for j in range(i + 1, 8):
                d = P[j] - P[i]
                if best is None or d.length > best.length: best = d
        if best is None or best.length < 0.12 or best.length > 9.0: continue
        if best.length < 0.35 and hz < 0.5: continue   # pebbles, sticks, tufts
        ax = best.normalized(); sd = Vector((-ax.y, ax.x, 0))
        la = [(p - mid).dot(ax) for p in P]; ls = [(p - mid).dot(sd) for p in P]
        r = max(0.12, (max(ls) - min(ls)) / 2); a0, a1 = min(la) + r, max(la) - r
        off = sd * ((max(ls) + min(ls)) / 2)
        n = max(1, int(math.ceil((a1 - a0) / (r * 0.9))) + 1) if a1 > a0 else 1
        for k in range(n):
            u = a0 + (a1 - a0) * (k / (n - 1)) if n > 1 else (a0 + a1) / 2
            out.append((mid + ax * u + off, r, o.name))
    return out


def wdiscs(p, yaw, discs):
    F = Vector((math.cos(yaw), math.sin(yaw), 0)); return [(p + F * o, r) for o, r in discs]


class Crowd:
    """statics: [(pos, r, ...)], movers: fn(f) -> [(pos, r)] (the people), agents: the running cows"""
    def __init__(self, statics, movers=None, gap=0.06):
        self.S = [(Vector((p[0], p[1], 0)), r) for p, r, *_ in statics]; self.M = movers or (lambda f: []); self.A = []; self.gap = gap

    def add(self, arm, pos, yaw, target, face_yaw, f_start, vmax, gait_v, waypoints=(), accel=5, decel=9, discs=None, retarget=True):
        a = dict(arm=arm, p=Vector((pos[0], pos[1], 0)), yaw=yaw, yaw0=yaw, s=0.0, tgt=Vector((target[0], target[1], 0)), face=face_yaw,
                 wp=[Vector((w[0], w[1], 0)) for w in waypoints], fs=f_start, vmax=vmax, acc=vmax / accel, dec=vmax / decel,
                 discs=discs or cow_footprint(arm, yaw), track=[], arrived=None, gait_v=gait_v, retarget=retarget)
        self.A.append(a); return a

    def spot_free(self, p, yaw, discs, taken, margin=0.15):
        """is a resting spot clear of statics + already taken spots (pos, yaw, discs)?"""
        mine = wdiscs(Vector((p[0], p[1], 0)), yaw, discs)
        for c, r in mine:
            for q, rq in self.S:
                if (c - q).length < r + rq + margin: return False
            for tp, ty, td in taken:
                for q, rq in wdiscs(tp, ty, td):
                    if (c - q).length < r + rq + margin: return False
        return True

    def free_near(self, a, f):
        goal = a["tgt"]; p0 = a["p"]; d = (goal - p0); d = d.normalized() if d.length > 1e-6 else Vector((1, 0, 0)); sd = Vector((-d.y, d.x, 0))
        for step in (1.2, 0.6, 0.0, 1.8):
            for lat in (0.0, 0.8, -0.8, 1.6, -1.6):
                q = p0 + d * step + sd * lat; ok = True
                for c, r in wdiscs(q, a["yaw"], a["discs"]):
                    for o, ro in self._near(a, f, 6.0):
                        if (c - o).length < r + ro + 0.12: ok = False; break
                    if not ok: break
                    for b in self.A:
                        if b is a: continue
                        for bp in ([b["p"], b["tgt"]] if not b["arrived"] else [b["p"]]):
                            for o, ro in wdiscs(bp, b["yaw"], b["discs"]):
                                if (c - o).length < r + ro + 0.12: ok = False; break
                            if not ok: break
                        if not ok: break
                    if not ok: break
                if ok: return q
        return None

    def _near(self, a, f, R=4.5):
        p = a["p"]; return [(q, rq) for q, rq in self.S + self.M(f) if (q - p).length < R + rq]

    def _push(self, a, f):
        near = self._near(a, f)
        for _ in range(4):
            for q, rq in near:
                for c, r in wdiscs(a["p"], a["yaw"], a["discs"]):
                    d = c - q; L = d.length; need = r + rq + self.gap
                    if L < need:
                        n = d.normalized() if L > 1e-6 else Vector((1, 0, 0)); a["p"] += n * (need - L)
            for b in self.A:
                if b is a or (b["p"] - a["p"]).length > 6.0: continue
                for c, r in wdiscs(a["p"], a["yaw"], a["discs"]):
                    for q, rq in wdiscs(b["p"], b["yaw"], b["discs"]):
                        d = c - q; L = d.length; need = r + rq + self.gap
                        if L < need:
                            n = d.normalized() if L > 1e-6 else Vector((0, 1, 0))
                            k = 1.0 if (b["arrived"] or f < b["fs"]) and not (a["arrived"] or f < a["fs"]) else 0.5   # a standing cow is not shoved
                            a["p"] += n * (need - L) * k
                            if k < 1.0: b["p"] -= n * (need - L) * (1 - k)

    def min_gap(self, f):
        g = 9.0; who = None
        for i, a in enumerate(self.A):
            mine = wdiscs(a["p"], a["yaw"], a["discs"])
            for q, rq in self._near(a, f):
                for c, r in mine:
                    v = (c - q).length - r - rq
                    if v < g: g, who = v, (i, "static/person")
            for j, b in enumerate(self.A[i + 1:]):
                if (b["p"] - a["p"]).length > 6.0: continue
                for c, r in mine:
                    for q, rq in wdiscs(b["p"], b["yaw"], b["discs"]):
                        v = (c - q).length - r - rq
                        if v < g: g, who = v, (i, i + 1 + j)
        return g, who

    def run(self, NF, sub=3):
        worst = (9.0, None, 0)
        for f in range(1, NF + 1):
            for k_ in range(sub):
                ff = f - 1 + (k_ + 1) / sub
                for a in self.A:
                    if ff < a["fs"] or a["arrived"]: continue
                    goal = a["wp"][0] if a["wp"] else a["tgt"]
                    to = goal - a["p"]; dist = to.length
                    if a["wp"] and dist < 1.2: a["wp"].pop(0); continue
                    want = a["vmax"] if a["wp"] else min(a["vmax"], math.sqrt(max(0.0, 2 * a["dec"] * max(0.0, dist - 0.45))))
                    dirv = to.normalized() if dist > 1e-6 else Vector((math.cos(a["yaw"]), math.sin(a["yaw"]), 0))
                    F = Vector((math.cos(a["yaw"]), math.sin(a["yaw"]), 0)); steer = Vector(); block = 9.0
                    others = self._near(a, ff) + [d for b in self.A if b is not a and (b["p"] - a["p"]).length < 6.0 for d in wdiscs(b["p"], b["yaw"], b["discs"])]
                    for c, r in wdiscs(a["p"], a["yaw"], a["discs"]):
                        for q, rq in others:
                            d = c - q; L = max(1e-6, d.length - r - rq)
                            if L < 1.4:
                                steer += d.normalized() * (1.4 - L) / 1.4
                                if (q - c).normalized().dot(F) > 0.55: block = min(block, L)
                    if dist < 1.0: steer *= 0.3
                    dv = dirv + steer * 1.3; dv = dv.normalized() if dv.length > 1e-6 else dirv
                    if block < 0.9: want *= max(0.0, (block - 0.15) / 0.75)
                    cur = a["yaw"]; dy = (math.atan2(dv.y, dv.x) - cur + math.pi) % (2 * math.pi) - math.pi
                    rate = math.radians(9.0 + 16.0 * max(0.0, 1.0 - a["s"] / a["vmax"])) / sub; a["yaw"] = cur + max(-rate, min(rate, dy))
                    head = Vector((math.cos(a["yaw"]), math.sin(a["yaw"]), 0))
                    want *= 0.35 + 0.65 * max(0.0, head.dot(dv))
                    a["s"] += max(-a["dec"] * 1.5 / sub, min(a["acc"] / sub, want - a["s"]))
                    a["p"] += head * a["s"] / sub
                    if not a["wp"] and (dist < 0.6 or (dist < 1.8 and block < 0.35)):   # settles on (or just short of) its spot - no orbiting
                        a["arrived"] = ff; a["s"] = 0.0
                    # boxed in: stuck >0.5 s near its spot -> it stops there (no shoving, no sliding, still no overlap)
                    a["stall"] = a.get("stall", 0) + 1 if a["s"] < a["vmax"] * 0.08 else 0
                    if a["stall"] > 12 * sub and dist < 4.0: a["arrived"] = ff; a["s"] = 0.0
                    if a["stall"] > 12 * sub and dist >= 4.0 and a["retarget"]:   # walled off: take the nearest free spot on the way in, and stop there
                        q = self.free_near(a, ff)
                        if q is not None: a["tgt"] = q; a["wp"] = []
                        a["stall"] = 0
                for a in self.A: self._push(a, ff)
                for a in self.A:
                    if a["arrived"]:
                        dy = (a["face"] - a["yaw"] + math.pi) % (2 * math.pi) - math.pi
                        a["yaw"] += max(-math.radians(3) / sub, min(math.radians(3) / sub, dy))
                        self._push(a, ff)
            for a in self.A: a["track"].append((f, a["p"].copy(), a["yaw"]))
            g, who = self.min_gap(f)
            if g < worst[0]: worst = (g, who, f)
        return worst

    def bake(self, gz, act="Gallop", end_act="Idle_Headlow", base_act="Idle", NF=400):
        """keys each cow's root from the sim. Gait phase = distance travelled / gait speed (wrapped, exact key at each loop
        point); run strip influence follows speed; the end action fades in on arrival."""
        ag, ab, ae = cow_act(act), cow_act(base_act), cow_act(end_act)
        af0, af1 = ag.frame_range; Lc = af1 - af0
        for a in self.A:
            arm = a["arm"]; top = top_of(arm); R0 = top.rotation_euler.z
            ad = arm.animation_data or arm.animation_data_create(); ad.action = None
            for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
            if ab: _strip(ad, ab, 1, NF, 0, "base")
            tr = ad.nla_tracks.new(); st = tr.strips.new("run", 1, ag); st.repeat = max(1.0, NF / Lc + 2); st.blend_in = 0; st.blend_out = 0
            st.use_animated_time = True; st.use_animated_influence = True
            prev = None; ph = 0.0; pph = 0.0
            for f, p, y in a["track"]:
                top.location = Vector((p.x, p.y, gz(p.x, p.y))); top.keyframe_insert("location", frame=f)
                top.rotation_euler.z = R0 + (y - a["yaw0"]); top.keyframe_insert("rotation_euler", index=2, frame=f)
                spd = (p - prev).length if prev is not None else 0.0
                ph += spd / max(1e-4, a["gait_v"])
                if prev is not None and math.floor(ph / Lc) > math.floor(pph / Lc):
                    kL = math.floor(ph / Lc) * Lc; tw = f - 1 + (kL - pph) / max(1e-6, ph - pph)
                    st.strip_time = af1; st.keyframe_insert("strip_time", frame=tw - 0.002)
                    st.strip_time = af0; st.keyframe_insert("strip_time", frame=tw + 0.002)
                st.strip_time = af0 + (ph % Lc); st.keyframe_insert("strip_time", frame=f)
                st.influence = min(1.0, spd / max(1e-4, a["vmax"] * 0.35)); st.keyframe_insert("influence", frame=f)
                prev = p.copy(); pph = ph
            fa = a["arrived"]
            if ae and fa and fa < NF: _strip(ad, ae, int(fa) - 2, NF, 6, "end")


def mesh_discs(objs, cell=0.28, zmax=1.7, gz=None):
    """tight 2D discs from the real (evaluated) vertices of objs: one disc per occupied grid cell below zmax (r4 v2)"""
    dg = bpy.context.evaluated_depsgraph_get(); cells = set()
    for o in objs:
        if o.type != "MESH": continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        for v in me.vertices:
            w = mw @ v.co; g = gz(w.x, w.y) if gz else 0.0
            if w.z - g < zmax: cells.add((int(math.floor(w.x / cell)), int(math.floor(w.y / cell))))
        oe.to_mesh_clear()
    return [(Vector(((i + 0.5) * cell, (j + 0.5) * cell, 0)), cell * 0.75) for i, j in cells]
