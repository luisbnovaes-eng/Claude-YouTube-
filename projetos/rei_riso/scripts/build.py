# Rei Riso — curta original com bonecos de peças (bpy 5.3, Cycles)
# Uso: python3 build.py -- <tex_dir> <saida.blend>
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, Quaternion

argv = sys.argv[sys.argv.index('--') + 1:]
TEX, BLEND = argv[0], argv[1]
QUICK = len(argv) > 2 and argv[2] == 'quick'   # sem bake de tecido (testes)
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FPS, NF = 30, 600
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, NF
MM = 0.01          # 1 mm real = 1 cm na cena (minifig ~0.4 m)

def link(o, coll=None):
    (coll or bpy.context.collection).objects.link(o)
    return o

def coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

# ---------------------------------------------------------------- materiais
def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']

def add_scuff(nt, b, rough, scale=40.0, amt=0.25, dust=0.0):
    """micro-riscos na rugosidade + poeira por cima (superfícies voltadas para cima)"""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 10
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = rough
    mr.inputs['To Max'].default_value = rough + amt
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.04
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return tc

def dust_mix(nt, color_socket_out, b, amount=0.5, scale=30.0):
    """mistura poeira cinza na cor base onde a normal aponta para cima"""
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    up = nt.nodes.new('ShaderNodeMapRange'); up.inputs['From Min'].default_value = 0.3; up.inputs['From Max'].default_value = 1.0
    nt.links.new(sep.outputs[2], up.inputs['Value'])
    nr = nt.nodes.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.42; nr.inputs['From Max'].default_value = 0.62
    nt.links.new(nz.outputs['Fac'], nr.inputs['Value'])
    nt.links.new(up.outputs['Result'], mul.inputs[0]); nt.links.new(nr.outputs['Result'], mul.inputs[1])
    mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = amount
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(mul2.outputs[0], mx.inputs[0])
    nt.links.new(color_socket_out, mx.inputs[6])
    mx.inputs[7].default_value = (0.32, 0.30, 0.28, 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    # poeira é fosca
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MAXIMUM'
    rough_link = b.inputs['Roughness'].links[0].from_socket if b.inputs['Roughness'].links else None
    if rough_link:
        mix_r = nt.nodes.new('ShaderNodeMix'); mix_r.data_type = 'FLOAT'
        nt.links.new(mul2.outputs[0], mix_r.inputs[0])
        nt.links.new(rough_link, mix_r.inputs[2])
        mix_r.inputs[3].default_value = 0.9
        nt.links.new(mix_r.outputs[0], b.inputs['Roughness'])

def plastic(name, col, rough=0.18, metal=0.0, trans=0.0, emis=None, estr=0.0, dust=0.35):
    m, nt, b = principled(name)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = 0.25 if metal == 0 else 0.0
    b.inputs['Coat Roughness'].default_value = 0.1
    b.inputs['Subsurface Weight'].default_value = 0.08 if metal == 0 else 0.0
    b.inputs['Subsurface Radius'].default_value = (1, 0.6, 0.4)
    b.inputs['Subsurface Scale'].default_value = 0.004
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if emis:
        b.inputs['Emission Color'].default_value = (*emis, 1)
        b.inputs['Emission Strength'].default_value = estr
    add_scuff(nt, b, rough)
    if dust > 0:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*col, 1)
        dust_mix(nt, rgb.outputs[0], b, dust)
    return m

def printed(name, col, img_path, mapping, rough=0.18, metal=0.0, dust=0.35, extra_imgs=None):
    """plástico com estampa. mapping: função que recebe (nt, sep_xyz) e devolve vetor UV"""
    m, nt, b = principled(name)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = 0.25
    b.inputs['Coat Roughness'].default_value = 0.1
    b.inputs['Subsurface Weight'].default_value = 0.06
    b.inputs['Subsurface Scale'].default_value = 0.004
    add_scuff(nt, b, rough)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    uv, mask = mapping(nt, sep)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    tex.extension = 'CLIP'
    tex.interpolation = 'Cubic'
    nt.links.new(uv, tex.inputs['Vector'])
    base = nt.nodes.new('ShaderNodeRGB'); base.outputs[0].default_value = (*col, 1)
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'
    nt.links.new(tex.outputs['Alpha'], a.inputs[0]); nt.links.new(mask, a.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(a.outputs[0], mx.inputs[0])
    nt.links.new(base.outputs[0], mx.inputs[6])
    nt.links.new(tex.outputs['Color'], mx.inputs[7])
    dust_mix(nt, mx.outputs[2], b, dust)
    m['tex_node'] = tex.name
    return m

def mnode(nt, op, a, b=None, v=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    if isinstance(a, (int, float)): n.inputs[0].default_value = a
    else: nt.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)): n.inputs[1].default_value = b
        else: nt.links.new(b, n.inputs[1])
    return n.outputs[0]

def comb(nt, x, y):
    c = nt.nodes.new('ShaderNodeCombineXYZ')
    if isinstance(x, (int, float)): c.inputs[0].default_value = x
    else: nt.links.new(x, c.inputs[0])
    if isinstance(y, (int, float)): c.inputs[1].default_value = y
    else: nt.links.new(y, c.inputs[1])
    return c.outputs[0]

def front_map(x0, x1, z0, z1, side=-1):
    """mapeia x,z do objeto para uv; máscara só nas faces de frente (normal y<0) ou costas"""
    def f(nt, sep):
        u = mnode(nt, 'DIVIDE', mnode(nt, 'SUBTRACT', sep.outputs[0], x0 if side < 0 else -x1), (x1 - x0))
        if side > 0:
            u = mnode(nt, 'SUBTRACT', 1.0, mnode(nt, 'DIVIDE', mnode(nt, 'SUBTRACT', sep.outputs[0], x0), (x1 - x0)))
        v = mnode(nt, 'DIVIDE', mnode(nt, 'SUBTRACT', sep.outputs[2], z0), (z1 - z0))
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        vt = nt.nodes.new('ShaderNodeVectorTransform'); vt.convert_from = 'WORLD'; vt.convert_to = 'OBJECT'; vt.vector_type = 'NORMAL'
        nt.links.new(geo.outputs['Normal'], vt.inputs[0])
        s2 = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(vt.outputs[0], s2.inputs[0])
        mk = nt.nodes.new('ShaderNodeMapRange')
        mk.inputs['From Min'].default_value = -0.3 * (-side) if False else (-0.25 if side < 0 else 0.25)
        mk.inputs['From Max'].default_value = -0.6 if side < 0 else 0.6
        nt.links.new(s2.outputs[1], mk.inputs['Value'])
        return comb(nt, u, v), mk.outputs['Result']
    return f

def cyl_map(z0, z1):
    """mapeamento cilíndrico para a cabeça: u = ângulo (frente = 0.5)"""
    def f(nt, sep):
        at = mnode(nt, 'ARCTAN2', sep.outputs[0], mnode(nt, 'MULTIPLY', sep.outputs[1], -1.0))
        u = mnode(nt, 'ADD', mnode(nt, 'DIVIDE', at, 2 * math.pi), 0.5)
        v = mnode(nt, 'DIVIDE', mnode(nt, 'SUBTRACT', sep.outputs[2], z0), (z1 - z0))
        one = nt.nodes.new('ShaderNodeValue'); one.outputs[0].default_value = 1.0
        return comb(nt, u, v), one.outputs[0]
    return f

def T(name): return os.path.join(TEX, name + '.png')

# cores LEGO (aprox. sRGB→linear)
def lin(c): return tuple(((x / 255) ** 2.2) for x in c)
C = {
 'black': lin((18, 18, 20)), 'dbg': lin((88, 90, 94)), 'lbg': lin((160, 162, 160)), 'white': lin((236, 236, 232)),
 'red': lin((196, 22, 28)), 'blue': lin((30, 70, 170)), 'yellow': lin((245, 200, 30)), 'green': lin((30, 150, 60)),
 'dgreen': lin((20, 90, 40)), 'orange': lin((235, 120, 20)), 'skin': lin((232, 180, 145)), 'tan': lin((225, 200, 150)),
 'pale': lin((235, 236, 240)), 'silver': lin((175, 178, 182)), 'gold': lin((210, 160, 50)), 'brown': lin((90, 55, 30)),
 'blonde': lin((230, 190, 90)), 'nougat': lin((225, 170, 130)), 'darkbrown': lin((40, 25, 15)),
}

