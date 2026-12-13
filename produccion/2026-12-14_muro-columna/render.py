"""Render del video 'Primero el muro, después la columna' (1080x1920, 30 fps).
Uso: python3 render.py | ffmpeg -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - ...
     python3 render.py --still SEG salida.png   (frame de prueba)
"""
import sys, math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
DUR = 41.0

# Identidad visual Linpac (provisional hasta recibir el manual de marca)
NAVY = (15, 42, 68)
AMBER = (242, 169, 0)
CREAM = (247, 243, 236)
SKY_T = (226, 238, 246)
WHITE = (255, 255, 255)
SOIL = (139, 99, 66)
SOIL_D = (110, 76, 50)
TRENCH = (70, 48, 32)
CONC = (168, 170, 172)
CONC_D = (140, 142, 145)
BRICK = (196, 98, 60)
BRICK_D = (165, 78, 46)
MORTAR = (214, 200, 182)
STEEL = (60, 64, 70)
WOOD = (196, 150, 92)
BLUE = (70, 140, 210)

_orig_rect = ImageDraw.ImageDraw.rectangle
def _safe_rect(self, xy, *a, **k):
    x1, y1, x2, y2 = xy
    if x2 < x1 or y2 < y1:
        return  # forma aún sin altura/ancho: no se dibuja
    return _orig_rect(self, xy, *a, **k)
ImageDraw.ImageDraw.rectangle = _safe_rect

F = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(size, w="Black"):
    k = (size, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(F + f"InterDisplay-{w}.otf", size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

def ease_io(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def prog(t, a, b):
    return clamp((t - a) / (b - a))

def lerp(a, b, k):
    return a + (b - a) * k

def lerpc(c1, c2, k):
    return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))

# ---------------------------------------------------------------- texto
def text_block(img, lines, cx, y, t_in, t, size=86, color=NAVY, hl=AMBER, w="Black",
               gap=1.12, stagger=0.12, t_out=None):
    """lines: lista de listas de (texto, resaltado_bool). Aparición palabra a palabra."""
    d = ImageDraw.Draw(img)
    f = font(size, w)
    yy = y
    idx = 0
    out_k = 1.0
    if t_out is not None:
        out_k = 1 - ease(prog(t, t_out, t_out + 0.25))
    for line in lines:
        words = []
        for seg, is_hl in line:
            for wd in seg.split(" "):
                if wd:
                    words.append((wd, is_hl))
        sp = d.textlength(" ", font=f)
        widths = [d.textlength(wd, font=f) for wd, _ in words]
        total = sum(widths) + sp * (len(words) - 1)
        x = cx - total / 2
        for (wd, is_hl), ww in zip(words, widths):
            k = ease(prog(t, t_in + idx * stagger, t_in + idx * stagger + 0.35)) * out_k
            if k > 0:
                dy = (1 - k) * 40
                col = hl if is_hl else color
                if is_hl:
                    # subrayado tipo marcador
                    pad = 8
                    hx1 = x - pad
                    hx2 = x - pad + (ww + 2 * pad) * ease(prog(t, t_in + idx * stagger + 0.2, t_in + idx * stagger + 0.55))
                    hy1 = yy + size * 0.62 + dy
                    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
                    ImageDraw.Draw(lay).rounded_rectangle([hx1, hy1, max(hx1 + 1, hx2), hy1 + size * 0.36], 8,
                                                          fill=(*AMBER, int(110 * k)))
                    img.alpha_composite(lay)
                    col = NAVY if color == NAVY else WHITE
                lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(lay).text((x, yy + dy), wd, font=f, fill=(*col, int(255 * k)))
                img.alpha_composite(lay)
            x += ww + sp
            idx += 1
        yy += size * gap
    return yy

def pill(img, cx, cy, txt, t_in, t, size=38, bg=AMBER, fg=NAVY, t_out=None):
    k = back(prog(t, t_in, t_in + 0.4))
    if t_out is not None:
        k *= 1 - ease(prog(t, t_out, t_out + 0.25))
    if k <= 0:
        return
    d = ImageDraw.Draw(img)
    f = font(size, "ExtraBold")
    tw = d.textlength(txt, font=f)
    wpx, hpx = (tw + 60) * k, (size + 34) * k
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([cx - wpx / 2, cy - hpx / 2, cx + wpx / 2, cy + hpx / 2], int(hpx / 2), fill=(*bg, 255))
    if k > 0.6:
        ld.text((cx - tw / 2, cy - size * 0.62), txt, font=f, fill=(*fg, int(255 * clamp((k - 0.6) / 0.4))))
    img.alpha_composite(lay)

# ---------------------------------------------------------------- logo
def logo(img, x, y, s=1.0, dark=True, alpha=255):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = NAVY if dark else WHITE
    # icono: techo a dos aguas + puerta
    w = 64 * s
    d.line([(x, y + 34 * s), (x + w / 2, y + 4 * s), (x + w, y + 34 * s)], fill=(*AMBER, alpha), width=int(9 * s), joint="curve")
    d.rectangle([x + 14 * s, y + 34 * s, x + w - 14 * s, y + 66 * s], outline=(*col, alpha), width=int(7 * s))
    d.rectangle([x + w / 2 - 7 * s, y + 46 * s, x + w / 2 + 7 * s, y + 66 * s], fill=(*col, alpha))
    d.text((x + w + 18 * s, y + 6 * s), "LINPAC", font=font(int(54 * s), "Black"), fill=(*col, alpha))
    img.alpha_composite(lay)

# ---------------------------------------------------------------- fondo
def background(img, warm=0.0):
    d = ImageDraw.Draw(img)
    top = lerpc(SKY_T, (255, 214, 170), warm)
    bot = lerpc(CREAM, (255, 236, 210), warm)
    for yy in range(0, 1320, 8):
        d.rectangle([0, yy, W, yy + 8], fill=lerpc(top, bot, yy / 1320))

def ground(img, dug=0.0, grass=0.0, y0=1320):
    d = ImageDraw.Draw(img)
    d.rectangle([0, y0, W, 1500], fill=SOIL)
    for i in range(0, W, 46):
        d.ellipse([i + 10, y0 + 40 + (i * 37) % 120, i + 18, y0 + 48 + (i * 37) % 120], fill=SOIL_D)
    d.rectangle([0, 1500, W, H], fill=CREAM)
    if grass > 0:
        d.rectangle([0, y0 - int(14 * grass), W, y0 + 6], fill=(98, 160, 84))

# ---------------------------------------------------------------- escena cerca: muro + columna
def closeup(img, t, brick_k, conc_k, show_cage=1.0):
    d = ImageDraw.Draw(img)
    gy = 1380
    d.rectangle([0, gy, W, 1500], fill=CONC)  # sobrecimiento
    d.rectangle([0, 1500, W, H], fill=CREAM)
    cx1, cx2 = 260, 400
    top = 830
    # columna: concreto subiendo (detrás de ladrillos dentados)
    if conc_k > 0:
        cy = gy - (gy - top) * conc_k
        d.rectangle([cx1, cy, cx2, gy], fill=CONC_D)
        d.rectangle([cx1, cy, cx2, cy + 10], fill=(185, 187, 190))
    # ladrillos
    bw, bh = 130, 52
    rows = int((gy - top) / bh)
    total = rows * 4
    shown = brick_k * total
    n = 0
    for r in range(rows):
        y2 = gy - r * bh
        y1 = y2 - bh + 8
        start = cx2 - 45 if r % 2 == 0 else cx2 + 5  # endentado: hiladas alternas entran en la columna
        x = start
        for c in range(5):
            if n < shown:
                kk = clamp(shown - n)
                drop = (1 - ease(kk)) * 60
                x1 = x
                x2 = min(x + bw - 8, W + 40)
                d.rectangle([x1, y1 - drop, x2, y2 - drop], fill=BRICK if (r + c) % 3 else BRICK_D)
                d.rectangle([x1, y2 - drop - 6, x2, y2 - drop], fill=BRICK_D)
            n += 1 if c < 4 else 0
            x += bw
        # mortero horizontal
    # armadura de la columna
    if show_cage > 0:
        for bx in (cx1 + 22, cx2 - 22):
            d.rectangle([bx - 5, top - 70, bx + 5, gy], fill=STEEL)
        for yy in range(int(top - 40), gy, 55):
            d.rectangle([cx1 + 14, yy, cx2 - 14, yy + 6], outline=None, fill=STEEL if conc_k * (gy - top) < gy - yy else (120, 122, 126))
    if conc_k > 0:
        cy = gy - (gy - top) * conc_k
        # el concreto cubre el acero (recubrimiento) pero deja ver los dientes delante
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).rectangle([cx1, cy, cx2 - 46, gy], fill=(*CONC_D, 235))
        img.alpha_composite(lay)
        d = ImageDraw.Draw(img)
        # re-dibujar dientes por encima
        for r in range(rows):
            y2 = gy - r * bh
            y1 = y2 - bh + 8
            if r % 2 == 0 and y1 > cy - bh:
                d.rectangle([cx2 - 45, y1, cx2, y2], fill=BRICK)
        d.rectangle([cx1, cy, cx2 - 46, cy + 8], fill=(190, 192, 195))
    # etiquetas
    return d

