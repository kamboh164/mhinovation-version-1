"""Builds the MH packaging range, renders the site photography and exports the 3D studio models.

  blender -b --factory-startup -P models/build_packaging.py -- render <scene|all> <out_dir> [scale] [samples]
  blender -b --factory-startup -P models/build_packaging.py -- export
1 unit = 10 cm. Every box is made of real panels with board thickness, folds and hinges.
"""
import bpy, math, os, sys, json, base64, random
import numpy as np
from mathutils import Vector as V, Matrix as M

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "artwork")
R = math.radians
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))

# ---------------------------------------------------------------- materials
def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)

_m = {}
def mat(key, color="#ffffff", rough=.55, img=None, foil=None, coat=0., metal=0., trans=0., fiber=.05, ior=1.5, sss=0.):
    if key in _m: return _m[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    i = p.inputs
    i["Base Color"].default_value = srgb(color); i["Roughness"].default_value = rough
    i["Metallic"].default_value = metal; i["Coat Weight"].default_value = coat; i["Coat Roughness"].default_value = .06
    i["Transmission Weight"].default_value = trans; i["IOR"].default_value = ior
    i["Subsurface Weight"].default_value = sss; i["Subsurface Scale"].default_value = .1
    def tex(name, data=False):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(ART, name+".png"), check_existing=True)
        t.extension = "REPEAT"
        if data: t.image.colorspace_settings.name = "Non-Color"
        return t
    if img: nt.links.new(tex(img).outputs["Color"], i["Base Color"])
    if foil:
        f = tex(foil, True); nt.links.new(f.outputs["Color"], i["Metallic"])
        r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = rough; r.inputs["To Max"].default_value = .2
        nt.links.new(f.outputs["Color"], r.inputs["Value"]); nt.links.new(r.outputs["Result"], i["Roughness"])
    if fiber and not trans:
        co = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); b = nt.nodes.new("ShaderNodeBump")
        n.inputs["Scale"].default_value = 90; n.inputs["Detail"].default_value = 5
        b.inputs["Strength"].default_value = fiber; b.inputs["Distance"].default_value = .01
        nt.links.new(co.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], b.inputs["Height"]); nt.links.new(b.outputs["Normal"], i["Normal"])
    _m[key] = m; return m

def art(name, **k): return mat("art:"+name, img=name, **k)
def flat(c, **k): return mat("flat:"+c+str(sorted(k.items())), c, **k)
def kraft(): return flat("#c2945f", rough=.85, fiber=.16)
def flute(): return mat("flute", img="flute", rough=.9, fiber=0)

# ---------------------------------------------------------------- panels
class Box:
    """Nodes are hinges; panels are authored in the closed position."""
    def __init__(s, name):
        s.name = name; s.nodes = {}; s.panels = []
        s.root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(s.root)
        s.nodes["base"] = (s.root, V((0, 0, 0)), None, None)
    def node(s, name, parent, pivot, anim):
        e = bpy.data.objects.new(f"{s.name}:{name}", None); bpy.context.scene.collection.objects.link(e)
        e.parent = s.nodes[parent][0]; e.location = V(pivot) - s.nodes[parent][1]
        s.nodes[name] = (e, V(pivot), parent, anim); return e
    def pose(s, t):
        for e, pv, par, a in s.nodes.values():
            if not a: continue
            if "axis" in a: e.rotation_euler = [R(a["deg"])*t*c for c in a["axis"]]
            else: e.location = pv - s.nodes[par][1] + V(a["move"])*t
        return s
    def place(s, x=0, y=0, rz=0, z=0, rx=0, ry=0):
        s.root.location = (x, y, z); s.root.rotation_euler = (R(rx), R(ry), R(rz)); return s
    def panel(s, node, o, x, y, w, h, t, out, inn, edge=None, slot="plain", bev=.3, flip=False):
        """o = lower-left corner of the printed face, x/y = its directions, board grows inwards."""
        x, y = V(x), V(y); n = x.cross(y); o = V(o) - s.nodes[node][1]
        me = bpy.data.meshes.new(slot); L = [(0,0,0),(w,0,0),(w,h,0),(0,h,0),(0,0,-t),(w,0,-t),(w,h,-t),(0,h,-t)]
        vs = [o + x*a + y*b + n*c for a, b, c in L]
        fs = [(0,1,2,3),(5,4,7,6),(4,5,1,0),(1,5,6,2),(3,2,6,7),(4,0,3,7)]
        me.from_pydata(vs, [], fs); uv = me.uv_layers.new(name="UV")
        k = 1/(8*t) # flute repeat matches board thickness
        U = [(0,0),(1,0),(1,1),(0,1), *(((1,1),(0,1),(0,0),(1,0)) if flip else ((1,0),(0,0),(0,1),(1,1))),
             (0,0),(w*k,0),(w*k,1),(0,1), (0,1),(0,0),(h*k,0),(h*k,1),
             (0,1),(w*k,1),(w*k,0),(0,0), (0,0),(0,1),(h*k,1),(h*k,0)]
        for l, c in zip(uv.data, U): l.uv = c
        for m in (out, inn, edge or inn): me.materials.append(m)
        for p, i in zip(me.polygons, (0,1,2,2,2,2)): p.material_index = i; p.use_smooth = True
        ob = bpy.data.objects.new(f"{s.name}:{slot}", me); bpy.context.scene.collection.objects.link(ob); ob.parent = s.nodes[node][0]
        b = ob.modifiers.new("fold", "BEVEL"); b.width = t*bev; b.segments = 3; b.limit_method = "NONE"
        ob.modifiers.new("normals", "WEIGHTED_NORMAL").keep_sharp = True
        s.panels.append((node, slot, ob)); return ob
    def wall(s, node, side, W, D, z0, h, t, out, inn, edge=None, slot=None, inset=0):
        w2, d2 = W/2, D/2; i = inset
        o, x, w = {"front": ((-w2+i,-d2,z0), X, W-2*i), "right": ((w2,-d2+i,z0), Y, D-2*i),
                   "back": ((w2-i,d2,z0), -X, W-2*i), "left": ((-w2,d2-i,z0), -Y, D-2*i)}[side]
        return s.panel(node, o, x, Z, w, h, t, out, inn, edge, slot or side)