# ---------------------------------------------------------------- geometria básica
def bm_obj(name, bm, mat=None, smooth=False, c=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    link(o, c)
    if mat: o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o

def bevel(o, w, seg=2, limit='ANGLE'):
    md = o.modifiers.new('bev', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = limit
    md.harden_normals = False
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    for p in o.data.polygons: p.use_smooth = True
    return md

def cylinder(name, r, h, seg=24, mat=None, cap=True, c=None, z0=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2 + z0), verts=bm.verts)
    return bm_obj(name, bm, mat, c=c)

def box(name, x0, x1, y0, y1, z0, z1, mat=None, c=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
    return bm_obj(name, bm, mat, c=c)

def cone(name, r1, r2, h, mat, seg=16, c=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    return bm_obj(name, bm, mat, smooth=True, c=c)

def orient(o, pos, direction):
    q = Vector(direction).normalized().to_track_quat('Z', 'Y')
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; o.location = pos

def parent_keep(child, par):
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy()
    child.parent = par
    child.matrix_parent_inverse = par.matrix_world.inverted()
    child.matrix_world = mw

def empty(name, loc=(0, 0, 0), c=None):
    e = bpy.data.objects.new(name, None); e.location = loc; link(e, c)
    e.empty_display_size = 0.02
    return e

# ---------------------------------------------------------------- peças de LEGO (protótipos)
PROTO = coll('PROTO'); PROTO.hide_render = True; PROTO.hide_viewport = True
STUD_R, STUD_H, P, BH, PH = 2.4 * MM, 1.7 * MM, 8 * MM, 9.6 * MM, 3.2 * MM

def brick_mesh(nx, ny, h, mat, name, round_=False):
    bm = bmesh.new()
    if round_:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=nx * P / 2 - 0.1 * MM, radius2=nx * P / 2 - 0.1 * MM, depth=h)
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    else:
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=(nx * P - 0.2 * MM, ny * P - 0.2 * MM, h), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    bevel_verts = list(bm.edges)
    bmesh.ops.bevel(bm, geom=bevel_verts, offset=0.25 * MM, segments=1, affect='EDGES', clamp_overlap=True)
    for i in range(nx):
        for j in range(ny):
            cx = (i - (nx - 1) / 2) * P; cy = (j - (ny - 1) / 2) * P
            if round_ and nx == 2:
                if not (i == 0 and j == 0): continue
                cx = cy = 0
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=STUD_R, radius2=STUD_R, depth=STUD_H)
            bmesh.ops.translate(bm, vec=(cx, cy, h + STUD_H / 2), verts=r['verts'])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); link(o, PROTO)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL')
    return o

MATS = {}
def pmat(key, col=None, **kw):
    if key not in MATS:
        MATS[key] = plastic(key, col if col else C[key], **kw)
    return MATS[key]

BRICKS = {}
def proto(kind, colkey):
    k = (kind, colkey)
    if k not in BRICKS:
        nx, ny, h, rnd = {'1x1': (1, 1, BH, False), '1x2': (1, 2, BH, False), '1x4': (1, 4, BH, False), '2x2': (2, 2, BH, False),
                          '2x4': (2, 4, BH, False), '1x6': (1, 6, BH, False), 'p1x2': (1, 2, PH, False), 'p2x4': (2, 4, PH, False),
                          'r2x2': (2, 2, BH, True), 'p1x4': (1, 4, PH, False)}[kind]
        BRICKS[k] = brick_mesh(nx, ny, h, pmat(colkey), 'B_%s_%s' % k, rnd)
    return BRICKS[k]

SET = coll('CENARIO')
MATS['blue_glass'] = plastic('blue_glass', lin((40, 60, 120)), rough=0.05, trans=0.7, dust=0.2)
def place(kind, colkey, loc, rot=(0, 0, 0)):
    p = proto(kind, colkey)
    o = bpy.data.objects.new(p.name + '_i', p.data)
    o.location = loc; o.rotation_euler = rot
    link(o, SET)
    return o

# ---------------------------------------------------------------- minifigura
FIG = coll('FIGURAS')

def minifig(tag, cfg, c=FIG):
    """cfg: dict com materiais/acessórios. Retorna dict de pivôs."""
    mt = cfg
    root = empty(tag + '_root', c=c)
    # quadril/pernas
    hip = box(tag + '_hip', -7.8 * MM, 7.8 * MM, -3.9 * MM, 3.9 * MM, 9.6 * MM, 12.8 * MM, mt['hip'], c)
    bevel(hip, 0.4 * MM)
    parent_keep(hip, root)
    legs = {}
    for sx, nm in ((-1, 'L'), (1, 'R')):
        piv = empty(tag + '_leg' + nm, (sx * 3.9 * MM, 0, 10.4 * MM), c)
        parent_keep(piv, root)
        bm = bmesh.new()
        # perna: coluna redonda + bota arredondada
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=3.3 * MM, radius2=3.5 * MM, depth=7.6 * MM)
        bmesh.ops.translate(bm, vec=(0, 0.2 * MM, 6.4 * MM), verts=r['verts'])
        r2 = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1)
        bmesh.ops.scale(bm, vec=(3.7 * MM, 5.2 * MM, 2.3 * MM), verts=r2['verts'])
        bmesh.ops.translate(bm, vec=(0, -1.3 * MM, 2.0 * MM), verts=r2['verts'])
        for v in r2['verts']:
            if v.co.z < 0.25 * MM: v.co.z = 0.25 * MM
        lg = bm_obj(tag + '_legm' + nm, bm, mt['legs'], smooth=True, c=c)
        lg.location = (sx * 3.9 * MM, 0, 0)
        parent_keep(lg, piv)
        legs[nm] = piv
    # torso trapezoidal
    bm = bmesh.new()
    zb, zt = 12.8 * MM, 25.4 * MM
    vs = [bm.verts.new(v) for v in [(-7.8 * MM, -3.9 * MM, zb), (7.8 * MM, -3.9 * MM, zb), (7.8 * MM, 3.9 * MM, zb), (-7.8 * MM, 3.9 * MM, zb),
                                    (-6.0 * MM, -3.9 * MM, zt), (6.0 * MM, -3.9 * MM, zt), (6.0 * MM, 3.9 * MM, zt), (-6.0 * MM, 3.9 * MM, zt)]]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    torso = bm_obj(tag + '_torso', bm, mt['torso'], c=c)
    bevel(torso, 1.3 * MM, 3)
    for p in torso.data.polygons: p.use_smooth = True
    if 'torso_back' in mt:
        torso.data.materials.append(mt['torso_back'])
        for p in torso.data.polygons:
            if p.normal.y > 0.5: p.material_index = 1
    parent_keep(torso, root)
    neck = cylinder(tag + '_neck', 2.9 * MM, 1.8 * MM, 20, mt.get('neckmat', mt['head']), c=c, z0=25.4 * MM)
    parent_keep(neck, torso)
    # braços
    arms = {}
    for sx, nm in ((-1, 'L'), (1, 'R')):
        piv = empty(tag + '_arm' + nm, (sx * 6.2 * MM, 0, 22.6 * MM), c)
        parent_keep(piv, torso)
        cu = bpy.data.curves.new(tag + '_armc' + nm, 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        pts = [(sx * 6.4 * MM, 0, 23.0 * MM), (sx * 8.6 * MM, -0.3 * MM, 18.0 * MM), (sx * 9.2 * MM, -3.4 * MM, 13.6 * MM)]
        for i, p in enumerate(pts):
            bp = sp.bezier_points[i]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        cu.bevel_depth = 2.3 * MM; cu.bevel_resolution = 4; cu.use_fill_caps = True
        cu.resolution_u = 10
        tp = bpy.data.curves.new(tag + '_armtaper' + nm, 'CURVE'); tsp = tp.splines.new('POLY'); tsp.points.add(2)
        tsp.points[0].co = (0, 1.25, 0, 1); tsp.points[1].co = (0.5, 1.0, 0, 1); tsp.points[2].co = (1, 0.85, 0, 1)
        taper = bpy.data.objects.new(tag + '_tap' + nm, tp); link(taper, PROTO)
        cu.taper_object = taper
        arm = bpy.data.objects.new(tag + '_armm' + nm, cu); link(arm, c)
        arm.data.materials.append(mt.get('arm', mt['torso_plain']))
        parent_keep(arm, piv)
        # pulso + mão em C
        hp = empty(tag + '_hand' + nm, (sx * 9.3 * MM, -4.6 * MM, 12.3 * MM), c)
        parent_keep(hp, piv)
        wr = cylinder(tag + '_wrist' + nm, 1.5 * MM, 2.6 * MM, 16, mt['hand'], c=c)
        orient(wr, (sx * 9.3 * MM, -4.0 * MM, 13.2 * MM), (0, -0.6, -1))
        parent_keep(wr, hp)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=2.0 * MM)
        hd = bpy.context.active_object
        bpy.context.collection.objects.unlink(hd); link(hd, c)
        hd.name = tag + '_handm' + nm
        hd.scale = (0.9, 1.0, 1.15)
        for p in hd.data.polygons: p.use_smooth = True
        hd.data.materials.append(mt['hand'])
        hd.location = (sx * 9.3 * MM, -5.2 * MM, 11.4 * MM)
        parent_keep(hd, hp)
        arms[nm] = piv
        legs['hand' + nm] = hp
    # cabeça
    hpiv = empty(tag + '_headp', (0, 0, 27.2 * MM), c)
    parent_keep(hpiv, torso)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * 5.0 * MM * (1 + 0.06 * z), y * 4.7 * MM, z * 4.7 * MM + 31.7 * MM))
    head = bm_obj(tag + '_head', bm, mt['head'], smooth=True, c=c)
    parent_keep(head, hpiv)
    out = dict(root=root, hip=hip, torso=torso, head=hpiv, headm=head, legL=legs['L'], legR=legs['R'], armL=arms['L'], armR=arms['R'],
               handL=legs['handL'], handR=legs['handR'])
    return out

