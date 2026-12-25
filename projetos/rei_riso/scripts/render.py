# renderiza quadros a partir do .blend; troca o rosto do Rei Riso por quadro
import bpy, sys, os, math
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, FRAMES, PCT, SPP = argv[0], argv[1], int(argv[2]), int(argv[3])
TEX = argv[4]
bpy.ops.wm.open_mainfile(filepath=argv[5])
sc = bpy.context.scene
sc.render.resolution_percentage = PCT
sc.cycles.samples = SPP
fm = bpy.data.materials['rei_face']
node = fm.node_tree.nodes[fm['tex_node']]
FPS = 30
def sm(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def face_state(t):
    g = sm(0.2, 2.9, t)                       # sorriso cresce 0–3 s
    m = 0.0
    def laugh(t0, t1, rate):
        if t0 <= t <= t1:
            return max(0.0, math.sin((t - t0) * 2 * math.pi * rate)) * sm(t0, t0 + 0.3, t) * (1 - sm(t1 - 0.3, t1, t))
        return 0.0
    m = max(laugh(1.0, 3.2, 3.0), laugh(15.0, 18.2, 3.2), laugh(19.0, 20.0, 3.0) * 0.6)
    return round(g * 10), min(3, round(m * 3))
fl = []
for part in FRAMES.split(','):
    if '-' in part:
        a, b = part.split('-'); fl += list(range(int(a), int(b) + 1))
    else:
        fl.append(int(part))
for f in fl:
    path = OUT.replace('####', '%04d' % f)
    if os.path.exists(path): continue
    t = (f - 1) / FPS
    gi, mi = face_state(t)
    node.image = bpy.data.images.load(os.path.join(TEX, 'rei_face_g%02d_m%d.png' % (gi, mi)), check_existing=True)
    sc.frame_set(f)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