# ---------------------------------------------------------------- escena casa
COLS = [(160, 215), (512, 567), (865, 920)]
GY = 1320
SOB = 1280
TOPW = 905
DOOR = (285, 1090, 385, SOB)
WIN = (640, 1000, 790, 1120)

def in_open(x1, y1, x2, y2):
    for ox1, oy1, ox2, oy2 in (DOOR, WIN):
        if x1 < ox2 and x2 > ox1 and y1 < oy2 and y2 > oy1:
            return True
    return False

def house(img, s, t):
    """s: dict con avances 0..1 de cada fase."""
    d = ImageDraw.Draw(img)
    ground(img, grass=s.get("acab", 0))
    d = ImageDraw.Draw(img)
    # 1 plano: contorno azul punteado
    pk = s.get("plano", 0)
    if pk > 0 and s.get("acab", 0) < 1:
        alpha = int(255 * pk * (1 - s.get("muros", 0)))
        if alpha > 0:
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            pts = [(150, GY), (150, 845), (930, 845), (930, GY)]
            per = 0
            segs = list(zip(pts[:-1], pts[1:]))
            totlen = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in segs)
            drawn = totlen * ease(pk)
            for a, b in segs:
                L = abs(b[0] - a[0]) + abs(b[1] - a[1])
                k = clamp((drawn - per) / L)
                if k > 0:
                    e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
                    # punteado
                    n = int(L * k / 24)
                    for i in range(n + 1):
                        q0 = i * 24 / L
                        q1 = min(k, (i * 24 + 14) / L)
                        if q1 > q0:
                            ld.line([(a[0] + (b[0] - a[0]) * q0, a[1] + (b[1] - a[1]) * q0),
                                     (a[0] + (b[0] - a[0]) * q1, a[1] + (b[1] - a[1]) * q1)], fill=(*BLUE, alpha), width=6)
                per += L
            for ox1, oy1, ox2, oy2 in (DOOR, WIN):
                if pk > 0.7:
                    ld.rectangle([ox1, oy1, ox2, oy2], outline=(*BLUE, int(alpha * (pk - 0.7) / 0.3)), width=4)
            img.alpha_composite(lay)
            d = ImageDraw.Draw(img)
    # 2 trazo y excavación
    ek = s.get("exc", 0)
    if ek > 0:
        # estacas y cordel
        for x in (140, 940):
            d.rectangle([x - 6, GY - 70, x + 6, GY + 10], fill=WOOD)
        if s.get("muros", 0) < 0.3:
            d.line([(140, GY - 60), (140 + 800 * ease(ek * 1.5), GY - 60)], fill=(230, 60, 60), width=3)
        dep = 130 * ease(prog(ek, 0.3, 1))
        if dep > 0:
            d.rectangle([150, GY, 930, GY + dep], fill=TRENCH)
    # 3 cimientos + sobrecimiento + arranques
    ck = s.get("cim", 0)
    if ck > 0:
        fill = 130 * ease(prog(ck, 0, 0.5))
        d.rectangle([150, GY + 130 - fill, 930, GY + 130], fill=CONC)
        for i in range(160, 930, 38):
            yy = GY + 130 - ((i * 53) % 110) - 12
            if yy > GY + 130 - fill:
                d.ellipse([i, yy, i + 18, yy + 14], fill=CONC_D)
        sk = ease(prog(ck, 0.5, 1))
        if sk > 0:
            d.rectangle([150, GY - (GY - SOB) * sk, 930, GY], fill=(180, 182, 184))
    # armaduras de columnas
    cage = ease(prog(ck, 0.3, 0.9)) if ck > 0 else 0
    colk = s.get("col", 0)
    if cage > 0:
        top_cage = GY - (GY - (TOPW - 50)) * cage
        for x1, x2 in COLS:
            for bx in (x1 + 12, x2 - 12):
                d.rectangle([bx - 3, top_cage, bx + 3, GY + 120], fill=STEEL)
            for yy in range(int(top_cage) + 10, GY, 42):
                d.rectangle([x1 + 6, yy, x2 - 6, yy + 4], fill=STEEL)
    # 4 muros de ladrillo (hilada por hilada, con endentado)
    mk = s.get("muros", 0)
    if mk > 0:
        bh = 30
        rows = int((SOB - TOPW) / bh)
        shown_rows = mk * rows
        for r in range(rows):
            rk = clamp(shown_rows - r)
            if rk <= 0:
                break
            y2 = SOB - r * bh
            y1 = y2 - bh + 5
            drop = (1 - ease(rk)) * 30
            for (a1, a2), (b1, b2) in zip(COLS[:-1], COLS[1:]):
                xs = a2 - (12 if r % 2 == 0 else -2)
                xe = b1 + (12 if r % 2 == 0 else -2)
                bw = 70
                x = xs + (0 if r % 2 == 0 else -35)
                while x < xe:
                    bx1, bx2 = max(x, xs), min(x + bw - 5, xe)
                    if bx2 > bx1 and not in_open(bx1, y1, bx2, y2):
                        c = BRICK if int(x / bw + r) % 3 else BRICK_D
                        d.rectangle([bx1, y1 - drop, bx2, y2 - drop], fill=c)
                    x += bw
    # 5 columnas: encofrado + llenado
    if colk > 0:
        fk = ease(prog(colk, 0.15, 1))
        for x1, x2 in COLS:
            ytop = GY - (GY - TOPW) * fk
            d.rectangle([x1, ytop, x2, SOB], fill=CONC_D)
            if colk < 0.95:
                d.rectangle([x1 - 8, TOPW, x1, SOB], fill=WOOD)
                d.rectangle([x2, TOPW, x2 + 8, SOB], fill=WOOD)
    # 6 vigas + losa aligerada
    lk = s.get("losa", 0)
    if lk > 0:
        vk = ease(prog(lk, 0, 0.45))
        d.rectangle([160, TOPW - 40, 160 + (760 * vk), TOPW], fill=CONC)
        sk2 = ease(prog(lk, 0.45, 1))
        if sk2 > 0:
            d.rectangle([130, TOPW - 40 - 30 * sk2, 950, TOPW - 40], fill=(150, 152, 155))
            # ladrillos de techo (aligerado) visibles en corte
            if s.get("acab", 0) < 0.5:
                for x in range(150, 930, 60):
                    d.rectangle([x, TOPW - 64, x + 40, TOPW - 44], fill=BRICK_D)
    # 7 instalaciones + acabados
    ak = s.get("acab", 0)
    if ak > 0:
        # instalaciones (tubería) brevemente
        ik = prog(ak, 0, 0.3)
        if ak < 0.45:
            d.line([(450, SOB), (450, 960), (700, 960)], fill=(240, 120, 40), width=8)
            d.line([(820, SOB), (820, 1150)], fill=(230, 230, 230), width=12)
        wk = ease(prog(ak, 0.3, 0.85))
        if wk > 0:
            xw = 150 + 790 * wk
            # tarrajeo + pintura
            d.rectangle([150, TOPW - 70, xw, SOB], fill=(250, 245, 235))
            d.rectangle([150, SOB, xw, GY], fill=(120, 124, 130))
            d.rectangle([130, TOPW - 74, min(950, xw + 20), TOPW - 40], fill=NAVY)
            d.rectangle([150, TOPW - 40, xw, TOPW - 30], fill=(225, 220, 210))
            # detalle de listones de madera en el muro derecho
            for x in range(590, 860, 16):
                if x < xw:
                    d.rectangle([x, 1150, x + 9, SOB - 10], fill=WOOD)
        dk = ease(prog(ak, 0.6, 1))
        if dk > 0:
            ox1, oy1, ox2, oy2 = DOOR
            d.rectangle([ox1, oy1, ox2, oy2], fill=(120, 80, 45))
            d.rectangle([ox2 - 22, oy1 + 90, ox2 - 14, oy1 + 120], fill=AMBER)
            wx1, wy1, wx2, wy2 = WIN
            d.rectangle([wx1 - 8, wy1 - 8, wx2 + 8, wy2 + 8], fill=NAVY)
            d.rectangle([wx1, wy1, wx2, wy2], fill=lerpc((170, 210, 235), (255, 210, 120), s.get("warm", 0)))
            d.line([((wx1 + wx2) / 2, wy1), ((wx1 + wx2) / 2, wy2)], fill=NAVY, width=6)
            # lámpara y plantas
            d.rectangle([420, 1060, 436, 1090], fill=NAVY)
            if s.get("warm", 0) > 0:
                lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(lay).ellipse([388, 1050, 468, 1130], fill=(255, 200, 90, int(90 * s["warm"])))
                img.alpha_composite(lay)
                d = ImageDraw.Draw(img)
            for px in (110, 960):
                d.rectangle([px - 18, GY - 60, px + 18, GY], fill=(90, 90, 95))
                d.ellipse([px - 50, GY - 170, px + 50, GY - 50], fill=(80, 150, 80))
                d.ellipse([px - 30, GY - 210, px + 35, GY - 120], fill=(100, 170, 95))