def face_mat(name, img, skin):
    return printed(name, skin, img, cyl_map(27.2 * MM, 35.6 * MM), rough=0.2, dust=0.25)

def torso_mat(name, col, img, back=None):
    return printed(name, col, img, front_map(-7.8 * MM, 7.8 * MM, 12.8 * MM, 25.4 * MM), dust=0.35)

def legs_mat(name, col, img):
    # pernas: imagem cobre x[-7.8,7.8], z[0,12.8] (frente das duas pernas)
    def mp(nt, sep):
        # coordenadas de objeto de cada perna são locais (origem em x=±3.9mm) -> usamos coordenadas do quadril via 'Object' do pai? aproximação: u por perna
        u = mnode(nt, 'DIVIDE', mnode(nt, 'ADD', sep.outputs[0], 3.9 * MM), 7.8 * MM)
        u = mnode(nt, 'MULTIPLY', u, 0.5)
        v = mnode(nt, 'DIVIDE', sep.outputs[2], 9.8 * MM)
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        vt = nt.nodes.new('ShaderNodeVectorTransform'); vt.convert_from = 'WORLD'; vt.convert_to = 'OBJECT'; vt.vector_type = 'NORMAL'
        nt.links.new(geo.outputs['Normal'], vt.inputs[0])
        s2 = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(vt.outputs[0], s2.inputs[0])
        mk = nt.nodes.new('ShaderNodeMapRange'); mk.inputs['From Min'].default_value = -0.25; mk.inputs['From Max'].default_value = -0.6
        nt.links.new(s2.outputs[1], mk.inputs['Value'])
        return comb(nt, u, v), mk.outputs['Result']
    return printed(name, col, img, mp, dust=0.4)

# NB: a estampa das pernas usa u da perna esquerda/direita na mesma metade; fica simétrica (ok para botas/cadarços)

# ---------------------------------------------------------------- acessórios
def hair(tag, piv, mat, style='short', c=FIG):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        if z < -0.1: z = -0.1 + (z + 0.1) * 0.3
        if y < 0 and z < 0.45:  # testa
            z = max(z, 0.45 - 0.3 * (1 - abs(x)))
        v.co = Vector((x * 5.6 * MM, y * 5.6 * MM, z * 4.6 * MM + 34.2 * MM))
        if style == 'long' and y > 0.2:
            v.co.z -= (1 - z) * 7.0 * MM * min(1, y * 1.6)
            v.co.y += 1.2 * MM
        if style == 'mid' and y > 0.0:
            v.co.z -= (1 - z) * 3.0 * MM * min(1, y * 1.6)
    o = bm_obj(tag + '_hair', bm, mat, smooth=True, c=c)
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = sub.render_levels = 1
    if style == 'curl':
        cu = cone(tag + '_curl', 1.0 * MM, 0.2 * MM, 3.0 * MM, mat, c=c)
        orient(cu, (0.8 * MM, -5.2 * MM, 36.5 * MM), (0.3, -0.5, -1))
        parent_keep(cu, piv)
    parent_keep(o, piv)
    return o

def cowl(tag, piv, mat, ears=True, wings=None, c=FIG):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1)
    dels = []
    for v in bm.verts:
        x, y, z = v.co
        if y < -0.35 and z < 0.05:  # abertura do rosto (frente, metade de baixo)
            dels.append(v)
        v.co = Vector((x * 5.5 * MM, y * 5.5 * MM, z * 5.4 * MM + 32.6 * MM))
        if z < -0.2: v.co.z = 32.6 * MM - 0.2 * 5.4 * MM + (z + 0.2) * 9.0 * MM
    bmesh.ops.delete(bm, geom=dels, context='VERTS')
    o = bm_obj(tag + '_cowl', bm, mat, smooth=True, c=c)
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.5 * MM
    parent_keep(o, piv)
    if ears:
        for sx in (-1, 1):
            e = cone(tag + '_ear%d' % sx, 1.5 * MM, 0.15 * MM, 5.5 * MM, mat, c=c)
            e.scale = (1, 0.55, 1)
            orient(e, (sx * 2.9 * MM, 0.4 * MM, 36.6 * MM), (sx * 0.12, 0, 1))
            parent_keep(e, piv)
    if wings:
        for sx in (-1, 1):
            e = cone(tag + '_wing%d' % sx, 1.4 * MM, 0.1 * MM, 4.5 * MM, wings, c=c)
            e.scale = (0.4, 1, 1)
            orient(e, (sx * 5.2 * MM, 0, 33.0 * MM), (sx * 1, 0.25, 0.6))
            parent_keep(e, piv)
    return o

def cape_mesh(tag, length, width_top, width_bot, mat, nx=18, ny=26, c=FIG, tatter=False):
    """capa de tecido: grade em pé atrás do pescoço (y positivo), topo em z=25.4mm"""
    bm = bmesh.new()
    rows = []
    for j in range(ny + 1):
        t = j / ny
        w = width_top + (width_bot - width_top) * t
        row = []
        for i in range(nx + 1):
            u = i / nx - 0.5
            z = 25.6 * MM - t * length
            y = 5.6 * MM + 0.6 * MM * t + 1.2 * MM * (1 - (2 * u) ** 2) * min(1, t * 4)
            if tatter and j == ny:
                z += random.uniform(0, 4) * MM
            row.append(bm.verts.new((u * w, y, z)))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            if tatter and j >= ny - 3 and (i % 4 == 1) and j >= ny - (1 + i % 3):
                continue
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    o = bm_obj(tag + '_cape', bm, mat, smooth=True, c=c)
    vg = o.vertex_groups.new(name='pin')
    vg.add([v.index for v in o.data.vertices if v.co.z > 25.0 * MM], 1.0, 'REPLACE')
    return o

def cloth_mod(o, quality=6, pin='pin'):
    cm = o.modifiers.new('cloth', 'CLOTH')
    s = cm.settings
    s.quality = quality
    s.mass = 0.12
    s.tension_stiffness = s.compression_stiffness = 40
    s.shear_stiffness = 20
    s.bending_stiffness = 0.25
    s.air_damping = 1.5
    s.vertex_group_mass = pin
    s.shrink_min = 0.0
    cm.collision_settings.use_self_collision = False
    cm.collision_settings.distance_min = 0.15 * MM
    cm.collision_settings.collision_quality = 4
    return cm

# ---------------------------------------------------------------- PERSONAGENS
SK = C['skin']
black = pmat('black'); dbg = pmat('dbg'); silver = pmat('silver', metal=1.0, rough=0.22, dust=0.2)
gold = pmat('gold', metal=1.0, rough=0.25, dust=0.2)
clothB = plastic('cloth_black', C['black'], rough=0.75, dust=0.2)
clothR = plastic('cloth_red', C['red'], rough=0.75, dust=0.25)

# Rei Riso (vilão original)
rei_face = face_mat('rei_face', T('rei_face_g00_m0'), C['pale'])
rei_cfg = dict(hip=black, legs=legs_mat('rei_legs', C['black'], T('rei_legs')), torso=torso_mat('rei_torso', C['black'], T('rei_torso')),
               torso_plain=black, arm=black, hand=pmat('pale', rough=0.25), head=rei_face, head_plain=black, neckmat=plastic('neck_matte', C['black'], rough=0.6, dust=0.1))
