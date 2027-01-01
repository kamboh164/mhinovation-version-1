import bpy
import math
import os
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "models")
LOGO_PATH = os.path.join(ROOT, "assets", "mh-innovation-logo.png")
os.makedirs(OUT, exist_ok=True)

# Clean the default scene and create a compact, editable product set.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for collection in list(bpy.data.collections):
    if collection.name != "Collection":
        bpy.data.collections.remove(collection)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.render.filepath = os.path.join(OUT, "box-styles-preview.png")
scene.world.color = (0.13, 0.13, 0.13)

def material(name, color, roughness=0.72, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    # Fine fiber and micro-roughness keep paper stock from reading as plastic.
    noise = m.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 46
    noise.inputs["Detail"].default_value = 3.2
    noise.inputs["Roughness"].default_value = 0.72
    bump = m.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.018
    m.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    m.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m

KRAFT = material("Kraft · natural corrugated", (0.48, 0.27, 0.12), 0.9)
INSIDE = material("Inside · warm paper", (0.72, 0.58, 0.39), 0.88)
CYAN = material("CMYK · cyan", (0.0, 0.43, 0.65), 0.64)
MAGENTA = material("CMYK · magenta", (0.72, 0.0, 0.3), 0.62)
YELLOW = material("CMYK · yellow", (0.95, 0.61, 0.02), 0.66)
INK = material("CMYK · black", (0.025, 0.025, 0.025), 0.68)
WHITE = material("Paper · soft white", (0.91, 0.89, 0.85), 0.75)
TAPE = material("Shipping tape", (0.81, 0.7, 0.52), 0.45)

logo_image = bpy.data.images.load(LOGO_PATH, check_existing=True)
logo_image.pack()
logo_mat = bpy.data.materials.new("MH Innovation · printed logo")
logo_mat.use_nodes = True
nodes = logo_mat.node_tree.nodes
links = logo_mat.node_tree.links
bsdf = nodes.get("Principled BSDF")
tex = nodes.new("ShaderNodeTexImage")
tex.image = logo_image
tex.interpolation = "Linear"
links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
if tex.outputs.get("Alpha"):
    links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
bsdf.inputs["Roughness"].default_value = 0.85
logo_mat.diffuse_color = (0.85, 0.85, 0.85, 1)

def new_collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

def put_in_collection(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)

def cube(name, location, dimensions, mat, collection, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft paper edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    put_in_collection(obj, collection)
    return obj

def decal(name, center, width, height, rotation, collection):
    mesh = bpy.data.meshes.new(name + " mesh")
    verts = [(-width/2, -height/2, 0), (width/2, -height/2, 0),
             (width/2, height/2, 0), (-width/2, height/2, 0)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="Logo UV")
    for loop, coord in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = coord
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = center
    obj.rotation_euler = rotation
    obj.data.materials.append(logo_mat)
    return obj

def box_mailer(x):
    c = new_collection("01 · Mailer box · open lid")
    w, d, h, t = 2.45, 1.82, 1.02, 0.09
    cube("Mailer · base", (x, 0, t/2), (w, d, t), KRAFT, c)
    cube("Mailer · inside base", (x, 0, .099), (w-.16, d-.16, .012), INSIDE, c, 0.004)
    cube("Mailer · front wall", (x, -d/2+t/2, h/2), (w, t, h), KRAFT, c)
    cube("Mailer · back wall", (x, d/2-t/2, h/2), (w, t, h), KRAFT, c)
    cube("Mailer · left wall", (x-w/2+t/2, 0, h/2), (t, d-2*t, h), KRAFT, c)
    cube("Mailer · right wall", (x+w/2-t/2, 0, h/2), (t, d-2*t, h), KRAFT, c)
    # The hinged lid is opened to reveal the warm paper interior.
    angle = math.radians(-68)
    hinge_y, hinge_z = d/2-t/2, h-t/2
    lid_d = d-.03
    lid_y = hinge_y - math.cos(angle)*lid_d/2
    lid_z = hinge_z - math.sin(angle)*lid_d/2
    lid = cube("Mailer · open hinged lid", (x, lid_y, lid_z), (w, lid_d, t), INSIDE, c)
    lid.rotation_euler.x = angle
    # Four small CMYK print bars and a logo card sit inside the base.
    for i, (m, xx) in enumerate([(CYAN, -0.43), (MAGENTA, -0.14), (YELLOW, 0.15), (INK, 0.44)]):
        cube(f"Mailer · CMYK card bar {i+1}", (x+xx, -0.03, .12), (.2, .48, .018), m, c, .006)
    decal("Mailer · MH logo card", (x, .43, .12), .76, .48, (0, 0, 0), c)
    cube("Mailer · front closure tab", (x, -d/2-.07, h-.05), (.66, .12, .14), YELLOW, c, .02)
    # Keep export selection tidy and retain a named box collection for editing.
    return c, x

def shipping_box(x):
    c = new_collection("02 · Shipping box · sealed top")
    w, d, h = 2.62, 1.95, 1.72
    cube("Shipper · corrugated body", (x, 0, h/2), (w, d, h), KRAFT, c, .035)
    # Top flaps and center tape seam give the closed carton a recognizable construction.
    cube("Shipper · top flap left", (x-w*.25, 0, h+.018), (w*.5, d-.02, .055), INSIDE, c, .015)
    cube("Shipper · top flap right", (x+w*.25, 0, h+.018), (w*.5, d-.02, .055), KRAFT, c, .015)
    cube("Shipper · center seam tape", (x, 0, h+.052), (.31, d+.01, .022), TAPE, c, .01)
    cube("Shipper · cyan tape stripe", (x, 0, h+.065), (.065, d+.012, .012), CYAN, c, .004)
    # Simple print registration marks on the front panel.
    for i, (m, xx) in enumerate([(CYAN, -.64), (MAGENTA, -.45), (YELLOW, -.26), (INK, -.07)]):
        cube(f"Shipper · front CMYK stripe {i+1}", (x+xx, -d/2-.012, .5), (.12, .018, .58), m, c, .008)
    decal("Shipper · MH logo on front", (x+.52, -d/2-.016, .83), .66, .66, (math.pi/2, 0, 0), c)
    cube("Shipper · fragile label", (x+.52, -d/2-.022, .32), (.68, .018, .2), WHITE, c, .012)
    return c, x

def retail_carton(x):
    c = new_collection("03 · Retail carton · upright")
    w, d, h = 1.2, .82, 2.08
    cube("Carton · paperboard body", (x, 0, h/2), (w, d, h), WHITE, c, .025)
    cube("Carton · cyan side panel", (x+w/2+.012, 0, h/2), (.022, d-.04, h-.04), CYAN, c, .007)
    cube("Carton · yellow top flap", (x, 0, h+.025), (w-.03, d-.03, .05), YELLOW, c, .012)
    cube("Carton · black base line", (x, -d/2-.012, .18), (w-.04, .018, .11), INK, c, .005)
    cube("Carton · magenta accent", (x-w*.22, -d/2-.015, 1.04), (.14, .02, .86), MAGENTA, c, .006)
    cube("Carton · cyan accent", (x+w*.28, -d/2-.015, 1.04), (.08, .02, .86), CYAN, c, .006)
    decal("Carton · MH logo front", (x, -d/2-.02, 1.07), .55, .55, (math.pi/2, 0, 0), c)
    return c, x

models = [box_mailer(-3.25), shipping_box(0), retail_carton(3.15)]

# Neutral stage and soft product lighting for a single review render.
stage_mat = material("Studio · warm chalk", (.79, .78, .75), .9)
cube("Studio floor", (0, 0, -.18), (13, 7, .25), stage_mat, scene.collection.children[0], .08)
bpy.ops.object.camera_add(location=(7.7, -10.8, 7.4))
camera = bpy.context.object
camera.name = "Camera · product overview"
direction = Vector((0, 0, .7)) - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 10.8
scene.camera = camera
for name, location, energy, size in [
    ("Key · large softbox", (1, -5, 8), 1150, 7),
    ("Fill · soft cyan", (-5, -1, 4), 750, 6),
    ("Rim · warm", (4, 5, 6), 1000, 5),
]:
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector((0, 0, .6)) - light.location).to_track_quat("-Z", "Y").to_euler()
scene.view_settings.view_transform = "AgX"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT, "box-styles-preview.png")

# Save an editable scene containing all three styles, then export each style as GLB.
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mh-packaging-box-styles.blend"))
for collection, offset in models:
    objects = list(collection.objects)
    for obj in objects:
        obj.location.x -= offset
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    slug = collection.name.split(" · ")[1].replace(" ", "-")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, slug + ".glb"), export_format="GLB", use_selection=True, export_apply=True)
    for obj in objects:
        obj.location.x += offset

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = camera
bpy.ops.render.render(write_still=True)
print("Created editable MH Innovation box scene and three GLB exports in", OUT)