def stepper(img, cur, t_rel):
    d = ImageDraw.Draw(img)
    n = 7
    x0, x1, y = 170, 910, 1560
    d.rounded_rectangle([x0, y - 5, x1, y + 5], 5, fill=(220, 214, 204))
    k = (cur + ease(clamp(t_rel / 0.5))) / n
    d.rounded_rectangle([x0, y - 5, x0 + (x1 - x0) * min(1, k), y + 5], 5, fill=AMBER)
    for i in range(n):
        cx = x0 + (x1 - x0) * i / (n - 1)
        done = i <= cur
        r = 22 if i == cur else 16
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=AMBER if done else (220, 214, 204))
        f = font(22 if i == cur else 18, "ExtraBold")
        tx = str(i + 1)
        tw = d.textlength(tx, font=f)
        d.text((cx - tw / 2, y - (14 if i == cur else 11)), tx, font=f, fill=NAVY if done else WHITE)

STEPS = [
    ("Planos y licencia", "Todo empieza en el papel: diseño y permisos.", "plano"),
    ("Trazo y excavación", "Marcamos el terreno y abrimos las zanjas.", "exc"),
    ("Cimientos", "Cimiento y sobrecimiento: la base de todo.", "cim"),
    ("Muros", "Ladrillo por ladrillo, dejando el endentado.", "muros"),
    ("Columnas", "Se llenan después del muro, y quedan unidos.", "col"),
    ("Vigas y losa aligerada", "El techo que amarra toda la estructura.", "losa"),
    ("Instalaciones y acabados", "Tarrajeo, pintura, puertas y ventanas.", "acab"),
]
ORDER = [k for _, _, k in STEPS]
S0, SD = 12.5, 2.7