B = minifig('rei', rei_cfg)
# capuz carmesim + coroa de ferro torta
hoodmat = plastic('cloth_crimson', lin((70, 10, 16)), rough=0.7, dust=0.2)
cowl('rei', B['head'], hoodmat, ears=False)
iron = pmat('iron', lin((95, 70, 55)), metal=1.0, rough=0.45, dust=0.3)
bpy.ops.mesh.primitive_torus_add(major_radius=4.7 * MM, minor_radius=0.7 * MM, major_segments=48, minor_segments=10, location=(0, 0, 35.9 * MM))
band = bpy.context.active_object; band.name = 'rei_crown'
band.rotation_euler = (math.radians(-8), math.radians(5), 0)
band.data.materials.append(iron)
for p in band.data.polygons: p.use_smooth = True
parent_keep(band, B['head'])
rnd_c = random.Random(11)
for k in range(7):
    a = 2 * math.pi * k / 7 + 0.2
    hgt = rnd_c.uniform(2.0, 5.0) * MM
    base = Vector((math.sin(a) * 4.7 * MM, -math.cos(a) * 4.7 * MM, 36.0 * MM - 0.6 * MM * math.cos(a)))
    dirv = Vector((math.sin(a) * 0.35 + rnd_c.uniform(-0.2, 0.2), -math.cos(a) * 0.35, 1)).normalized()
    sp = cone('rei_prong%d' % k, 1.0 * MM, 0.12 * MM, hgt, iron, seg=6)
    orient(sp, base - dirv * 0.4 * MM, dirv)
    parent_keep(sp, B['head'])
# gola alta
bm = bmesh.new()
segs = 40; rows = []
for j in range(7):
    t = j / 6
    rr = (5.2 + 3.6 * t) * MM
    z = 25.0 * MM + t * 8.0 * MM
    row = []
    for i in range(segs + 1):
        a = math.radians(-120 + 240 * i / segs) + math.pi
        row.append(bm.verts.new((math.sin(a) * rr, -math.cos(a) * rr * 0.8 + 0.6 * MM, z + (0.6 * MM * t if i in (0, segs) else 0))))
    rows.append(row)
for j in range(6):
    for i in range(segs):
        bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
collar = bm_obj('rei_collar', bm, pmat('helm_black', C['black'], rough=0.3, dust=0.2), smooth=True)
collar.modifiers.new('sol', 'SOLIDIFY').thickness = 0.6 * MM
parent_keep(collar, B['torso'])
# correntes 3D no peito (elos) e pendendo do cinto
def chain(name, pts, link_len=1.6 * MM, mat=silver, par=None):
    cu_pts = [Vector(p) for p in pts]
    total = sum((cu_pts[i + 1] - cu_pts[i]).length for i in range(len(cu_pts) - 1))
    n = int(total / link_len)
    objs = []
    for k in range(n):
        d = k * link_len; acc = 0
        for i in range(len(cu_pts) - 1):
            seg = (cu_pts[i + 1] - cu_pts[i]).length
            if acc + seg >= d:
                t = (d - acc) / seg
                p = cu_pts[i].lerp(cu_pts[i + 1], t); dv = cu_pts[i + 1] - cu_pts[i]; break
            acc += seg
        bpy.ops.mesh.primitive_torus_add(major_radius=0.75 * MM, minor_radius=0.22 * MM, major_segments=12, minor_segments=6)
        l = bpy.context.active_object; l.name = '%s_%d' % (name, k)
        l.scale = (1.5, 1, 1)
        q = dv.normalized().to_track_quat('X', 'Z') @ Quaternion((1, 0, 0), (math.pi / 2) * (k % 2))
        l.rotation_mode = 'QUATERNION'; l.rotation_quaternion = q; l.location = p
        l.data.materials.append(mat)
        for pp in l.data.polygons: pp.use_smooth = True
        if par: parent_keep(l, par)
        objs.append(l)
    return objs
chain('rei_chainA', [(-5.6 * MM, -4.3 * MM, 24.6 * MM), (-1.0 * MM, -4.6 * MM, 19.5 * MM), (4.6 * MM, -4.6 * MM, 14.0 * MM)], par=B['torso'])
chain('rei_chainB', [(5.6 * MM, -4.3 * MM, 24.6 * MM), (3.0 * MM, -4.5 * MM, 21.0 * MM)], par=B['torso'])
chain('rei_chainC', [(-6.0 * MM, -4.2 * MM, 13.2 * MM), (-6.6 * MM, -4.6 * MM, 9.0 * MM), (-6.2 * MM, -4.8 * MM, 6.0 * MM)], par=B['root'])
# foice na mão direita
scy = empty('rei_scythe')
h = cylinder('scythe_handle', 0.9 * MM, 34 * MM, 12, pmat('darkbrown', rough=0.4))
h.location = (0, 0, -14 * MM); parent_keep(h, scy)
bm = bmesh.new()
pts = []
for i in range(13):
    t = i / 12
    a_ = math.radians(10 + 150 * t)
    r_ = 12 * MM
    cx, cz = -math.sin(a_) * r_ * 0.9, 19 * MM + (math.cos(a_) - 1) * -r_ * 0.35 + 2 * MM
    w_ = 3.2 * MM * (1 - t) + 0.2 * MM
    pts.append((bm.verts.new((cx, -0.3 * MM, cz)), bm.verts.new((cx, 0.3 * MM, cz)), bm.verts.new((cx - w_ * 0.2, 0, cz - w_))))
for i in range(12):
    for k in range(3):
        bm.faces.new((pts[i][k], pts[i + 1][k], pts[i + 1][(k + 1) % 3], pts[i][(k + 1) % 3]))
bl = bm_obj('scythe_blade', bm, None)
bl.data.materials.append(pmat('blade', C['silver'], metal=1.0, rough=0.15, dust=0.1))
parent_keep(bl, scy)
sp2 = cone('scythe_spike', 1.1 * MM, 0.1 * MM, 5 * MM, silver); sp2.location = (0, 0, 20 * MM); parent_keep(sp2, scy)
bpy.context.view_layer.update()
hw = B['handR'].matrix_world.translation.copy()
scy.location = (hw.x + 0.0 * MM, hw.y - 1.2 * MM, hw.z)
scy.rotation_euler = (math.radians(-10), math.radians(8), math.radians(-20))
parent_keep(scy, B['handR'])
# capa com simulação
rei_cape = cape_mesh('rei', 24 * MM, 13 * MM, 26 * MM, hoodmat, nx=22, ny=30, tatter=True)
parent_keep(rei_cape, B['torso'])
B['root'].location = (0, 0, PH)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- Liga caída
def hero(tag, cfg_extra, accessories, pose, place_at, yaw, lie='back'):
    base = dict(hip=cfg_extra.get('hip', black), legs=cfg_extra['legs'], torso=cfg_extra['torso'], torso_plain=cfg_extra.get('arm', black),
                arm=cfg_extra.get('arm', black), hand=cfg_extra.get('hand', pmat('skin_p', SK)), head=cfg_extra['face'],
                head_plain=cfg_extra.get('head_plain', pmat('skin_p', SK)), neckmat=cfg_extra.get('neckmat', pmat('skin_p', SK)))
    F = minifig(tag, base)
    for acc in accessories: acc(tag, F)
    # pose
    F['armL'].rotation_euler = (math.radians(pose.get('aL', 0)), 0, 0)
    F['armR'].rotation_euler = (math.radians(pose.get('aR', 0)), 0, 0)
    F['legL'].rotation_euler = (math.radians(pose.get('lL', 0)), 0, 0)
    F['legR'].rotation_euler = (math.radians(pose.get('lR', 0)), 0, 0)
    F['head'].rotation_euler = (0, 0, math.radians(pose.get('h', 0)))
    F['handL'].rotation_euler = (0, math.radians(pose.get('hdL', 0)), 0)
    r = F['root']
    if lie == 'back':
        r.rotation_euler = (math.radians(-90), 0, math.radians(yaw))
        r.location = (place_at[0], place_at[1], PH + 3.9 * MM)
    elif lie == 'front':
        r.rotation_euler = (math.radians(90), 0, math.radians(yaw))
        r.location = (place_at[0], place_at[1], PH + 4.6 * MM)
    elif lie == 'side':
        r.rotation_euler = (math.radians(-90), math.radians(88), math.radians(yaw))
        r.location = (place_at[0], place_at[1], PH + 8.0 * MM)
    return F

def acc_hair(mat, style):
    return lambda tag, F: hair(tag, F['head'], mat, style)

def acc_cape(mat, static=True):
    def f(tag, F):
        STATIC_CAPES.append((tag, F, mat))
    return f