def mailer(name, top, front, inside, side, board=None, W=2.4, D=1.7, H=.7, t=.032, lid_deg=-108, edge=None):
    b = Box(name); e = edge or flute(); inn = board or kraft(); hz = H
    b.panel("base", (-W/2, D/2, 0), X, -Y, W, D, t, inn, inn, e, "bottom")
    b.wall("base","front",W,D,0,H-t*1.1,t*1.9,front,inn,e)
    for s in ("left","right"): b.wall("base",s,W,D,0,H-t*1.1,t*1.9,side,inn,e,"side",inset=t*.6)
    b.wall("base","back",W,D,0,H-t*.2,t,side,inn,e,"side",inset=t*.6)
    b.node("lid","base",(0,D/2,H-t/2),{"axis":(1,0,0),"deg":lid_deg})
    b.panel("lid",(-W/2,-D/2,hz),X,Y,W,D,t,top,inside,e,"top",flip=True)  # inside print reads upright once open
    f = .52; g = t*2.1 # tuck flap sits behind the front wall when closed
    b.node("flap","lid",(0,-D/2+g,H-t),{"axis":(1,0,0),"deg":-38})
    b.panel("flap",(-W/2+.09,-D/2+g,H-t-f),X,Z,W-.18,f,t,side,inside if slot_inside_plain(inside) else side,e,"flap")
    for sgn, sl in ((1,"earR"),(-1,"earL")):
        b.node(sl,"lid",(sgn*(W/2-g),0,H-t),{"axis":(0,1,0),"deg":-sgn*28})
        x = Y if sgn>0 else -Y
        b.panel(sl,(sgn*(W/2-g),-sgn*(D/2-.16),H-t-.42),x,Z,D-.42,.42,t,side,side,e,"flap")
    return b
def slot_inside_plain(m): return m.name.startswith("flat")

def rigid(name, top, side, inner, W=1.9, D=1.9, H=.85, t=.05, lidh=.36, lift=(0,0,1.15)):
    b = Box(name); g = .018; w, d = W-2*(t+g), D-2*(t+g)
    b.panel("base",(-w/2,d/2,0),X,-Y,w,d,t,inner,inner,inner,"bottom")
    for s in ("front","right","back","left"): b.wall("base",s,w,d,0,H-t-.01,t,side if lidh>.5 else inner if False else side,inner,side,"wall")
    b.node("lid","base",(0,0,H),{"move":lift})
    b.panel("lid",(-W/2,-D/2,H),X,Y,W,D,t,top,inner,side,"top",bev=.2)
    for s in ("front","right","back","left"): b.wall("lid",s,W,D,H-lidh,lidh-.002,t,side,inner,side,"front" if s=="front" else "side")
    return b

def tuck(name, front, side, inner, top=None, W=1.2, D=.8, H=1.9, t=.016, back=None):
    b = Box(name); top = top or side
    b.panel("base",(-W/2,D/2,0),X,-Y,W,D,t,side,inner,inner,"bottom")
    b.wall("base","front",W,D,0,H,t,front,inner,inner); b.wall("base","back",W,D,0,H,t,back or front,inner,inner,"back")
    for s in ("left","right"): b.wall("base",s,W,D,0,H,t,side,inner,inner,"side",inset=t*.3)
    b.node("lid","base",(0,D/2-t,H),{"axis":(1,0,0),"deg":-118})
    b.panel("lid",(-W/2+.008,-D/2+t,H+t*.6),X,Y,W-.016,D-t*1.6,t,top,inner,inner,"top")
    b.node("flap","lid",(0,-D/2+t*2.4,H),{"axis":(1,0,0),"deg":-32})
    b.panel("flap",(-W/2+.05,-D/2+t*2.4,H-.3),X,Z,W-.1,.3,t,inner,inner,inner,"flap")
    for sgn, sl in ((1,"earR"),(-1,"earL")):
        b.node(sl,"base",(sgn*(W/2-t),0,H-t),{"axis":(0,1,0),"deg":sgn*72})
        b.panel(sl,(sgn*(W/2-t) if sgn<0 else W/2-t-W*.36,-D/2+.06,H-t),X,Y,W*.36,D-.12,t,inner,inner,inner,"flap")
    return b