def frame(t):
    img = Image.new("RGBA", (W, H), (*CREAM, 255))
    warm = ease(prog(t, 31.5, 33.5))
    background(img, warm)

    if t < 11.0:
        # ---------------- HOOK + RESPUESTA (primer plano)
        brick_k = ease_io(prog(t, 4.2, 7.6))
        conc_k = ease_io(prog(t, 7.8, 10.0))
        closeup(img, t, brick_k, conc_k)
        d = ImageDraw.Draw(img)
        if t < 4.0:
            text_block(img, [[("¿Qué va primero:", False)]], W / 2, 270, 0.1, t, size=92, t_out=3.75)
            text_block(img, [[("la", False), ("COLUMNA", True)], [("o el", False), ("MURO?", True)]], W / 2, 390, 0.7, t, size=100, t_out=3.75)
            pill(img, W / 2, 700, "Casi todos responden mal", 1.9, t, size=36, t_out=3.75)
            # signo de pregunta animado sobre el muro
            k = back(prog(t, 1.2, 1.6))
            if k > 0:
                f = font(max(4, int(220 * k)), "Black")
                d.text((640 - 60 * k, 960 - 60 * k), "?", font=f, fill=AMBER)
        elif t < 7.6:
            text_block(img, [[("Primero se levanta el", False)], [("MURO", True)]], W / 2, 300, 4.1, t, size=96, t_out=7.4)
            pill(img, W / 2, 600, "dejando el borde dentado", 5.0, t, size=36, t_out=7.4)
        else:
            text_block(img, [[("y después se llena la", False)], [("COLUMNA", True)]], W / 2, 300, 7.7, t, size=96, t_out=10.6)
            pill(img, W / 2, 600, "el concreto rellena los dientes", 8.6, t, size=36, t_out=10.6)
            pill(img, W / 2, 680, "y muro y columna quedan unidos", 9.0, t, size=36, bg=NAVY, fg=WHITE, t_out=10.6)
        # etiquetas técnicas
        if 4.5 < t < 10.6:
            f = font(30, "Bold")
            d.text((430, 1410), "sobrecimiento", font=f, fill=NAVY)
        # zoom-out de transición
        if t > 10.3:
            k = ease(prog(t, 10.3, 11.0))
            lay = Image.new("RGBA", img.size, (*CREAM, int(255 * k)))
            img.alpha_composite(lay)
    else:
        # ---------------- PASO A PASO
        s = {}
        for i, key in enumerate(ORDER):
            st = S0 + i * SD
            s[key] = ease_io(prog(t, st + 0.15, st + SD - 0.2))
        if t > S0 + 7 * SD:
            for key in ORDER:
                s[key] = 1.0
        s["warm"] = warm
        house(img, s, t)
        d = ImageDraw.Draw(img)
        if t < S0:
            text_block(img, [[("Así se construye una casa", False)], [("bien hecha,", False), ("paso a paso", True)]],
                       W / 2, 330, 11.0, t, size=78, stagger=0.08, t_out=12.3)
        elif t < S0 + 7 * SD:
            i = int((t - S0) // SD)
            st = S0 + i * SD
            title, sub, _ = STEPS[i]
            f = font(36, "ExtraBold")
            lab = f"PASO {i + 1} DE 7"
            k = ease(prog(t, st, st + 0.3)) * (1 - ease(prog(t, st + SD - 0.2, st + SD)))
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            tw = ld.textlength(lab, font=f)
            ld.text((W / 2 - tw / 2, 320), lab, font=f, fill=(*AMBER, int(255 * k)))
            img.alpha_composite(lay)
            text_block(img, [[(title, False)]], W / 2, 380, st + 0.05, t, size=80 if len(title) < 20 else 68,
                       stagger=0.06, t_out=st + SD - 0.2)
            text_block(img, [[(sub, False)]], W / 2, 500, st + 0.35, t, size=40, w="SemiBold", stagger=0.03,
                       color=(70, 84, 100), t_out=st + SD - 0.2)
            stepper(img, i, t - st)
        elif t < 36.0:
            text_block(img, [[("De los cimientos", False)], [("a los", False), ("acabados", True)]], W / 2, 290, 31.6, t, size=88)
            text_block(img, [[("cuidamos cada etapa de tu casa.", False)]], W / 2, 520, 32.6, t, size=44, w="SemiBold", color=(70, 84, 100))
            stepper(img, 6, 1)
        if t > 35.6:
            k = ease(prog(t, 35.6, 36.2))
            lay = Image.new("RGBA", img.size, (*NAVY, int(255 * k)))
            img.alpha_composite(lay)
        if t >= 36.0:
            # ---------------- CIERRE / CTA
            k = ease(prog(t, 36.0, 36.6))
            logo(img, W / 2 - 200, 520 - 30 * (1 - k), 1.6, dark=False, alpha=int(255 * k))
            d = ImageDraw.Draw(img)
            f = font(34, "SemiBold")
            tag = "Construcción · Diseño · Inmobiliaria"
            tw = d.textlength(tag, font=f)
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).text((W / 2 - tw / 2, 660), tag, font=f, fill=(220, 228, 236, int(255 * k)))
            img.alpha_composite(lay)
            text_block(img, [[("¿Te gustaría tener", False)], [("una casa así?", False)]], W / 2, 820, 36.5, t,
                       size=86, color=WHITE, stagger=0.08)
            pill(img, W / 2, 1110, "WhatsApp  952 524 400", 37.4, t, size=44, bg=(37, 211, 102), fg=WHITE)
            pill(img, W / 2, 1220, "Jaén · Perú", 37.8, t, size=34, bg=AMBER, fg=NAVY)
            text_block(img, [[("Síguenos para ver más obras", False)]], W / 2, 1320, 38.3, t, size=38, w="SemiBold",
                       color=(220, 228, 236), stagger=0.05)

    # marca de agua (fuera del cierre)
    if t < 35.8:
        logo(img, 60, 120, 0.62, dark=True, alpha=230)
    # fade in inicial
    if t < 0.25:
        lay = Image.new("RGBA", img.size, (*CREAM, int(255 * (1 - t / 0.25))))
        img.alpha_composite(lay)
    return img.convert("RGB")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--still":
        frame(float(sys.argv[2])).save(sys.argv[3])
    else:
        n = int(DUR * FPS)
        out = sys.stdout.buffer
        for i in range(n):
            out.write(frame(i / FPS).tobytes())