def ground_cape(tag, F, mat):
    bpy.context.view_layer.update()
    neck = F['torso'].matrix_world @ Vector((0, 0, 25.4 * MM))
    feet = F['root'].matrix_world @ Vector((0, 0, 0))
    d = (feet - neck); d.z = 0; L = d.length; d.normalize()
    sx = Vector((-d.y, d.x, 0))
    bm = bmesh.new(); nx, ny = 20, 24; rows = []
    for j in range(ny + 1):
        t = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx - 0.5
            w = (16 + 22 * t) * MM
            p = neck + d * (t * 34 * MM - 2 * MM) + sx * (u * w + 3 * MM * math.sin(t * 5 + u * 3))
            z = PH + 0.4 * MM + 1.6 * MM * max(0, math.sin(u * 9 + t * 4)) * (0.3 + t) + (1.8 * MM if abs(u) < 0.3 and t < 0.7 else 0) * 0
            if j == ny: p += d * random.uniform(-3, 2) * MM
            row.append(bm.verts.new((p.x, p.y, z)))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    o = bm_obj(tag + '_gcape', bm, mat, smooth=True)
    o.modifiers.new('sol', 'SOLIDIFY').thickness = 0.4 * MM
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = 1

def acc_tiara(tag, F):
    bpy.ops.mesh.primitive_torus_add(major_radius=5.2 * MM, minor_radius=0.45 * MM, location=(0, 0, 34.0 * MM))
    t = bpy.context.active_object; t.name = tag + '_tiara'; t.rotation_euler = (math.radians(-12), 0, 0)
    t.data.materials.append(gold); parent_keep(t, F['head'])
    st = cone(tag + '_star', 1.0 * MM, 0.2 * MM, 0.6 * MM, pmat('red')); orient(st, (0, -5.6 * MM, 34.8 * MM), (0, -1, 0.2))
    parent_keep(st, F['head'])

def acc_lantern_ring(tag, F):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0 * MM)
    rg = bpy.context.active_object; rg.name = tag + '_ring'
    rg.data.materials.append(plastic('ring_glow', C['green'], trans=0.6, emis=(0.15, 1, 0.3), estr=30, dust=0))
    bpy.context.view_layer.update()
    rg.location = F['handR'].matrix_world.translation
    parent_keep(rg, F['handR'])
    RING.append(rg)

def acc_trident(tag, F):
    t = empty(tag + '_trident')
    h = cylinder(tag + '_trh', 0.8 * MM, 40 * MM, 10, gold); h.location = (0, 0, -10 * MM); parent_keep(h, t)
    for k in (-1, 0, 1):
        p = cone(tag + '_trp%d' % k, 0.7 * MM, 0.05 * MM, 6 * MM, gold); p.location = (k * 2.4 * MM, 0, 30 * MM); parent_keep(p, t)
    bar = box(tag + '_trb', -3 * MM, 3 * MM, -0.6 * MM, 0.6 * MM, 29 * MM, 30.5 * MM, gold); parent_keep(bar, t)
    TRIDENT.append(t)

def acc_cy(tag, F):
    for nm in ('hip',):
        pass

STATIC_CAPES, RING, TRIDENT = [], [], []
heroes = {}
skin_p = pmat('skin_p', SK)
nougat = pmat('nougat')
navy = pmat('navy', lin((20, 30, 70))); orange = pmat('orange')
mag = pmat('mag', lin((170, 30, 110))); whiteP = pmat('white')
mint = pmat('mint', lin((90, 200, 160))); stone = pmat('stone', lin((120, 105, 90))); brownP = pmat('brown')
purp = pmat('purp', lin((90, 40, 140))); yel = pmat('yellow')
pwhite = pmat('pwhite', lin((235, 235, 240)), rough=0.2); steel = pmat('steel', lin((70, 95, 140)), metal=0.6, rough=0.3)
clothO = plastic('cloth_orange', C['orange'], rough=0.75, dust=0.25)
clothS = plastic('cloth_steel', lin((40, 60, 110)), rough=0.75, dust=0.25)
# Capitão Cometa
heroes['com'] = hero('com', dict(legs=legs_mat('com_legs', C['blue'], T('cometa_legs')) if False else legs_mat('com_legs', lin((20, 30, 70)), T('cometa_legs')),
                                 torso=torso_mat('com_torso', lin((20, 30, 70)), T('cometa_torso')), arm=navy, hip=orange,
                                 face=face_mat('com_face', T('cometa_face'), SK)),
                     [acc_hair(pmat('hair_black', C['black'], rough=0.3), 'short'), acc_cape(clothO)],
                     dict(aL=-160, aR=35, lL=12, lR=-18, h=35), (0.12, -0.64), 15, 'back')
# Aurora
DSK = lin((190, 130, 95)); dskin = pmat('dskin', DSK)
heroes['aur'] = hero('aur', dict(legs=legs_mat('aur_legs', lin((170, 30, 110)), T('aurora_legs')), torso=torso_mat('aur_torso', lin((170, 30, 110)), T('aurora_torso')),
                               arm=mag, hand=whiteP, hip=whiteP, face=face_mat('aur_face', T('aurora_face'), DSK), head_plain=dskin, neckmat=dskin),
                    [acc_hair(pmat('hair_silver', lin((215, 215, 225)), rough=0.3), 'long')], dict(aL=60, aR=-120, lL=-20, lR=10, h=-40), (0.40, -0.08), -60, 'back')
# Vento (capacete com crista)
def acc_vento(tag, F):
    cowl(tag, F['head'], mint, ears=False)
    fin = cone(tag + '_fin', 2.2 * MM, 0.2 * MM, 5.0 * MM, whiteP, seg=4)
    fin.scale = (0.25, 1.6, 1); orient(fin, (0, 0.6 * MM, 38.6 * MM), (0, 0.5, 1)); parent_keep(fin, F['head'])
heroes['ven'] = hero('ven', dict(legs=legs_mat('ven_legs', lin((90, 200, 160)), T('vento_legs')), torso=torso_mat('ven_torso', lin((90, 200, 160)), T('vento_torso')),
                               arm=mint, hand=whiteP, hip=whiteP, face=face_mat('ven_face', T('vento_face'), SK)),
                    [acc_vento], dict(aL=-90, aR=-30, lL=40, lR=-10, h=20), (-0.36, 0.45), 125, 'side')
# Rocha (escudo redondo caído ao lado)
RSK = lin((160, 110, 80)); rskin = pmat('rskin', RSK)
def acc_shield(tag, F):
    t = empty(tag + '_shield')
    d1 = cylinder(tag + '_sh1', 9 * MM, 1.4 * MM, 32, stone); d1.parent = t
    d2 = cylinder(tag + '_sh2', 3 * MM, 2.0 * MM, 16, pmat('lbg')); d2.parent = t
    TRIDENT.append(t)
heroes['roc'] = hero('roc', dict(legs=legs_mat('roc_legs', lin((120, 105, 90)), T('rocha_legs')), torso=torso_mat('roc_torso', lin((120, 105, 90)), T('rocha_torso')),
                               arm=stone, hand=rskin, hip=brownP, face=face_mat('roc_face', T('rocha_face'), RSK), head_plain=rskin, neckmat=rskin),
                    [acc_hair(pmat('hair_brown', C['darkbrown'], rough=0.3), 'mid'), acc_shield], dict(aL=20, aR=-75, lL=0, lR=25, h=-20), (0.40, 0.52), -20, 'back')
# Lume (orbe brilhante na mão)
LSK = lin((120, 80, 55)); lskin = pmat('lskin', LSK)
def acc_orb(tag, F):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.6 * MM)
    rg = bpy.context.active_object; rg.name = tag + '_orb'
    rg.data.materials.append(plastic('orb_glow', lin((150, 80, 255)), trans=0.6, emis=(0.6, 0.3, 1.0), estr=30, dust=0))
    bpy.context.view_layer.update()
    rg.location = F['handR'].matrix_world.translation
    parent_keep(rg, F['handR'])
    RING.append(rg)
heroes['lum'] = hero('lum', dict(legs=legs_mat('lum_legs', C['yellow'], T('lume_legs')), torso=torso_mat('lum_torso', C['yellow'], T('lume_torso')),
                               arm=purp, hand=yel, hip=purp, face=face_mat('lum_face', T('lume_face'), LSK), head_plain=lskin, neckmat=lskin),
                    [acc_hair(pmat('blonde', rough=0.3), 'curl'), acc_orb], dict(aL=-40, aR=-150, lL=-15, lR=30, h=-30),
                    (-0.42, -0.22), 75, 'back')