def sleeve(name, band, side, tray, inner, W=2.3, D=1.5, H=.6, t=.022, slide=1.05, cut=.0):
    b = Box(name); g=.02; w,d,h = W-.04, D-2*(t+g), H-2*(t+g)
    b.panel("base",(-W/2,-D/2,H),X,Y,W,D,t,band,inner,inner,"top"); b.panel("base",(-W/2,D/2,0),X,-Y,W,D,t,side,inner,inner,"bottom")
    for s in ("front","back"): b.wall("base",s,W,D,t*.3,H-t*.6,t,side,inner,inner,"front")
    b.node("lid","base",(0,0,0),{"move":(slide,0,0)}); z=t+g/2
    b.panel("lid",(-w/2,d/2,z),X,-Y,w,d,t,tray,inner,inner,"trayb")
    for s in ("front","right","back","left"): b.wall("lid",s,w,d,z,h,t,tray,inner,inner,"tray")
    return b

# ---------------------------------------------------------------- props
def link(name, me): 
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def lathe(name, prof, m, seg=72, loc=(0,0,0), rot=(0,0,0)):
    vs, fs, n = [], [], len(prof)
    for i in range(seg):
        a = 2*math.pi*i/seg
        vs += [(r*math.cos(a), r*math.sin(a), z) for r, z in prof]
    for i in range(seg):
        j = (i+1)%seg
        fs += [(i*n+k, j*n+k, j*n+k+1, i*n+k+1) for k in range(n-1)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); me.materials.append(m)
    uv = me.uv_layers.new(name="UV")
    zs = [z for _, z in prof]; lo, hi = min(zs), max(zs)
    for p in me.polygons:
        p.use_smooth = True; i = p.index//(n-1)
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; a = vi//n
            u = a/seg if not (i == seg-1 and a == 0) else 1.
            uv.data[li].uv = (u*3, (prof[vi%n][1]-lo)/(hi-lo))
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = link(name, me); o.location = loc; o.rotation_euler = [R(a) for a in rot]
    o.modifiers.new("edges","EDGE_SPLIT").split_angle = R(40); return o
def rnd(r, z0, z1, c=.03):  # rounded cylinder profile
    a = [(r-c+c*math.sin(R(q)), z0+c-c*math.cos(R(q))) for q in range(0,91,18)]
    return [(0,z0)] + a + [(r-c+c*math.cos(R(q)), z1-c+c*math.sin(R(q))) for q in range(0,91,18)] + [(0,z1)]
def group(objs, loc, rot=(0,0,0)):
    e = bpy.data.objects.new("group", None); bpy.context.scene.collection.objects.link(e)
    for o in objs: o.parent = e
    e.location = loc; e.rotation_euler = [R(a) for a in rot]; return e
def dropper(loc, rot=(0,0,0), body="#f7568f", cap="#ffffff", s=1.):
    g = lathe("serum", [(0,0),(.23,0),(.26,.03),(.26,.62),(.24,.69),(.12,.75),(.11,.84),(0,.84)], flat(body, rough=.22, coat=.6, fiber=0))
    c = lathe("collar", rnd(.145,.8,1.02,.015), flat("#d8b06a", rough=.25, metal=1., fiber=0)); b = lathe("bulb", rnd(.095,1.0,1.36,.08), flat(cap, rough=.45, fiber=0))
    e = group([g,c,b], loc, rot); e.scale = (s,)*3; return e
def bottle(loc, rot=(0,0,0), glass="#0c3b2b", label="label", cap="#ffc61e", s=1.):
    g = lathe("bottle",[(0,0),(.27,0),(.3,.03),(.3,1.02),(.27,1.16),(.16,1.34),(.115,1.46),(.11,1.86),(0,1.86)], flat(glass, rough=.07, coat=1., fiber=0))
    l = lathe("label",[(.303,.26),(.303,.88)], art(label, rough=.6)); c = lathe("cap", rnd(.125,1.68,1.96,.02), flat(cap, rough=.35, fiber=0))
    e = group([g,l,c], loc, rot); e.scale = (s,)*3; return e