# Pulso (armadura branca)
heroes['pul'] = hero('pul', dict(legs=legs_mat('pul_legs', lin((235, 235, 240)), T('pulso_legs')), torso=torso_mat('pul_torso', lin((235, 235, 240)), T('pulso_torso')),
                               arm=pwhite, hand=pmat('dbg'), hip=pmat('dbg'), face=face_mat('pul_face', T('pulso_face'), SK)),
                    [], dict(aL=-70, aR=50, lL=20, lR=0, h=15), (0.30, -0.92), 160, 'back')
# Sentinela (elmo de aço, capa azul)
def acc_helm(tag, F):
    cowl(tag, F['head'], steel, ears=False)
    pl = cone(tag + '_plume', 1.2 * MM, 0.3 * MM, 6.0 * MM, pmat('red'), seg=8)
    orient(pl, (0, 1.5 * MM, 39.0 * MM), (0, 0.8, 0.6)); parent_keep(pl, F['head'])
heroes['sen'] = hero('sen', dict(legs=legs_mat('sen_legs', lin((70, 95, 140)), T('sentinela_legs')), torso=torso_mat('sen_torso', lin((70, 95, 140)), T('sentinela_torso')),
                                 arm=steel, hand=pmat('dbg'), hip=pmat('dbg'), face=face_mat('sen_face', T('sentinela_face'), SK)),
                     [acc_helm, acc_cape(clothS)], dict(aL=-170, aR=-20, lL=-10, lR=15, h=-50),
                     (-0.28, -0.78), 210, 'front')
bpy.context.view_layer.update()
for (tag, F, mat) in STATIC_CAPES:
    ground_cape(tag, F, mat)
# escudo caído ao lado do Rocha, orbe brilhando
for t in TRIDENT:
    t.location = (0.40 + 0.16, 0.52 - 0.05, PH + 1.0 * MM)
    t.rotation_euler = (math.radians(12), math.radians(-8), 0)

# ---------------------------------------------------------------- CENÁRIO: Torre da Aliança em ruínas
floorc = 'lbg'
# placas-base (tiles com studs) — instâncias de um tile 32x32
tile_proto = brick_mesh(32, 32, PH, pmat('base_grey', C['dbg'], rough=0.3, dust=0.6), 'TILE')
N_T = 5
for i in range(N_T):
    for j in range(N_T):
        o = bpy.data.objects.new('tile_%d_%d' % (i, j), tile_proto.data)
        o.location = ((i - N_T // 2) * 32 * P, (j - N_T // 2 + 1) * 32 * P, 0)
        link(o, SET)
# piso de mármore (placas brancas/cinza) em volta do centro
for i in range(-14, 15, 2):
    for j in range(-12, 16, 4):
        if random.random() < 0.35: continue
        ck = 'lbg' if (i // 2 + j // 4) % 2 == 0 else 'dbg'
        o = place('p2x4', ck, (i * P + P / 2, j * P + 2 * P, PH))
        if random.random() < 0.15:
            o.rotation_euler = (random.uniform(-0.15, 0.15), random.uniform(-0.15, 0.15), random.uniform(-0.3, 0.3))
            o.location.z += 0.01

# fachada: parede de tijolos com grande arco, topo quebrado e buracos
WALL_Y = 2.0
def wall(x0, x1, y, rows, arch=None, colkey=('white', 'lbg'), broken=0.5, holes=()):
    nstud = int((x1 - x0) / P)
    for r in range(rows):
        z = PH + r * BH
        off = 2 if r % 2 else 0
        i = -off
        while i < nstud:
            ln = 4 if random.random() < 0.7 else 2
            cx = x0 + (i + ln / 2) * P
            # topo quebrado: altura máxima varia com ruído
            hmax = rows * (1 - broken * (0.5 + 0.5 * math.sin(cx * 3.1 + 1.3) * math.sin(cx * 1.3)) - broken * 0.3 * random.random())
            ok = r < hmax
            if arch:
                ax, aw, ah = arch
                dx = (cx - ax) / aw; dz = (z - PH) / ah
                if abs(dx) < 1 and (dz < 0.55 or dx * dx + ((dz - 0.55) / 0.45) ** 2 < 1):
                    ok = False
            for (hx, hz, hr) in holes:
                if (cx - hx) ** 2 + ((z - hz) * 1.2) ** 2 < hr ** 2:
                    ok = False
            if ok and cx > x0 and cx < x1:
                ck = colkey[0] if random.random() < 0.82 else colkey[1]
                if random.random() < 0.04: ck = 'dbg'
                o = place('1x%d' % ln, ck, (cx, y, z), (0, 0, math.pi / 2))
                if random.random() < 0.06:
                    o.rotation_euler = (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), math.pi / 2 + random.uniform(-0.1, 0.1))
            i += ln
wall(-2.4, 2.4, WALL_Y, 26, arch=(0.0, 0.62, 1.9), broken=0.45, holes=[(-1.4, 1.2, 0.35), (1.55, 1.6, 0.3)])
wall(-2.4, 2.4, WALL_Y + P, 26, arch=(0.0, 0.62, 1.9), broken=0.55, holes=[(-1.4, 1.2, 0.38), (1.55, 1.6, 0.34)])
# janelas azuis escuras (vitrais) nas laterais
for sx in (-1, 1):
    for k in range(3):
        zz = PH + (4 + k * 5) * BH
        for col in range(3):
            if random.random() < 0.3: continue
            place('1x2', 'blue_glass', (sx * (1.0 + col * 2 * P), WALL_Y - P, zz), (0, 0, math.pi / 2))
# letreiro quebrado no arco
fnt = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
txt = 'TORRE DA ALIANÇA'
for k, ch in enumerate(txt):
    if ch == ' ': continue
    cu = bpy.data.curves.new('L%d' % k, 'FONT'); cu.body = ch; cu.font = fnt; cu.size = 0.16; cu.extrude = 0.012; cu.align_x = 'CENTER'
    o = bpy.data.objects.new('letter_%d' % k, cu); link(o, SET)
    a = math.radians(150 - 120 * k / (len(txt) - 1))
    o.location = (math.cos(a) * 0.86, WALL_Y - 0.04, 1.30 + math.sin(a) * 0.62)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.rotation_euler.y = -(a - math.pi / 2)
    o.data.materials.append(pmat('lbg'))
    if k in (2, 9, 13):  # letras caídas
        o.location = (o.location.x + random.uniform(-0.1, 0.1), WALL_Y - 0.35 - random.uniform(0, 0.3), PH + 0.01)
        o.rotation_euler = (0, 0, random.uniform(-1, 1))
# colunas (tijolos redondos 2x2 empilhados), quebradas
def column(x, y, n, fallen=False, rot=0.0):
    for k in range(n):
        if fallen:
            o = place('r2x2', 'white', (x + math.cos(rot) * k * BH * 1.02, y + math.sin(rot) * k * BH * 1.02, PH + P),
                      (0, math.pi / 2, rot))
            o.rotation_euler = (random.uniform(-0.05, 0.05), math.pi / 2, rot + random.uniform(-0.05, 0.05))
        else:
            o = place('r2x2', 'white', (x, y, PH + P / 4 + k * BH), (0, 0, random.uniform(0, 1)))
            if k == n - 1:
                o.rotation_euler = (random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), 0)
for (x, y, n) in [(-1.7, 1.1, 14), (-1.7, 0.4, 4), (1.7, 1.1, 9), (1.7, 0.4, 16), (-1.1, 1.6, 20), (1.1, 1.6, 6)]:
    column(x, y, n)
    place('p2x4', 'white', (x, y, PH), (0, 0, 0))
column(1.25, 0.15, 12, fallen=True, rot=2.7)
column(-1.45, -0.2, 9, fallen=True, rot=0.4)
# escombros: tijolos soltos (pilhas perto das paredes e espalhados)
kinds = ['1x2', '1x4', '2x2', '2x4', '1x1', 'p1x2', '1x6', 'p1x4']
HERO_POS = [(0.12, -0.64), (0.06, -0.33), (0.40, -0.08), (-0.36, 0.45), (0.40, 0.52), (-0.42, -0.22), (0.30, -0.92), (-0.28, -0.78)]
for k in range(560):
    if k < 380:  # pilhas junto à parede e colunas
        cx = random.uniform(-2.3, 2.3)
        cy = WALL_Y - random.expovariate(1 / 0.25) - 0.05
        if abs(cx) < 0.55 and random.random() < 0.7: cy -= random.uniform(0, 0.4)
    else:
        a = random.uniform(0, 2 * math.pi); rr = random.uniform(0.25, 2.2)
        cx, cy = math.cos(a) * rr, math.sin(a) * rr * 0.9 + 0.2
        if math.hypot(cx, cy) < 0.42: continue
        if cy < 0.1 and abs(cx - 0.12 * cy) < 0.4 and random.random() < 0.85: continue
        if any(math.hypot(cx - hx, cy - hy) < 0.16 for hx, hy in HERO_POS): continue
    ck = random.choice(['white', 'white', 'lbg', 'lbg', 'dbg', 'white', 'tan', 'blue_glass' if random.random() < 0.1 else 'lbg'])
    hz = PH + random.expovariate(1 / 0.02) if k < 380 else PH
    tilt = (random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6)) if random.random() < 0.5 else (0, 0)
    place(random.choice(kinds), ck, (cx, cy, hz), (tilt[0], tilt[1], random.uniform(0, 6.28)))
# chamas (peças translúcidas laranja, emissivas) + luzes pontuais
flame_mat = plastic('flame', lin((255, 140, 30)), rough=0.1, trans=0.4, emis=(1.0, 0.45, 0.08), estr=12, dust=0)
FIRES = []
for (x, y, s) in [(-1.25, 1.55, 1.2), (1.45, 1.3, 1.0), (0.85, -0.2, 0.7), (-0.95, 0.35, 0.8), (1.9, 0.2, 1.1), (-2.0, 0.9, 1.0), (0.3, 1.75, 0.9)]:
    grp = empty('fire_%d' % len(FIRES), (x, y, PH)); link_to = SET
    for f in range(5):
        fl = cone('flame_%d_%d' % (len(FIRES), f), 2.2 * MM * s, 0.2 * MM, random.uniform(9, 16) * MM * s, flame_mat, seg=10)
        fl.location = (x + random.uniform(-6, 6) * MM * s, y + random.uniform(-6, 6) * MM * s, PH)
        fl.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 0)
        fl.scale = (1, 0.5, 1)
        tw = fl.modifiers.new('tw', 'SIMPLE_DEFORM'); tw.deform_method = 'TWIST'; tw.angle = random.uniform(-1, 1)
    bpy.ops.object.light_add(type='POINT', location=(x, y, PH + 0.05 * s))
    L = bpy.context.active_object; L.name = 'firelight_%d' % len(FIRES)
    L.data.energy = 16 * s; L.data.color = (1.0, 0.42, 0.12); L.data.shadow_soft_size = 0.03
    FIRES.append((L, 16 * s, random.uniform(0, 10)))

# fumaça volumétrica (cubos com densidade por ruído animado)
smoke_mat = bpy.data.materials.new('smoke'); smoke_mat.use_nodes = True
nt = smoke_mat.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
vol = nt.nodes.new('ShaderNodeVolumePrincipled')
vol.inputs['Color'].default_value = (0.25, 0.24, 0.24, 1)
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 4
gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.45; mr.inputs['From Max'].default_value = 0.75
mr.inputs['To Max'].default_value = 3.0
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
nt.links.new(tc.outputs['Object'], gr.inputs['Vector'])
nt.links.new(mr.outputs['Result'], mul.inputs[0]); nt.links.new(gr.outputs['Fac'], mul.inputs[1])
nt.links.new(mul.outputs[0], vol.inputs['Density'])
nt.links.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
SMOKE_MAP = mp
for (x, y, s) in [(-1.3, 1.6, 0.9), (1.5, 1.3, 0.8), (1.9, 0.2, 0.7), (-2.0, 0.9, 0.8), (0.2, 2.3, 1.4)]:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, PH + 0.5 * s))
    sm = bpy.context.active_object; sm.name = 'smoke'
    sm.scale = (0.55 * s, 0.55 * s, 0.9 * s)
    sm.data.materials.append(smoke_mat)
mp.inputs['Location'].keyframe_insert('default_value', frame=1)
mp.inputs['Location'].default_value = (0.0, 0.0, -1.6)
mp.inputs['Location'].keyframe_insert('default_value', frame=NF)
for fc in smoke_mat.node_tree.animation_data.action.fcurves if hasattr(smoke_mat.node_tree.animation_data.action, 'fcurves') else []:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# faíscas: pequenas esferas emissivas com trajetórias balísticas (keyframes -> motion blur)
spark_mat = plastic('spark', (1, 0.6, 0.2), emis=(1, 0.55, 0.15), estr=60, dust=0)
SPARKS = []
for k in range(36):
    fx, fy, _ = random.choice([(-1.25, 1.55, 0), (1.45, 1.3, 0), (1.9, 0.2, 0), (-2.0, 0.9, 0)])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.9 * MM, segments=8, ring_count=4)
    s = bpy.context.active_object; s.name = 'spark_%d' % k
    s.data.materials.append(spark_mat)
    t0 = random.uniform(0, NF / FPS); life = random.uniform(0.6, 1.4)
    v0 = Vector((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(0.6, 1.4)))
    SPARKS.append((s, Vector((fx, fy, PH + 0.03)), v0, t0, life))
    for f in range(1, NF + 1, 2):
        t = (f - 1) / FPS
        tt = (t - t0) % 3.0
        if tt < life:
            p = SPARKS[-1][1] + v0 * tt + Vector((0, 0, -0.9 * tt * tt))
            s.location = p; s.scale = (1, 1, 1)
        else:
            s.location = (fx, fy, -0.5); s.scale = (0.01, 0.01, 0.01)
        s.keyframe_insert('location', frame=f); s.keyframe_insert('scale', frame=f)