def jar(loc, color="#ffffff", cap="#151515", s=1., rot=(0,0,0)):
    e = group([lathe("jar", rnd(.34,0,.34,.06), flat(color, rough=.3, coat=.4, fiber=0)), lathe("lid", rnd(.35,.345,.52,.03), flat(cap, rough=.35, fiber=0))], loc, rot); e.scale=(s,)*3; return e
def candle(loc, s=1., color="#ffffff"):
    return group([lathe("glass", rnd(.33,0,.62,.05), flat(color, rough=.25, coat=.5, fiber=0)), lathe("lid", rnd(.345,.6,.7,.02), flat("#d8b06a", rough=.25, metal=1, fiber=0))], loc)
def tissue(loc, w, d, color="#ffffff", seed=1, amp=.16, hole=None):
    n = 130; rng = np.random.default_rng(seed); g = np.zeros((n,n)); u, v = np.meshgrid(np.linspace(0,1,n), np.linspace(0,1,n), indexing="ij")
    for k in range(34):  # random creases
        a = rng.uniform(0, math.pi); c = rng.uniform(-.4,1.4); f = rng.uniform(2,7)
        q = (u*math.cos(a)+v*math.sin(a)-c)*f; g += rng.uniform(.3,1)*np.abs((q%1)-.5)*2/f*1.6
    g = (g-g.min())/(g.max()-g.min())
    edge = np.minimum(np.minimum(u,1-u), np.minimum(v,1-v)); z = g*amp + np.clip(.12-edge,0,1)*1.1
    if hole:
        for hx,hy,hr in hole: z -= np.exp(-(((u-.5)*w-hx)**2+((v-.5)*d-hy)**2)/hr**2)*amp*.7
    vs = np.stack([(u-.5)*w,(v-.5)*d,z],-1).reshape(-1,3).tolist()
    fs = [(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(n-1) for j in range(n-1)]
    me = bpy.data.meshes.new("tissue"); me.from_pydata(vs,[],fs); me.materials.append(flat(color, rough=.8, fiber=0, sss=.15))
    for p in me.polygons: p.use_smooth = (seed%2==0)
    o = link("tissue", me); o.location = loc; return o
def slab(loc, dims, m, bev=.02, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = dims; bpy.ops.object.transform_apply(scale=True)
    o.location = loc; o.rotation_euler = [R(a) for a in rot]; o.data.materials.append(m)
    if bev: b = o.modifiers.new("b","BEVEL"); b.width = bev; b.segments = 4; o.modifiers.new("n","WEIGHTED_NORMAL")
    for p in o.data.polygons: p.use_smooth = True
    return o
def to(box, o):
    o.parent = box.root; return o

# ---------------------------------------------------------------- studio
def studio(color, cam, look, lens=70, key=(-4.5,-3.5,6.5), fstop=None, wall=5., focus=None, power=1., keysize=1.6, shift=(0,0)):
    if VIEW: cam, look, lens, fstop = VIEW; focus = look
    sc = bpy.context.scene; r = 2.2; pts = [(-16,0)]+[(wall-r+r*math.sin(R(a)), r-r*math.cos(R(a))) for a in range(0,91,6)]+[(wall,16)]
    vs = [(x,y,z) for x in (-40,40) for y,z in pts]; n = len(pts)
    me = bpy.data.meshes.new("cyc"); me.from_pydata(vs,[],[(i,i+n,i+n+1,i+1) for i in range(n-1)]); me.materials.append(mat("backdrop", color, rough=.9, fiber=0))
    for p in me.polygons: p.use_smooth = True
    link("backdrop", me)
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
    bg = next(x for x in sc.world.node_tree.nodes if x.type=="BACKGROUND"); bg.inputs[0].default_value = (1,1,1,1); bg.inputs[1].default_value = .42*power
    def area(loc, e, size, col=(1,1,1), aim=(0,0,.5), sy=None):
        l = bpy.data.lights.new("softbox","AREA"); l.energy = e*power; l.size = size; l.color = col
        if sy: l.shape = "RECTANGLE"; l.size_y = sy
        o = bpy.data.objects.new("softbox", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(aim)-V(loc)).to_track_quat("-Z","Y").to_euler()
    area(key, 620, keysize, (1,.97,.92)); area((5,-4,3.5), 130, 4); area((0,2.5,6), 120, 4)
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); sc.camera = o
    o.location = cam; o.rotation_euler = (V(look)-V(cam)).to_track_quat("-Z","Y").to_euler(); c.lens = lens; c.shift_x, c.shift_y = shift
    if fstop: c.dof.use_dof = True; c.dof.focus_distance = (V(focus or look)-V(cam)).length; c.dof.aperture_fstop = fstop

VIEW = None  # detail shots reuse a scene with another camera: (camera, target, lens, f-stop)
FOIL = dict(rough=.5, foil="onyx_top_foil")
def aurora(n="aurora"): w = flat("#ffffff"); return mailer(n, art("aurora_top"), art("aurora_front"), art("aurora_in"), w, board=flat("#f7f3ec"))
def kraftbox(n="kraft"): k = kraft(); return mailer(n, art("kraft_top",rough=.85,fiber=.16), art("kraft_front",rough=.85,fiber=.16), art("kraft_in"), k)
def onyx(n="onyx", **k): b = flat("#101012", rough=.5); return rigid(n, art("onyx_top", **FOIL), b, k.pop("inner", flat("#c9a25a", rough=.6)), **k)
def forge(n="forge", **k): return tuck(n, art("forge_front"), art("forge_side"), flat("#efe6d6"), top=flat("#e33a26"), W=1.2, D=.85, H=1.8, **k)
def lumen(n="lumen", a="lumen_front", c="#fbd9dd", **k): return tuck(n, art(a, rough=.35, coat=.25), flat(c, rough=.35, coat=.25), flat("#ffffff"), W=.72, D=.72, H=1.56, t=.012, **k)
def apex(n="apex", **k): return rigid(n, art("apex_top", rough=.3, coat=.5), flat("#2f3a9e", rough=.3, coat=.5), flat("#ffffff"), W=2.6, D=1.67, H=.95, t=.035, lidh=.42, **k)

def fill_mailer(b, kind="candle"):
    if kind == "candle":
        to(b, tissue((0,0,.18),2.25,1.52,"#ffffff",2,.24,[(-.45,0,.45),(.5,.1,.45)]))
        for x in (-.47,.47): to(b, candle((x,-.02,.17), color="#ffffff" if x<0 else "#ffc61e"))
    else:
        to(b, tissue((0,0,.16),2.25,1.52,"#ffc61e",4,.26,[(0,0,.7)]))
        to(b, jar((-.55,-.1,.25),"#ffffff","#e5007d",1.05)); to(b, dropper((.1,.3,.52),(78,0,70),"#00a3da","#ffffff",1.)); 

def s_hero():
    a = kraftbox().pose(1).place(-.55,.25,24); fill_mailer(a,"jar")
    onyx().place(2.2,.75,-22); forge().place(1.45,-1.05,-16,rx=0) ; 
    lumen().place(2.75,-.85,-34); lumen("l2","lumen_alt","#ff5f3c").place(2.2,.75,18,z=.85)
    aurora("au").place(-2.55,1.0,16) ; 
    studio("#ffc61e",(.3,-12.5,5.6),(0,.1,.93),62,wall=5.8,fstop=9,focus=(0,-1,.7))
def s_wide():
    aurora("au").place(-.95,.35,12); a = kraftbox().pose(1).place(-.95,.3,24,z=.705); fill_mailer(a,"jar")
    onyx().place(1.75,.95,-20); lumen("l2","lumen_alt","#ff5f3c").place(1.75,.95,14,z=.85)
    forge().place(1.0,-1.0,-16); lumen().place(2.2,-.75,-32)
    studio("#ffc61e",(.4,-13,5.4),(.35,.1,1.3),46,wall=6.5,fstop=10,focus=(0,-1,.9),shift=(-.22,0),power=1.14)
def s_mailer():
    a = kraftbox().pose(1).place(-.1,0,28); fill_mailer(a,"jar"); studio("#e9e2d6",(.3,-10,5.0),(0,.2,.95),66)
def s_rigid():
    onyx("o1").place(-.75,.35,16); onyx("o2").place(-.72,.33,38,z=.85)
    b = onyx("o3", inner=flat("#1b1b1e",rough=.8)).place(1.35,-.5,-18)
    b.nodes["lid"][0].location = (-.15,-1.45,.62); b.nodes["lid"][0].rotation_euler = (R(52),0,R(6)); b.nodes["lid"][0].location=(.25,-1.25,1.02)
    to(b, slab((0,0,.38),(1.7,1.7,.5),flat("#e5007d",rough=.95,fiber=.3),.03)); to(b, dropper((-.3,.38,.78),(0,90,-35),"#141416","#d8b06a",.95)); 
    studio("#b80064",(.2,-10,5.2),(.25,-.1,.75),72)
def s_food():
    forge().place(-.95,.25,20); donut = rigid("bk", art("bakery_top"), flat("#ffc61e"), flat("#f6efe2"), W=1.7,D=1.7,H=.6,t=.022,lidh=.5)
    donut.place(.95,-.15,-20); sleeve("fs",art("forge_band"),flat("#f6efe2"),flat("#e33a26"),flat("#f6efe2"),W=1.5,D=.95,H=.42).pose(.28).place(.92,-.1,-8,z=.6)
    studio("#f0633a",(.1,-9.5,3.9),(.05,0,.82),76)
def s_beauty():
    lumen().place(-.75,.2,24); lumen("l2","lumen_alt","#ff5f3c").place(.12,.75,-12); dropper((.45,-.45,0),s=1.12); dropper((1.2,.1,0),body="#ff7a4d",s=1.12); jar((-.25,-.75,0),"#fbd9dd","#ffffff",.8)
    studio("#f7a9bd",(0,-9,3.1),(.15,0,.76),82)
def s_retail():
    b = Box("pop"); W,D,t = 2.5,1.5,.03; c=flat("#ffc61e"); e=flat("#f6efe2"); m=flat("#e5007d")
    b.panel("base",(-W/2,D/2,0),X,-Y,W,D,t,c,c,e); b.wall("base","front",W,D,0,.46,t,art("pop_front"),m,e); b.wall("base","back",W,D,0,1.9,t,c,c,e)
    for s in ("left","right"): b.wall("base",s,W,D,0,.62,t,c,c,e)
    b.panel("base",(-W/2,D/2-t*1.2,1.25),X,Z,W,1.0,t,art("pop_header"),c,e); b.place(0,0,-20)
    q = [("bar_m","#e5007d"),("bar_c","#00a3da"),("bar_g","#0f8f5b")]
    for i in range(5):
        for j in range(3):
            a, k = q[i*3//5 if i<5 else 2]
            if (i,j)==(3,0): continue
            x = tuck(f"b{i}{j}", art(a), flat(k), flat("#ffffff"), W=.42,D=.3,H=.9,t=.01); x.place(-.95+i*.475,-.52+j*.38,(i*7+j*5)%5-2,z=t); x.root.parent = b.root
    tuck("bx", art("bar_c"), flat("#00a3da"), flat("#ffffff"), W=.42,D=.3,H=.9,t=.01).place(1.15,-1.45,18)
    studio("#00a3da",(.2,-10.5,4.2),(.05,-.1,.98),74)
def s_insert():
    k = kraft(); b = Box("ship"); W,D,H,t = 2.5,1.75,1.2,.045; f=flute()
    b.panel("base",(-W/2,D/2,0),X,-Y,W,D,t,k,k,f); b.wall("base","front",W,D,0,H,t,mat("kf2",img="kraft_front",rough=.85,fiber=.16),k,f)
    for s in ("left","right","back"): b.wall("base",s,W,D,0,H,t,k,k,f)
    for i,(sd,ax,sg) in enumerate((("front",(1,0,0),1),("back",(1,0,0),-1),("left",(0,1,0),-1),("right",(0,1,0),1))):
        pv = {"front":(0,-D/2,H),"back":(0,D/2,H),"left":(-W/2,0,H),"right":(W/2,0,H)}[sd]
        b.node(sd,"base",pv,{"axis":ax,"deg":sg*(128+i*5)}); b.wall(sd,sd,W,D,H+.004,.62,t,k,k,f)
    for i in (1,2): b.panel("base",(-W/2+W*i/3,-D/2+t,t),Y,Z,D-2*t,H*.92,t*.7,k,k,f)
    b.panel("base",(-W/2+t,0,t),X,Z,W-2*t,H*.92,t*.7,k,k,f); b.pose(1).place(-.15,0,24)
    cs = ["#ffc61e","#e5007d","#00a3da","#00a3da","#ffc61e","#e5007d"]; gl=["#0c3b2b","#4a1606","#10121a"]
    for n in range(6):
        if n==2: continue
        o = bottle((-W/2+W*(n%3+.5)/3, (-.42 if n<3 else .42),t), (0,0,n*50), gl[n%3], cap=cs[n]); to(b,o)
    bottle((1.95,-1.2,0),(0,0,200),"#10121a",cap="#00a3da"); studio("#0f8f5b",(.2,-12,5.8),(.1,-.1,.85),66)
def s_aurora():
    b = aurora("a1").pose(1).place(.75,.45,-24); fill_mailer(b); c=aurora("a2").place(-1.45,-.75,18); 
    studio("#00a3da",(0,-11.5,5.8),(-.1,.1,.72),62)
def s_onyx():
    b = onyx("o1", inner=flat("#17171a",rough=.8)).place(-.85,.1,18); to(b, slab((0,0,.4),(1.72,1.72,.5),flat("#2a2a2e",rough=.95,fiber=.35),.03))
    for x,y in ((-.42,.35),(.42,.35),(0,-.4)): to(b, jar((x,y,.6),"#101012","#d8b06a",.92))
    b.nodes["lid"][0].location = (2.35,-.35,.93); b.nodes["lid"][0].rotation_euler = (R(66),R(0),R(-34))
    studio("#d9d3c8",(0,-10,5.0),(.22,-.1,.66),74)
def s_forge():
    forge("f1").place(-1.05,.1,24); forge("f2").pose(1).place(.25,.75,-8); sleeve("fs",art("forge_band"),flat("#f6efe2"),flat("#e33a26"),flat("#f6efe2"),W=1.7,D=1.0,H=.46).pose(.5).place(.85,-.7,-16)
    studio("#f6e3c5",(0,-10,3.9),(.2,.1,.9),70)
def s_lumen():
    lumen("a").place(-1.05,0,28); lumen("b","lumen_alt","#ff5f3c").place(-.1,.35,28); lumen("c").pose(1).place(.95,.15,-18); dropper((.3,-.8,0),s=1.12); studio("#ff7350",(0,-10,2.9),(-.03,0,.92),78)
def s_apex():
    a=apex("a").place(.1,.55,-14); b=apex("b").place(-.1,-.1,20,z=0); a.place(0,.2,-14); b.place(.05,.2,16,z=.95)
    b.root.location.z=.95; studio("#ffc61e",(.2,-10,5.4),(.05,.1,.95),70)
def s_reserve():
    b = Box("carrier"); W,D,H,t=1.5,.85,1.22,.022; g=flat("#0c4a38"); i=flat("#f6efe2"); fr=art("reserve_front")
    b.panel("base",(-W/2,D/2,0),X,-Y,W,D,t,g,i,i); b.wall("base","front",W,D,0,H,t,fr,i,i); b.wall("base","back",W,D,0,H,t,fr,i,i)
    for s in ("left","right"): b.wall("base",s,W,D,0,H,t,g,i,i)
    # Centre divider rises into a die-cut handle.
    b.panel("base",(-W/2+t,0,t),X,Z,W-2*t,1.75,t,g,g,i)
    b.panel("base",(-W/2+t,0,1.7),X,Z,.42,.72,t,g,g,i,bev=.2); b.panel("base",(W/2-t-.42,0,1.7),X,Z,.42,.72,t,g,g,i,bev=.2); b.panel("base",(-W/2+t,0,2.16),X,Z,W-2*t,.3,t,g,g,i)
    b.place(-.35,.1,22)
    for x in (-.37,.37):
        to(b, bottle((x,-.215,t),(0,0,160),"#0c3b2b",cap="#f3a7bd" if x<0 else "#ffc61e",s=.66)); to(b, bottle((x,.215,t),(0,0,160),"#4a1606",s=.66))
    bottle((1.2,-.45,0),(0,0,205),"#0c3b2b",s=.95); studio("#f3a7bd",(0,-10.5,3.7),(.15,0,1.14),74)
def s_craft():
    # Macro: real fluted board stacked on the press table, top sheet printed.
    ln=7.; f=flat("#c2945f",rough=.9,fiber=.2); rng=random.Random(4)
    def sheet(z,th,top,dx,rz):
        per=.16; n=int(ln/per)*14; lt=.014; objs=[]
        vs=[];fs=[]
        for i in range(n+1):
            x=-ln/2+ln*i/n; zz=math.sin(x/per*2*math.pi)*(th/2-lt)
            for dz in (-.008,.008):
                for y in (-1.9,1.9): vs.append((x,y,zz+dz))
        for i in range(n):
            a=i*4;b=a+4; fs+=[(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)]
        me=bpy.data.meshes.new("flute");me.from_pydata(vs,[],fs);me.materials.append(f)
        for p in me.polygons:p.use_smooth=True
        o=link("flute",me);o.modifiers.new("e","EDGE_SPLIT");objs.append(o)
        objs.append(slab((0,0,-th/2),(ln,3.8,lt),f,0)); u=Box("liner"); u.panel("base",(-ln/2,-1.9,th/2+lt/2),X,Y,ln,3.8,lt,top,f,f); objs.append(u.root)
        g=group(objs,(dx,rng.uniform(-.05,.05),z),(0,0,rz)); return g
    z=.1
    for k,top in enumerate([f,f,f,f,f,f]+[art("sheet",rough=.35,coat=.2)]): sheet(z,.17,top,rng.uniform(-.06,.06),rng.uniform(-1.2,1.2)); z+=.2
    studio("#151515",(2.6,-7.2,3.5),(.35,-1.0,1.05),62,fstop=4.,focus=(.6,-1.9,1.3),power=1.15)

SCENES = {k[2:]: v for k, v in list(globals().items()) if k.startswith("s_")}
ASPECT = {"hero": (1800,1350), "wide": (2400,1125)}
VIEWS = {
  "aurora_b": ((2.6,-5.2,3.0),(.75,.3,.75),62,5.6), "aurora_c": ((-4.2,-6.5,4.6),(-1.0,-.5,.45),66,8),
  "onyx_b": ((3.0,-6.5,2.2),(2.1,-.3,.95),80,5.6), "onyx_c": ((-2.6,-5.2,4.6),(-.85,.05,.75),72,6.3),
  "forge_b": ((-3.6,-6.2,2.6),(-.75,.2,1.15),74,6.3), "forge_c": ((3.6,-5.4,2.7),(1.1,-.6,.45),70,5.6),
  "lumen_b": ((1.9,-5.6,2.6),(.75,-.1,1.15),72,5.6), "lumen_c": ((-3.4,-6.4,1.9),(-.75,0,.9),78,5.6),
  "apex_b": ((-2.6,-5.6,3.5),(-.1,0,1.3),66,6.3), "apex_c": ((3.9,-5.6,2.3),(.2,0,.95),66,6.3),
  "reserve_b": ((-2.6,-5.6,2.7),(-.35,0,1.05),64,6.3), "reserve_c": ((2.9,-5.6,3.9),(.1,-.1,1.15),62,7),
  "mailer_b": ((2.7,-4.8,3.0),(.1,-.2,.6),60,5), "rigid_b": ((3.0,-6.2,3.4),(1.45,-.9,1.0),72,5.6),
  "food_b": ((3.2,-5.6,2.9),(.95,-.15,.65),70,5.6), "beauty_b": ((-2.2,-5.6,2.2),(.1,-.2,.75),70,5),
  "retail_b": ((-3.0,-5.6,2.7),(-.25,-.5,.75),66,5.6), "insert_b": ((1.6,-5.0,5.2),(-.1,0,1.1),58,6.3)}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _m.clear()

def render(name, out, scale=1., samples=110):
    global VIEW; reset(); VIEW = VIEWS.get(name); SCENES[name.split("_")[0]](); s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles
    c.device="CPU"; s.render.threads_mode="FIXED"; s.render.threads=max(1,(os.cpu_count() or 4)-1); c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.max_bounces=6; c.caustics_reflective=c.caustics_refractive=False
    w,h = ASPECT.get(name,(1200,900)); s.render.resolution_x, s.render.resolution_y = int(w*scale), int(h*scale); s.render.resolution_percentage=100
    s.view_settings.view_transform = "Khronos PBR Neutral"; s.view_settings.exposure = .12
    s.render.image_settings.file_format="PNG"; s.render.filepath=os.path.join(out,name+".png"); bpy.ops.render.render(write_still=True)

def export():
    """Studio models: geometry grouped by hinge + print slot, Y-up, plus editable .blend and .glb copies."""
    P = lambda n: flat({"out":"#00a3da","in":"#f6efe2"}[n])
    make = {
      "mailer": lambda: mailer("mailer",P("out"),P("out"),P("in"),P("out"),board=P("in")),
      "rigid": lambda: rigid("rigid",P("out"),P("out"),P("in"),lift=(-.55,.45,.95)),
      "retail": lambda: tuck("retail",P("out"),P("out"),P("in")),
      "sleeve": lambda: sleeve("sleeve",P("out"),P("out"),P("in"),P("in"))}
    data = {}
    yup = lambda v: [round(v[0],5), round(v[2],5), round(-v[1],5)]
    for key, fn in make.items():
        reset(); b = fn(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        nodes = {}
        for n,(e,pv,par,a) in b.nodes.items():
            rel = pv-(b.nodes[par][1] if par else V((0,0,0)))
            an = None
            if a: an = {"axis":yup(a["axis"]),"deg":a["deg"]} if "axis" in a else {"move":yup(a["move"])}
            nodes[n] = {"parent":par,"at":yup(rel),"anim":an}
        parts = {}
        for node, slot, ob in b.panels:
            ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); uv = me.uv_layers[0].data
            for tr in me.loop_triangles:
                cls = ("outer:"+slot, "inner:"+slot if slot=="top" else "inner", "edge")[tr.material_index]
                d = parts.setdefault((node,cls),[])
                for li in tr.loops:
                    d.append(yup(me.vertices[me.loops[li].vertex_index].co)+yup(me.corner_normals[li].vector)+[round(uv[li].uv[0],4),round(uv[li].uv[1],4)])
        out = []
        for (node,cls),vs in parts.items():
            uniq, idx = {}, []
            for v in vs: idx.append(uniq.setdefault(tuple(v), len(uniq)))
            out.append({"node":node,"slot":cls,"v":base64.b64encode(np.array(list(uniq),dtype="<f4").tobytes()).decode(),"i":base64.b64encode(np.array(idx,dtype="<u2").tobytes()).decode()})
            assert len(uniq) < 65536
        data[key] = {"nodes":nodes,"parts":out}
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE,f"studio-{key}.glb"), export_format="GLB", export_apply=True)
    with open(os.path.join(HERE,"studio-models.js"),"w") as f: f.write("/* Generated by models/build_packaging.py export */\nwindow.MH_MODELS="+json.dumps(data,separators=(",",":"))+";\n")
    reset(); k = kraftbox().place(-3.2); onyx().place(-.6); forge().place(1.5); lumen().place(2.9); apex().place(5)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,"packaging-range.blend"), compress=True)

a = sys.argv[sys.argv.index("--")+1:]
if a[0] == "export": export()
else:
    for n in ([*SCENES, *VIEWS] if a[1]=="all" else [*VIEWS, "wide"] if a[1]=="details" else a[1].split(",")): render(n, a[2], float(a[3]) if len(a)>3 else 1., int(a[4]) if len(a)>4 else 110)