# ---------------------------------------------------------------- céu / mundo
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
wn = w.node_tree; bg = wn.nodes['Background']
tcw = wn.nodes.new('ShaderNodeTexCoord')
cl = wn.nodes.new('ShaderNodeTexNoise'); cl.inputs['Scale'].default_value = 2.5; cl.inputs['Detail'].default_value = 12; cl.inputs['Roughness'].default_value = 0.6
cr = wn.nodes.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (0.004, 0.004, 0.005, 1)
cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = (0.035, 0.03, 0.03, 1)
wn.links.new(tcw.outputs['Generated'], cl.inputs['Vector']); wn.links.new(cl.outputs['Fac'], cr.inputs['Fac'])
wn.links.new(cr.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.0
WORLD_BG = bg
wv = wn.nodes.new('ShaderNodeVolumePrincipled')
wv.inputs['Density'].default_value = 0.028
wv.inputs['Anisotropy'].default_value = 0.35
wv.inputs['Color'].default_value = (0.7, 0.66, 0.64, 1)
wn.links.new(wv.outputs[0], wn.nodes['World Output'].inputs['Volume'])

# ---------------------------------------------------------------- luzes
def area(name, loc, target, energy, size, col):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.active_object; l.name = name
    l.data.energy = energy; l.data.size = size; l.data.color = col
    l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return l
HEAD_W = Vector((0, -0.06, PH + 0.33))
red_key = area('red_key', (0.25, -0.55, 0.22), HEAD_W, 18, 0.15, (1.0, 0.08, 0.06))      # reflexos vermelhos nos dentes
cool_rim = area('cool_rim', (-0.6, 0.9, 0.9), HEAD_W, 30, 0.4, (0.55, 0.65, 1.0))
cool_rim2 = area('cool_rim2', (0.7, 0.8, 0.7), HEAD_W, 22, 0.4, (0.6, 0.7, 1.0))
face_fill = area('face_fill', (-0.2, -0.8, 0.6), HEAD_W, 0.6, 0.5, (0.8, 0.85, 1.0))
moon = area('moon', (1.5, 3.5, 4.0), (0, 0, 0), 140, 2.5, (0.55, 0.62, 0.85))
lightning = area('lightning', (-1.2, -1.8, 4.5), (0, 0.4, 0), 0, 3.0, (0.75, 0.82, 1.0))
field = area('field', (0, -2.5, 3.5), (0, 0, 0), 9, 3.0, (0.6, 0.62, 0.7))

# ---------------------------------------------------------------- animação do Batman que Ri
def sm(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def fr(t): return int(round(t * FPS)) + 1

head = B['head']; armL, armR = B['armL'], B['armR']
LOOK_DATA = []
for f in range(1, NF + 1, 2):
    t = (f - 1) / FPS
    # inclinação lateral 3.5–5.5 s; risada (tremor) 0–3 e 15–18; olhar para câmera 18–20
    tilt = 14 * sm(3.4, 5.4, t) * (1 - sm(9.5, 11.5, t)) + 6 * sm(15, 16, t) * (1 - sm(18, 18.6, t))
    shake = 0
    if t < 3.2 or 15.0 < t < 18.2:
        shake = 2.2 * math.sin(t * 2 * math.pi * 5.5) * (0.6 + 0.4 * math.sin(t * 7))
    nod = -6 * sm(15.2, 16.0, t) * (1 - sm(17.6, 18.2, t))    # cabeça para trás rindo
    yaw = 0.0
    head.rotation_euler = (math.radians(nod + shake * 0.5), math.radians(tilt), math.radians(yaw))
    head.keyframe_insert('rotation_euler', frame=f)
    # braços: parados (levemente à frente); abrem/levantam 15.3–16.6
    up = sm(15.3, 16.6, t)
    armL.rotation_euler = (math.radians(-8 - 150 * up), math.radians(-12 * up), 0)
    armR.rotation_euler = (math.radians(-25 - 150 * up), math.radians(12 * up), 0)
    armL.keyframe_insert('rotation_euler', frame=f); armR.keyframe_insert('rotation_euler', frame=f)
    B['handR'].rotation_euler = (0, math.radians(20 * up), 0)
    B['handR'].keyframe_insert('rotation_euler', frame=f)

# colisão da capa: caixa-proxy arredondada em volta do corpo (estável para o tecido)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.0, 0.14))
proxy = bpy.context.active_object; proxy.name = 'rei_colproxy'; proxy.scale = (0.16, 0.085, 0.27); proxy.hide_render = True
pb = proxy.modifiers.new('b', 'BEVEL'); pb.width = 0.01; pb.segments = 3
proxy.modifiers.new('col', 'COLLISION'); proxy.collision.thickness_outer = 0.002
proxy.display_type = 'WIRE'

# ---------------------------------------------------------------- câmera
camd = bpy.data.cameras.new('cam'); camd.sensor_fit = 'VERTICAL'; camd.sensor_height = 24
cam = bpy.data.objects.new('cam', camd); link(cam); sc.camera = cam
tgt = empty('cam_target'); focus = empty('focus')
tcn = cam.constraints.new('TRACK_TO'); tcn.target = tgt; tcn.track_axis = 'TRACK_NEGATIVE_Z'; tcn.up_axis = 'UP_Y'
camd.dof.use_dof = True; camd.dof.focus_object = focus
bpy.context.view_layer.update()
MOUTH = B['headm'].matrix_world @ Vector((0, -4.9 * MM, 30.0 * MM))
MOUTH = Vector((0, -0.055, B['root'].location.z + 0.295))
HEADC = Vector((0, 0, B['root'].location.z + 0.31))
BODYC = Vector((0, -0.08, B['root'].location.z + 0.15))
SCENEC = Vector((0, 0.15, 0.12))
SUP = Vector((0.06, -0.33, 0.05))

def ease_io(x, p=2.0):
    x = max(0, min(1, x)); return x ** p / (x ** p + (1 - x) ** p)

def cam_state(t):
    # distância (em metros, minifig ~0.4 m)
    keys = [(0, 0.135), (3.0, 0.12), (5.0, 0.42), (6.0, 0.55), (10.0, 1.15), (15.0, 2.3), (18.0, 2.8), (20.0, 2.9)]
    for i in range(len(keys) - 1):
        if keys[i][0] <= t <= keys[i + 1][0]:
            a, b = keys[i], keys[i + 1]
            u = (t - a[0]) / (b[0] - a[0])
            u = ease_io(u, 1.6) if i > 0 else u
            dist = math.exp(math.log(a[1]) + (math.log(b[1]) - math.log(a[1])) * u)
            break
    elev = math.radians(1 + 12 * sm(4, 10, t) + 22 * sm(9.5, 17, t))
    ang = math.radians(-4 + 14 * sm(3, 17, t) - 6 * sm(17, 20, t))
    w1 = sm(2.8, 7.0, t)          # boca -> cabeça
    w2 = sm(6.5, 12.0, t)         # cabeça -> corpo
    w3 = sm(10.0, 17.0, t)        # corpo -> cena
    target = MOUTH.lerp(HEADC, w1).lerp(BODYC, w2).lerp(SCENEC, w3)
    off = Vector((math.sin(ang) * math.cos(elev), -math.cos(ang) * math.cos(elev), math.sin(elev))) * dist
    lens = 50 - 26 * sm(4, 15, t)
    # foco: boca -> cabeça; puxa para o Superman 8.2–9.6 s; volta ao Batman que Ri no drop (10 s)
    fpt = MOUTH.lerp(HEADC, w1).lerp(BODYC + Vector((0, 0, 0.1)), w2 * 0.7)
    rack = sm(7.9, 8.6, t) * (1 - sm(9.6, 10.1, t))
    fpt = fpt.lerp(SUP, rack)
    fstop = 1.6 + 2.6 * sm(0, 10, t) + 3.5 * sm(10, 16, t)
    return target + off, target, lens, fpt, fstop

for f in range(1, NF + 1):
    t = (f - 1) / FPS
    p, tg, lens, fp, fs = cam_state(t)
    cam.location = p; cam.keyframe_insert('location', frame=f)
    tgt.location = tg; tgt.keyframe_insert('location', frame=f)
    focus.location = fp; focus.keyframe_insert('location', frame=f)
    camd.lens = lens; camd.keyframe_insert('lens', frame=f)
    camd.dof.aperture_fstop = fs; camd.dof.keyframe_insert('aperture_fstop', frame=f)

# relâmpagos (energia da luz + mundo); fogo tremeluzente
LIGHTNING = [(4.5, 1.0), (4.62, 0.5), (10.0, 1.2), (10.12, 0.7), (12.7, 0.8), (18.0, 1.4), (18.1, 0.8)]
def flash_at(t):
    v = 0
    for t0, g in LIGHTNING:
        if 0 <= t - t0 < 0.5: v = max(v, g * math.exp(-(t - t0) * 11))
    return v
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    fl = flash_at(t)
    lightning.data.energy = 1800 * fl
    lightning.data.keyframe_insert('energy', frame=f)
    WORLD_BG.inputs['Strength'].default_value = 1 + 6 * fl
    WORLD_BG.inputs['Strength'].keyframe_insert('default_value', frame=f)
    for (L, e0, ph) in FIRES:
        L.data.energy = e0 * (0.75 + 0.25 * math.sin(t * 13 + ph) * math.sin(t * 7.3 + ph * 2) + 0.1 * random.random())
        L.data.keyframe_insert('energy', frame=f)
    # luz vermelha do close: forte no início, cai com o afastamento
    red_key.data.energy = 7 * (1 - 0.5 * sm(5, 12, t))
    red_key.data.keyframe_insert('energy', frame=f)

# ---------------------------------------------------------------- tecidos
sc.frame_set(1)
if not QUICK:
    # capa do Batman que Ri: simulação de 600 quadros
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, PH + 0.3 * MM))
    gplane = bpy.context.active_object; gplane.name = 'ground_col'; gplane.modifiers.new('col', 'COLLISION'); gplane.hide_render = True
    cmB = cloth_mod(rei_cape, quality=10)
    cmB.settings.effector_weights.gravity = 1.0
    cmB.point_cache.frame_start = 1; cmB.point_cache.frame_end = NF
    CLOTH_PENDING = True
else:
    CLOTH_PENDING = False

# ---------------------------------------------------------------- render
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 24
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 3
sc.cycles.volume_bounces = 0
sc.cycles.volume_step_rate = 4.0
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.45
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = 50
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.use_persistent_data = True
sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
# metadados para o script de render (troca de rosto por quadro)
sc['face_mat'] = 'rei_face'
bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
if CLOTH_PENDING:
    cmB.point_cache.use_disk_cache = True
    import time; t0 = time.time()
    def gust(t):
        base = 2.0 + 2.5 * sm(9.8, 10.4, t) - 1.0 * sm(11, 13, t) + 7.0 * sm(15.2, 16.2, t) - 3.0 * sm(18.5, 20, t)
        return base * (0.8 + 0.25 * math.sin(t * 5.3) + 0.15 * math.sin(t * 13.7))
    for f in range(1, NF + 1):
        t = (f - 1) / FPS
        g = gust(t)
        sc.gravity = (g * 0.45 * math.sin(t * 1.7) + 0.6 * math.sin(t * 9.1), g, -9.81)
        sc.frame_set(f)
    sc.gravity = (0, 0, -9.81)
    try:
        with bpy.context.temp_override(scene=sc, point_cache=cmB.point_cache):
            bpy.ops.ptcache.bake_from_cache()
    except Exception as e:
        print('bake_from_cache falhou:', e)
    print('cloth sim s', time.time() - t0)
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
print('BUILD_OK')
