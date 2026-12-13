# -*- coding: utf-8 -*-
"""24 个版式原型。全部由《管理学基础》第四轮最终版反向提取，
参数化后支持 3—8 个条目，不把任何一页写死成 27 页中的某页。

每个函数签名：fn(page, theme, ctx) -> body DSL 字符串
page["data"] 为该版式的内容数据结构，见 references/layout-catalog.md
"""
import os

from dsl import (W, H, MX, CW, NAV_H, TITLE_Y, SUB_Y, BODY_Y, BODY_B, FOOT_LINE,
                 FS_TITLE, FS_SUB, FS_CARD, FS_BODY, FS_SMALL, FS_NOTE, FS_FOOT,
                 NL, esc, lines, grad, Box, T, TC, Img, Svg, panel, page,
                 line_count)


# ------------------------------------------------------------------ 通用构件

def card(x, y, w, h, bg, inner, pad_l=20, pad_t=14, radius=8, extra="", border=None):
    st = ("background: '%s', borderRadius: %d, paddingLeft: %d, paddingTop: %d, "
          "flexDirection: 'column'" % (bg, radius, pad_l, pad_t))
    if border:
        st += ", borderWidth: 1, borderColor: '%s'" % border
    if extra:
        st += ", " + extra
    return ('<Box style={{ position: \'absolute\', left: %d, top: %d, width: %d, height: %d, %s }}>%s</Box>'
            % (x, y, w, h, st, inner))


def band(x, y, w, h, bg, text, size=FS_BODY, color="#17324D", bold=False, pad_l=24, radius=8):
    return card(x, y, w, h, bg,
                TC(w - pad_l - 8, text, size, color, bold=bold, lh=1.35),
                pad_l=pad_l, pad_t=max(8, int((h - size * 1.4) / 2)), radius=radius,
                extra="justifyContent: 'center'")


def kicker(x, y, text, th, w=600, color=None, size=FS_SMALL):
    return T(x, y, w, text, size, color or th.secondary, bold=False)


def label_row(x, y, w, text, th, size=FS_SMALL):
    return T(x, y, w, text, size, th.muted)


def arrow(x, y, th, ch="→", size=30, w=40):
    return T(x, y, w, ch, size, th.secondary, align="center")


def _n(d, k, default=None):
    v = d.get(k, default)
    return v


def _fit_text(s, width, size, max_lines):
    """按宽度截断到 max_lines 行，超出加省略号（防止动态数据把版式顶穿）。"""
    from dsl import text_width
    out, cur = [], ""
    for ch in str(s):
        if text_width(cur + ch, size) > width * 0.98:
            out.append(cur)
            cur = ch
            if len(out) >= max_lines:
                break
        else:
            cur += ch
    if len(out) < max_lines and cur:
        out.append(cur)
    if len(out) >= max_lines:
        last = out[-1]
        while text_width(last + "…", size) > width and len(last) > 1:
            last = last[:-1]
        out[-1] = last.rstrip("，。、；") + "…"
    return out[:max_lines]


# ------------------------------------------------------------------ 1 封面

# 封面固定使用学校实景图 + 深色渐变叠层，不读取教材封面、不随课程更换。
SCHOOL_COVER = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "references", "assets",
    "school-cover.jpg")).replace("\\", "/")


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgba(h, a):
    r, g, b = _rgb(h)
    return "rgba(%d,%d,%d,%.2f)" % (r, g, b, a)


def _ink(h, t=0.62):
    """把主题深色压向近黑的墨蓝：保留一点课程色相，但保证照片上的白字对比。"""
    r, g, b = _rgb(h)
    k = (6, 17, 29)
    return "#%02X%02X%02X" % tuple(int(round(c * (1 - t) + k[i] * t))
                                   for i, c in enumerate((r, g, b)))


def L_cover(p, th, ctx):
    d = p.get("data", {})
    c = ctx["course"]
    a = ctx.get("assets", {})
    out = []
    ink = _ink(th.cover_bg)
    if os.path.exists(SCHOOL_COVER):
        out.append(Img(SCHOOL_COVER, 0, 0, W, H, fit="cover"))
        # 上深下透的整幅压暗，保证白色主标题稳定可读
        out.append(Box(0, 0, W, H, "backgroundImage: '%s'" % grad(
            168, _rgba(ink, 0.88), _rgba(ink, 0.66), _rgba(ink, 0.44), _rgba(ink, 0.34))))
        # 左侧加一道渐变，文字区更沉，右侧留出照片细节
        out.append(Box(0, 0, 760, H, "backgroundImage: '%s'" % grad(
            90, _rgba(ink, 0.78), _rgba(ink, 0.40), _rgba(ink, 0))))
        # 底部压暗，承托课程信息与汇报人
        out.append(Box(0, 452, W, 268, "backgroundImage: '%s'" % grad(
            0, _rgba(ink, 0.95), _rgba(ink, 0.62), _rgba(ink, 0.04))))
    else:
        out.append(Box(0, 0, W, H, "backgroundImage: '%s'" % grad(135, th.cover_bg, th.primary_deep)))
        out.append(Svg(0, 0, W, H,
                       "<circle cx='1040' cy='210' r='330' fill='%s' opacity='0.10' />"
                       "<circle cx='1180' cy='600' r='240' fill='%s' opacity='0.12' />"
                       % (th.primary, th.secondary)))
    org = d.get("org") or c.get("org_lines") or []
    if org:
        out.append(T(76, 124, 640, org[0], 20, "#A9C6D3", ls=3))
    if len(org) > 1:
        out.append(T(76, 154, 640, org[1], 20, "#7FA6B7", ls=3))

    tl = d.get("title_lines") or ["《%s》" % c["name"], "课程说课"]
    size = 54 if len(tl) <= 2 else 48
    ty = 208 if len(tl) <= 2 else 196
    for i, line in enumerate(tl):
        out.append(T(76, ty + i * int(size * 1.28), 760, line, size, "#FFFFFF", bold=True, lh=1.2))
    ly = ty + len(tl) * int(size * 1.28) + 18
    out.append(Box(76, ly, 58, 3, "background: '%s'" % th.accent))
    tag = d.get("tagline") or c.get("tagline")
    if tag:
        out.append(T(76, ly + 26, 620, tag, 26, "#D5E5EC", lh=1.55))

    meta = d.get("meta") or []
    for i, m in enumerate(meta[:2]):
        out.append(T(76, 552 + i * 32, 740, m, 23, "#E4EEF2" if i == 0 else "#C3D7E0"))
    src = d.get("foot") or c.get("cover_foot")
    if src:
        out.append(T(76, 628, 780, src, 18, "#8FAFBD"))

    who = d.get("presenter") or c.get("presenter")
    if who:
        px = 900
        if a.get("portrait"):
            out.append(Img(a["portrait"], px, 556, 54, 54, radius=27,
                           border="1px solid rgba(255,255,255,0.55)"))
            tx = px + 68
        else:
            tx = px
        out.append(T(tx, 558, 300, "汇报人：%s" % who, 23, "#FFFFFF"))
        out.append(T(tx, 590, 300, d.get("date") or c.get("date", ""), 18, "#9FBBC8"))
    return "".join(out)


# ------------------------------------------------------------------ 2 目录

def L_agenda(p, th, ctx):
    d = p.get("data", {})
    c = ctx["course"]
    chs = ctx.get("chapter_meta") or []
    out = []
    out.append(Box(MX, 186, 300, 440, "background: '%s', borderRadius: 10" % th.grad_deep(160)))
    out.append(T(MX + 30, 220, 240, "说课目录", 40, "#FFFFFF", bold=True, ls=2))
    out.append(T(MX + 30, 274, 250, d.get("hint", "五个部分 · 约 18 分钟"), 20, "#A9C6D3", ls=1))
    out.append(Box(MX + 30, 306, 46, 3, "background: '%s'" % th.accent))
    out.append(T(MX + 30, 326, 250, "《%s》" % c["name"], 24, "#FFFFFF"))
    out.append(T(MX + 30, 362, 254, c.get("type_line", ""), 20, "#C3D7E0"))
    hl = c.get("hours_line", "")
    if "（" in hl:
        a, b = hl.split("（", 1)
        out.append(T(MX + 30, 392, 254, a, 20, "#C3D7E0"))
        out.append(T(MX + 30, 420, 254, "（" + b, 20, "#C3D7E0"))
    else:
        out.append(T(MX + 30, 392, 254, hl, 20, "#C3D7E0"))
    out.append(T(MX + 30, 462, 254, d.get("audience", ""), 20, "#8FB3C2", lh=1.6))
    n = len(chs) or 5
    gap = 12
    h = int((468 - gap * (n - 1)) / n)
    for i, ch in enumerate(chs):
        y = 186 + i * (h + gap)
        bg = th.neutral if i % 2 == 0 else th.tint2
        out.append(Box(385, y, 842, h, "background: '%s', borderRadius: 8" % bg))
        out.append(Box(385, y, 4, h, "background: '%s', borderRadius: 2" % ch["color"]))
        out.append(T(390, y + int(h * 0.22), 74, ch["no"], 34, ch["color"], bold=True, align="center"))
        out.append(T(478, y + int(h * 0.16), 520, ch["title"], 28, th.primary_deep, bold=True))
        out.append(T(478, y + int(h * 0.16) + 40, 520, ch.get("summary", ""), 20, th.muted))
        out.append(T(1000, y + int(h * 0.28), 210, ch.get("range", ""), 20, th.muted, align="right"))
    return "".join(out)


# ------------------------------------------------------------------ 3 岗位阶梯

def L_ladder(p, th, ctx):
    d = p.get("data", {})
    out = []
    if d.get("kicker"):
        out.append(kicker(MX, 184, d["kicker"], th, 620, th.secondary))
    levels = d.get("levels", [])[:3]
    offsets = [127, 90, 53]
    tones = [("bg_deep", "#FFFFFF", "#BFDBFE"), ("bg_mid", th.primary_deep, th.primary),
             ("bg_soft", th.primary_deep, th.primary)]
    for i, lv in enumerate(levels):
        y = 216 + i * 114
        if i == 0:
            bg, tcol, mcol = th.grad_deep(100), "#FFFFFF", "#C7DBF5"
        elif i == 1:
            bg, tcol, mcol = th.tint, th.primary_deep, th.primary
        else:
            bg, tcol, mcol = th.grad_tint(), th.primary_deep, th.primary
        out.append(card(offsets[i], y, 560, 104, bg,
                        TC(500, lv.get("label", ""), 20, mcol)
                        + TC(500, lv.get("value", ""), 27, tcol, bold=True, mt=6),
                        pad_l=24, pad_t=14))
    caps = d.get("capabilities", [])[:3]
    heights = [96, 96, 116]
    for i, cp in enumerate(caps):
        y = 216 + sum(heights[:i]) + 12 * i
        hot = cp.get("highlight")
        bg = th.grad_brand(120) if hot else (th.neutral if i == 0 else th.tint2)
        tcol = "#FFFFFF" if hot else (th.muted if i == 0 else th.secondary)
        bcol = "#E0F2FE" if hot else th.muted
        name_col = "#FFFFFF" if hot else th.primary_deep
        inner = (TC(460, cp.get("name", ""), 22, name_col, bold=True)
                 + TC(460, cp.get("items", ""), 20, bcol, mt=8))
        if cp.get("note"):
            inner += TC(460, cp["note"], 20, "#CCFBF1" if hot else th.accent, mt=6)
        out.append(card(720, y, 507, heights[i], bg, inner, pad_l=20, pad_t=12))
    if d.get("note"):
        out.append(T(MX, 580, CW, d["note"], FS_BODY, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 4 任务网格

def L_task_grid(p, th, ctx):
    d = p.get("data", {})
    tasks = d.get("tasks", [])
    dirs = d.get("directions", [])[:3]
    out = []
    if d.get("kicker"):
        out.append(kicker(MX, 184, d["kicker"], th, 240, th.muted, FS_SMALL))
    n = max(1, len(tasks))
    rows = min(3, max(1, len(dirs)))
    cols = max(1, int((n + rows - 1) // rows))
    area_x, area_w = 280, 596
    cw = int((area_w - (cols - 1) * 8) / cols)
    size = 20 if cols >= 6 else 22
    for idx, t in enumerate(tasks):
        r, c = idx // cols, idx % cols
        x = area_x + c * (cw + 8)
        y = 220 + r * 80
        hot = t.get("hot")
        bg = th.grad_deep(135) if hot else th.neutral
        col = "#FFFFFF" if hot else th.muted
        out.append(card(x, y, cw, 56, bg,
                        TC(cw - 8, str(t.get("no", idx + 1)), size, col,
                          bold=bool(hot), align="center"),
                        pad_l=0, pad_t=17, radius=6, extra="alignItems: 'center'"))
    for i, dn in enumerate(dirs):
        y = 220 + i * 80
        out.append(T(MX, y + 6, 210, dn.get("name", ""), 21, th.primary_deep, bold=True))
        out.append(T(MX, y + 32, 210, dn.get("range", ""), 20, th.muted))
    hb = d.get("hot_box") or {}
    inner = (TC(280, hb.get("title", ""), 22, th.primary, bold=True)
             + TC(280, hb.get("items", []), 21, th.text, mt=12, lh=1.55))
    if hb.get("foot"):
        inner += TC(280, hb["foot"], 20, th.secondary, mt=14)
    out.append(card(900, 216, 327, 300, th.grad_tint(180), inner, pad_l=22, pad_t=18, radius=10))
    if d.get("note"):
        out.append(T(MX, 528, CW, d["note"], FS_BODY, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 5 能力衔接桥

def L_bridge(p, th, ctx):
    d = p.get("data", {})
    out = []
    for i, lab in enumerate(d.get("column_labels", [])[:3]):
        x = [MX, 400, 860][i]
        out.append(T(x, 184, [300, 400, 367][i], lab, FS_SMALL, th.muted))

    ov = d.get("overview", {})
    out.append(Box(MX, 218, 300, 340, "background: '%s', borderRadius: 8" % th.neutral))
    out.append(T(MX + 13, 236, 280, ov.get("title", ""), 20, th.muted))
    hot = ov.get("hot", [])[:6]
    n = max(1, len(hot))
    bw = min(56, int((280 - (n - 1) * 8) / n))
    for i, hno in enumerate(hot):
        out.append(card(MX + 13 + i * (bw + 8), 268, bw, 50, th.grad_brand(135),
                        TC(bw - 6, str(hno), 20, "#FFFFFF", bold=True, align="center"),
                        pad_l=0, pad_t=14, radius=5, extra="alignItems: 'center'"))
    rest = ov.get("rest", "")
    if rest:
        out.append(T(MX + 13, 340, 272, rest, 20, th.muted, lh=1.75))

    zoom = d.get("zoom", [])[:5]
    nz = max(1, len(zoom))
    zh = int((340 - (nz - 1) * 10) / nz)
    for i, z in enumerate(zoom):
        y = 218 + i * (zh + 10)
        out.append(card(400, y, 400, zh, "#FFFFFF",
                        TC(360, z.get("title", ""), 21, th.primary_deep, bold=True)
                        + TC(360, z.get("meta", ""), 20, th.muted, mt=5),
                        pad_l=18, pad_t=10, radius=6, border=th.line))
    ax = 356
    out.append(arrow(ax, 360, th))
    out.append(arrow(812, 360, th))

    ab = d.get("abilities", {})
    inner = (TC(310, ab.get("label", ""), 20, "#CCFBF1")
             + TC(310, ab.get("items", []), 23, "#FFFFFF", bold=True, mt=10, lh=1.55))
    if ab.get("foot"):
        inner += TC(310, ab["foot"], 20, "#FFFFFF", mt=12)
    out.append(card(860, 218, 367, 356, th.grad_brand(170), inner, pad_l=24, pad_t=20, radius=10))
    if d.get("note"):
        out.append(T(MX, 586, CW, d["note"], FS_BODY, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 6 能力流程（多几何）

def _shape(kind, cx, cy, th):
    """六种不同几何节点，按顺序循环，避免六个相同矩形。"""
    light = th.tint
    light2 = th.tint2
    p, s = th.primary, th.secondary
    if kind == 0:
        return ("<circle cx='%d' cy='%d' r='56' fill='%s' stroke='%s' strokeWidth='3' />"
                % (cx, cy, light, p))
    if kind == 1:
        return ("<polygon points='%d,%d %d,%d %d,%d %d,%d' fill='%s' stroke='%s' strokeWidth='3' />"
                % (cx - 52, cy - 56, cx + 42, cy - 56, cx + 28, cy + 56, cx - 66, cy + 56, light, p))
    if kind == 2:
        x, y0, n, dw, dh = cx - 58, cy + 56, 4, 29, 28
        poly = [(x, y0)]
        for i in range(n):
            poly.append((x + (i + 1) * dw, y0 - i * dh))
            poly.append((x + (i + 1) * dw, y0 - (i + 1) * dh))
        poly.append((x + n * dw, y0))
        return ("<polygon points='%s' fill='%s' stroke='%s' strokeWidth='3' />"
                % (" ".join("%d,%d" % q for q in poly), light, p if p else s))
    if kind == 3:
        return ("<polygon points='%d,%d %d,%d %d,%d %d,%d' fill='%s' stroke='%s' strokeWidth='3' />"
                % (cx, cy - 58, cx + 74, cy, cx, cy + 58, cx - 74, cy,
                   light, p if kind == 3 else s))
    if kind == 4:
        return ("<rect x='%d' y='%d' width='86' height='100' rx='12' fill='%s' stroke='%s' strokeWidth='3' />"
                "<rect x='%d' y='%d' width='86' height='100' rx='12' fill='none' stroke='%s' strokeWidth='3' />"
                % (cx - 58, cy - 50, light2, s, cx - 20, cy - 30, s))
    return ("<circle cx='%d' cy='%d' r='52' fill='%s' stroke='%s' strokeWidth='4' strokeDasharray='140 60' />"
            "<polygon points='%d,%d %d,%d %d,%d' fill='%s' />"
            % (cx, cy, light2, s, cx - 3, cy - 60, cx + 17, cy - 46, cx - 7, cy - 40, s))


def L_ability_flow(p, th, ctx):
    d = p.get("data", {})
    stages = d.get("stages", [])[:8]
    n = max(1, len(stages))
    out = []
    x0, x1 = 130, 1150
    step = (x1 - x0) / float(max(n - 1, 1))
    cy = 120
    inner = ("<line x1='40' y1='%d' x2='1224' y2='%d' stroke='%s' strokeWidth='2' />"
             "<polygon points='1224,%d 1240,%d 1224,%d' fill='%s' />"
             % (cy, cy, th.line, cy - 8, cy, cy + 8, th.line))
    for i in range(n):
        inner += _shape(i % 6, int(x0 + i * step), cy, th)
    out.append(Svg(0, 180, W, 470, inner))
    # 编号落在各自几何体的视觉重心上（阶梯偏右下、叠框偏左上）
    _num_off = {0: (0, -16), 1: (0, -16), 2: (18, 14), 3: (0, -16), 4: (-14, -16), 5: (0, -16)}
    for i, st in enumerate(stages):
        cx = int(x0 + i * step)
        dx, dy = _num_off[i % 6]
        out.append(T(cx - 20 + dx, 286 + dy, 40, str(i + 1), 26, th.primary, bold=True, align="center"))
        nm = st.get("name", "")
        out.append(T(cx - 95, 372, 190, nm, FS_CARD, th.primary_deep, bold=True, align="center"))
        ex = st.get("example", "")
        if ex:
            out.append(T(cx - 95, 414, 190, ex, FS_SMALL, th.muted, align="center", lh=1.4))
    y = 492
    if d.get("loop_note"):
        out.append(T(MX, y, CW, d["loop_note"], 21, th.secondary))
        y += 42
    if d.get("statement"):
        out.append(T(MX, y, CW, d["statement"], FS_BODY, th.text))
        y += 48
    if d.get("disclaimer"):
        out.append(T(MX, y, CW, d["disclaimer"], FS_NOTE, th.accent))
    return "".join(out)


# ------------------------------------------------------------------ 7 课程体系位置

def L_system_position(p, th, ctx):
    d = p.get("data", {})
    out = []
    if d.get("top"):
        out.append(band(MX, 186, CW, 58, th.neutral, d["top"], 23, th.primary_deep))
    left, center, right = d.get("left", {}), d.get("center", {}), d.get("right", {})
    out.append(card(MX, 274, 370, 150, th.neutral,
                    TC(330, left.get("title", ""), 24, th.primary_deep, bold=True)
                    + TC(330, left.get("items", ""), 20, th.muted, mt=10, lh=1.5),
                    pad_l=22, pad_t=16))
    out.append(card(443, 258, 394, 182, th.grad_deep(150),
                    TC(350, center.get("tag", ""), 20, "#C7DBF5")
                    + TC(350, center.get("title", ""), 27, "#FFFFFF", bold=True, mt=6)
                    + TC(350, center.get("items", ""), 20, "#DBEAFE", mt=10, lh=1.5),
                    pad_l=24, pad_t=18, radius=10))
    out.append(card(857, 274, 370, 150, th.tint2,
                    TC(330, right.get("title", ""), 24, th.primary_deep, bold=True)
                    + TC(330, right.get("items", ""), 20, th.muted, mt=10, lh=1.5),
                    pad_l=22, pad_t=16))
    inner = ("<line x1='238' y1='58' x2='238' y2='86' stroke='%s' strokeWidth='2' />"
             "<line x1='640' y1='58' x2='640' y2='70' stroke='%s' strokeWidth='2' />"
             "<line x1='1042' y1='58' x2='1042' y2='86' stroke='%s' strokeWidth='2' />"
             "<line x1='238' y1='238' x2='238' y2='252' stroke='%s' strokeWidth='2' />"
             "<line x1='1042' y1='238' x2='1042' y2='252' stroke='%s' strokeWidth='2' />"
             % ((th.line,) * 5))
    out.append(Svg(0, 186, W, 380, inner))
    if d.get("bottom"):
        out.append(band(MX, 448, CW, 62, th.grad_brand(90), d["bottom"], 23, "#FFFFFF", bold=True))
    y = 530
    for t in d.get("notes", [])[:2]:
        out.append(T(MX, y, CW, t, FS_BODY if y == 530 else FS_SMALL,
                     th.text if y == 530 else th.muted, lh=1.55))
        y += 46 if y == 530 else 34
    return "".join(out)


# ------------------------------------------------------------------ 8 课程事实

def L_course_facts(p, th, ctx):
    d = p.get("data", {})
    big = d.get("big", {})
    out = []
    out.append(card(MX, 200, 400, 220, th.grad_tint(150), "", pad_l=28, pad_t=0, radius=10,
                    border=th.tint))
    out.append(T(MX + 28, 286, 300, str(big.get("value", "")), 110, th.primary, bold=True, lh=1.0))
    out.append(T(MX + 178, 390, 160, big.get("unit", ""), 24, th.primary_deep))
    if big.get("lines"):
        out.append(T(MX, 444, 420, big["lines"], FS_BODY, th.text, lh=1.65))
    rows = d.get("rows", [])
    n = max(1, len(rows))
    rh = int(min(64, 352 / n))
    for i, r in enumerate(rows):
        y = 196 + i * rh
        out.append(Box(500, y, 727, 1, "background: '%s'" % th.line))
        out.append(T(500, y + 12, 136, r.get("k", ""), 20, th.muted))
        out.append(T(640, y + 10, 580, r.get("v", ""), 22, th.primary_deep))
    out.append(Box(500, 196 + n * rh, 727, 1, "background: '%s'" % th.line))
    if d.get("closing"):
        out.append(band(MX, 570, CW, 62, th.tint2, d["closing"], 22, th.primary_deep, pad_l=24))
    return "".join(out)


# ------------------------------------------------------------------ 9 学情

def L_learner(p, th, ctx):
    d = p.get("data", {})
    obs = d.get("observations", [])[:3]
    out = []
    if d.get("kicker"):
        out.append(label_row(MX, 184, 560, d["kicker"], th))
    h, gap = 128, 12
    for i, o in enumerate(obs):
        y = 216 + i * (h + gap)
        out.append(card(MX, y, 560, h, th.neutral if i % 2 == 0 else th.tint2,
                        TC(500, o.get("tag", ""), 20, th.secondary, bold=True)
                        + TC(500, o.get("text", ""), FS_BODY, th.text, mt=8, lh=1.5),
                        pad_l=22, pad_t=14))
    sp = d.get("start_points", [])[:4]
    inner = TC(470, d.get("start_title", "由此确定的教学起点"), 24, th.primary, bold=True)
    for i, s in enumerate(sp):
        inner += TC(470, "• " + s, FS_BODY, th.text, mt=12, lh=1.45)
    out.append(card(640, 216, 587, 232, th.grad_tint(180), inner, pad_l=24, pad_t=18, radius=10))
    if d.get("limit_note"):
        out.append(card(640, 462, 587, 122, th.tint2,
                        TC(520, d.get("limit_title", "关于数据边界"), 20, th.accent, bold=True)
                        + TC(520, d["limit_note"], 20, th.text, mt=8, lh=1.45),
                        pad_l=24, pad_t=16))
    if d.get("note"):
        out.append(T(640, 596, 587, d["note"], FS_SMALL, th.text))
    return "".join(out)


# ------------------------------------------------------------------ 10 教学目标

def L_objectives(p, th, ctx):
    d = p.get("data", {})
    rows = d.get("rows", [])[:4]
    out = []
    cols = [(MX, 100), (165, 460), (637, 300), (949, 278)]
    heads = d.get("headers", ["维度", "目标（可评价）", "支撑的课程能力", "评价证据"])
    hdr = ""
    for (x, w), htxt in zip(cols, heads):
        hdr += T(x + 14, 196, w - 20, htxt, 21, th.muted, bold=True)
    out.append(card(MX, 186, CW, 44, th.neutral, "", pad_l=0, pad_t=12))
    out.append(hdr)
    n = max(1, len(rows))
    area = 600 - 240
    rh = int((area - (n - 1) * 8) / n)
    for i, r in enumerate(rows):
        y = 240 + i * (rh + 8)
        hot = i == 1
        out.append(card(MX, y, CW, rh, th.tint if hot else "#FFFFFF", "", pad_l=0, pad_t=0,
                        border=th.line))
        out.append(Box(MX, y, 4, rh, "background: '%s'" % (th.primary if hot else th.line)))
        out.append(T(cols[0][0] + 14, y + 16, 90, r.get("dim", ""), 24, th.primary if hot else th.primary_deep, bold=True))
        out.append(T(cols[1][0], y + 14, 450, r.get("text", ""), 21, th.text, lh=1.45))
        out.append(T(cols[2][0], y + 14, 290, r.get("abilities", ""), 20, th.secondary, lh=1.45))
        out.append(T(cols[3][0], y + 14, 268, r.get("evidence", ""), 20, th.muted, lh=1.45))
    if d.get("note"):
        out.append(T(MX, 612, CW, d["note"], FS_NOTE, th.muted))
    return "".join(out)


# ------------------------------------------------------------------ 11 模块与学时

def L_module_bars(p, th, ctx):
    d = p.get("data", {})
    mods = d.get("modules", [])[:8]
    out = []
    total = float(sum(max(1, m.get("hours", 1)) for m in mods)) or 1.0
    x0, bar_x, bar_max = MX, 246, 300
    out.append(T(MX, 184, 500, d.get("kicker", "教学模块与学时分配"), FS_SMALL, th.muted))
    n = max(1, len(mods))
    gap = 6
    avail = 340
    rowh = int((avail - gap * (n - 1)) / n)
    rowh = max(34, min(54, rowh))
    for i, m in enumerate(mods):
        y = 214 + i * (rowh + gap)
        col = th.primary if i % 2 == 0 else th.secondary
        out.append(T(MX, y + 2, 186, m.get("name", ""), 21, th.primary_deep, bold=True))
        wbar = max(24, int(bar_max * m.get("hours", 1) / total))
        out.append(Box(bar_x, y + 8, bar_max, 22, "background: '%s', borderRadius: 4" % th.neutral))
        out.append(Box(bar_x, y + 8, wbar, 22, "background: '%s', borderRadius: 4" % col))
        out.append(T(bar_x + bar_max + 10, y + 6, 90, "%s 学时" % m.get("hours", ""), 20, th.muted))
    ybase = 214 + n * (rowh + gap)
    for i, t in enumerate([d.get("note1"), d.get("note2")]):
        if t:
            out.append(T(MX, min(ybase + i * 36, 600), 620, t, FS_SMALL if i else FS_BODY,
                         th.primary_deep if i == 0 else th.muted))
    bk = d.get("book") or {}
    inner = TC(470, bk.get("title", ""), 24, th.primary_deep, bold=True)
    chs = bk.get("chapters", [])[:8]
    for c in chs:
        inner += TC(470, c, 20, th.text, mt=9, lh=1.45)
    if bk.get("foot"):
        inner += TC(470, bk["foot"], 20, th.muted, mt=10)
    out.append(card(700, 196, 527, 356, th.neutral, inner, pad_l=24, pad_t=18, radius=10))
    return "".join(out)


# ------------------------------------------------------------------ 12 能力矩阵

def L_matrix(p, th, ctx):
    d = p.get("data", {})
    cols = d.get("cols", [])[:8]
    rows = d.get("rows", [])[:8]
    out = []
    x0 = MX
    lab_w = 220
    cw = int((CW - lab_w) / max(1, len(cols)))
    hdr_y = 186
    out.append(T(x0, hdr_y + 10, lab_w - 10, d.get("corner", "模块 ↓ / 能力 →"), 20, th.muted))
    for i, c in enumerate(cols):
        out.append(T(x0 + lab_w + i * cw, hdr_y + 6, cw, c, 20, th.primary_deep, bold=True,
                     align="center", lh=1.3))
    n = max(1, len(rows))
    rh = int(min(56, (556 - hdr_y - 34) / n))
    for j in range(len(cols)):
        out.append(Box(x0 + lab_w + j * cw, hdr_y, 1, (n) * (rh + 6), "background: '%s'" % th.line))
    for i, r in enumerate(rows):
        y = 234 + i * (rh + 6)
        out.append(T(x0, y + 12, lab_w - 12, r.get("name", ""), 21, th.primary_deep, bold=True))
        for j, mk in enumerate(r.get("marks", [])[:len(cols)]):
            cx = x0 + lab_w + j * cw
            if mk:
                hot = mk in ("●", "◐")
                out.append(T(cx, y + 8, cw, mk, 24, th.primary if hot else th.muted, align="center"))
    ly = 234 + n * (rh + 6) + 8
    if d.get("legend"):
        out.append(T(x0, ly, CW, d["legend"], 20, th.muted))
    if d.get("note"):
        out.append(T(x0, min(ly + 34, 612), CW, d["note"], FS_NOTE, th.accent))
    return "".join(out)


# ------------------------------------------------------------------ 13 通用表格

def L_table(p, th, ctx):
    d = p.get("data", {})
    heads = d.get("headers", [])
    rows = d.get("rows", [])
    widths = d.get("widths") or [int(CW / max(1, len(heads)))] * len(heads)
    scale = CW / float(sum(widths))
    widths = [int(w * scale) for w in widths]
    out = []
    hh = 44
    out.append(card(MX, 186, CW, hh, th.neutral, "", pad_l=0, pad_t=0, radius=6))
    x = MX
    for w, htxt in zip(widths, heads):
        out.append(T(x + 16, 196, w - 20, htxt, 20, th.muted, bold=True))
        x += w
    n = max(1, len(rows))
    top = 236
    bottom = 600 if d.get("note") else 620
    rh = int((bottom - top - (n - 1) * 6) / n)
    size = 21 if rh >= 62 else 20
    for i, r in enumerate(rows):
        y = top + i * (rh + 6)
        out.append(card(MX, y, CW, rh, "#FFFFFF" if i % 2 == 0 else th.neutral, "",
                        pad_l=0, pad_t=0, radius=6, border=th.line))
        x = MX
        for j, (w, cell) in enumerate(zip(widths, r)):
            col = th.primary_deep if j == 0 else th.text
            bold = j == 0
            if j == d.get("emph_col", -1):
                col, bold = th.primary, True
            out.append(T(x + 16, y + 10, w - 22, cell, size, col, bold=bold, lh=1.4))
            x += w
    if d.get("note"):
        out.append(T(MX, 612, CW, d["note"], FS_NOTE, th.muted))
    return "".join(out)


# ------------------------------------------------------------------ 14 教材资源

def L_book_resource(p, th, ctx):
    d = p.get("data", {})
    bk = d.get("book", {})
    out = []
    if bk.get("img"):
        out.append(Img(bk["img"], MX, 200, 244, 330, radius=6, border="1px solid %s" % th.line))
    inner = TC(292, bk.get("title", ""), 25, th.primary_deep, bold=True)
    for i, m in enumerate(bk.get("meta", [])[:4]):
        inner += TC(292, m, 20, th.muted, mt=8, lh=1.4)
    out.append(card(320, 200, 320, 330, th.neutral, inner, pad_l=22, pad_t=18))
    cards = d.get("cards", [])[:3]
    n = max(1, len(cards))
    top = 196
    h = int((364 - (n - 1) * 8) / n)
    for i, c in enumerate(cards):
        y = top + i * (h + 8)
        inner = (TC(520, c.get("title", ""), 21, th.primary, bold=True)
                 + TC(520, c.get("lines", []), 20, th.text, mt=6, lh=1.3))
        out.append(card(660, y, 567, h, th.tint if i % 2 == 0 else th.tint2, inner,
                        pad_l=22, pad_t=14))
    if d.get("note"):
        out.append(T(MX, 560, CW, d["note"], FS_BODY, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 15 资源截图

def L_shots(p, th, ctx):
    d = p.get("data", {})
    shots = d.get("shots", [])[:4]
    out = []
    n = max(1, len(shots))
    gap = 23 if n >= 3 else 28
    w = int((CW - gap * (n - 1)) / n)
    h = 230 if n >= 3 else 300
    for i, s in enumerate(shots):
        x = MX + i * (w + gap)
        out.append(T(x, 186, w, s.get("label", ""), 20, th.secondary, bold=True))
        if s.get("img"):
            out.append(Img(s["img"], x, 214, w, h, radius=6, border="1px solid %s" % th.line))
        out.append(T(x, 214 + h + 10, w, s.get("caption", ""), 20, th.text, lh=1.4))
    yb = 214 + h + 78
    tags = d.get("tags", [])[:5]
    for i, tg in enumerate(tags):
        out.append(card(MX + i * 190, yb, 180, 38, th.tint2,
                        TC(160, tg, 20, th.secondary, align="center"),
                        pad_l=0, pad_t=9, radius=19))
    if d.get("note"):
        out.append(T(MX, yb + 54, CW, d["note"], FS_SMALL, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 16 三卡资源

def L_cards3(p, th, ctx):
    d = p.get("data", {})
    cards = d.get("cards", [])[:3]
    out = []
    gap = 26
    w = int((CW - gap * 2) / 3)
    for i, c in enumerate(cards):
        x = MX + i * (w + gap)
        inner = (TC(w - 44, c.get("title", ""), 24, th.primary_deep, bold=True)
                 + TC(w - 44, c.get("tag", ""), 20, th.secondary, mt=6)
                 + TC(w - 44, c.get("lines", []), 20, th.text, mt=14, lh=1.55))
        if c.get("foot"):
            inner += TC(w - 44, c["foot"], 20, th.muted, mt=12)
        out.append(card(x, 196, w, 330, th.tint if i % 2 == 0 else th.tint2, inner,
                        pad_l=22, pad_t=20))
    if d.get("note"):
        out.append(T(MX, 560, CW, d["note"], FS_BODY, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 17 资源与环节

def L_resource_loop(p, th, ctx):
    d = p.get("data", {})
    cols = d.get("columns", [])[:3]
    out = []
    gap = 26
    w = int((CW - gap * 2) / 3)
    for i, c in enumerate(cols):
        x = MX + i * (w + gap)
        out.append(band(x, 190, w, 48, th.grad_deep(100) if i == 1 else th.neutral,
                        c.get("title", ""), 23, "#FFFFFF" if i == 1 else th.primary_deep, bold=True))
        items = c.get("items", [])[:5]
        for j, it in enumerate(items):
            y = 252 + j * 66
            out.append(card(x, y, w, 58, th.neutral if j % 2 == 0 else "#FFFFFF",
                            TC(w - 40, it, 20, th.text, lh=1.35),
                            pad_l=18, pad_t=9, radius=6, border=th.line))
    if d.get("note"):
        out.append(T(MX, 596, CW, d["note"], FS_BODY, th.text))
    return "".join(out)


# ------------------------------------------------------------------ 18 实施流程

def L_timeline(p, th, ctx):
    d = p.get("data", {})
    steps = d.get("steps", [])[:6]
    out = []
    n = max(1, len(steps))
    gap = 16
    w = int((CW - gap * (n - 1)) / n)
    for i, s in enumerate(steps):
        x = MX + i * (w + gap)
        inner = (TC(w - 30, s.get("no", ""), 24, th.primary, bold=True)
                 + TC(w - 30, s.get("title", ""), 21, th.primary_deep, bold=True, mt=4)
                 + TC(w - 30, s.get("text", ""), 20, th.muted, mt=6, lh=1.35))
        out.append(card(x, 200, w, 152, th.neutral if i % 2 == 0 else th.tint, inner,
                        pad_l=16, pad_t=14))
        if i < n - 1:
            out.append(T(x + w, 256, gap, "›", 22, th.muted, align="center"))
    if d.get("bar_title"):
        out.append(T(MX, 372, 600, d["bar_title"], FS_BODY, th.primary_deep))
    segs = d.get("segments", [])[:6]
    total = float(sum(max(1, s.get("minutes", 1)) for s in segs)) or 1.0
    x = MX
    tones = [th.tint, th.tint, th.primary, th.secondary, th.accent]
    for i, s in enumerate(segs):
        wseg = int(CW * s.get("minutes", 1) / total)
        if i == len(segs) - 1:
            wseg = MX + CW - x
        bg = s.get("bg") or tones[min(i, len(tones) - 1)]
        col = "#FFFFFF" if bg in (th.primary, th.secondary, th.accent) else th.primary_deep
        out.append(card(x, 406, wseg, 46, bg,
                        TC(wseg - 12, s.get("label", ""), 20, col, align="center"),
                        pad_l=0, pad_t=12, radius=0))
        x += wseg
    if d.get("note"):
        out.append(T(MX, 474, CW, d["note"], FS_BODY, th.text))
    b = d.get("band") or {}
    if b.get("big"):
        inner = (TC(1100, b.get("small", ""), 20, "#A9C6D3")
                 + TC(1100, b["big"], 25, "#FFFFFF", bold=True, mt=6))
        out.append(card(MX, 520, CW, 96, th.grad_deep(90) if not b.get("brand") else th.grad_brand(90),
                        inner, pad_l=26, pad_t=20))
    return "".join(out)


# ------------------------------------------------------------------ 19 案例四问

def L_case_questions(p, th, ctx):
    d = p.get("data", {})
    qs = d.get("questions", [])[:4]
    out = []
    if d.get("kicker"):
        out.append(label_row(MX, 184, 600, d["kicker"], th))
    for i, q in enumerate(qs):
        x = MX + (i % 2) * 600
        y = 216 + (i // 2) * 168
        inner = (TC(520, "0%d" % (i + 1), 20, th.secondary, bold=True)
                 + TC(520, q.get("q", ""), 24, th.primary_deep, bold=True, mt=4, lh=1.35)
                 + TC(520, q.get("a", ""), 20, th.text, mt=8, lh=1.4))
        out.append(card(x, y, 574, 156, th.neutral if i % 2 == 0 else th.tint2, inner,
                        pad_l=24, pad_t=12))
    if d.get("note"):
        out.append(T(MX, 560, CW, d["note"], FS_BODY, th.text, lh=1.5))
    if d.get("band"):
        out.append(band(MX, 606, CW, 40, th.tint, d["band"], 20, th.primary_deep))
    return "".join(out)


# ------------------------------------------------------------------ 20 案例流程

def L_case_flow(p, th, ctx):
    d = p.get("data", {})
    steps = d.get("steps", [])[:5]
    out = []
    n = max(1, len(steps))
    gap = 24
    w = int((CW - gap * (n - 1)) / n)
    for i, s in enumerate(steps):
        x = MX + i * (w + gap)
        inner = (TC(w - 34, s.get("no", "0%d" % (i + 1)), 30, th.primary, bold=True)
                 + TC(w - 34, s.get("title", ""), 23, th.primary_deep, bold=True, mt=2)
                 + TC(w - 34, s.get("text", ""), 20, th.muted, mt=8, lh=1.4))
        out.append(card(x, 196, w, 186, th.tint if i % 2 == 0 else "#FFFFFF", inner,
                        pad_l=18, pad_t=16, border=th.line))
        if i < n - 1:
            out.append(T(x + w - 2, 262, gap, "›", 24, th.muted, align="center"))
    outs = d.get("outcomes", [])[:3]
    if outs:
        ow = int((CW - 2 * 26) / 3)
        for i, o in enumerate(outs):
            x = MX + i * (ow + 26)
            inner = (TC(ow - 44, o.get("title", ""), 21, th.secondary, bold=True)
                     + TC(ow - 44, o.get("lines", []), 20, th.text, mt=8, lh=1.4))
            out.append(card(x, 396, ow, 148, th.tint2, inner, pad_l=20, pad_t=12))
    if d.get("note"):
        out.append(T(MX, 560, CW, d["note"], FS_BODY, th.text, lh=1.5))
    return "".join(out)


# ------------------------------------------------------------------ 21 现场与成果

def L_case_outcomes(p, th, ctx):
    d = p.get("data", {})
    shots = d.get("shots", [])[:2]
    out = []
    for i, s in enumerate(shots):
        y = 190 + i * 210
        if s.get("img"):
            out.append(Img(s["img"], MX, y, 540, 186, radius=6, border="1px solid %s" % th.line))
        out.append(T(MX, y + 190, 540, s.get("caption", ""), 20, th.muted))
    layers = d.get("layers", [])[:3]
    for i, l in enumerate(layers):
        y = 190 + i * 134
        inner = (TC(500, l.get("title", ""), 21, th.primary, bold=True)
                 + TC(500, l.get("text", ""), 20, th.text, mt=6, lh=1.4))
        out.append(card(620, y, 607, 120, th.tint if i == 0 else (th.neutral if i == 1 else th.tint2),
                        inner, pad_l=22, pad_t=12))
    if d.get("note"):
        out.append(T(MX, 610, CW, d["note"], FS_NOTE, th.muted))
    return "".join(out)


# ------------------------------------------------------------------ 22 考核

def L_assessment(p, th, ctx):
    d = p.get("data", {})
    segs = d.get("segments", [])[:6]
    out = []
    if d.get("kicker"):
        out.append(T(MX, 184, CW, d["kicker"], FS_SMALL, th.muted))
    total = float(sum(max(1, s.get("percent", 1)) for s in segs)) or 1.0
    x = MX
    tones = [th.tint, th.tint, th.primary, th.secondary, th.accent]
    for i, s in enumerate(segs):
        pct = s.get("percent", 0)
        wseg = int(CW * pct / total)
        if i == len(segs) - 1:
            wseg = MX + CW - x
        bg = s.get("bg") or tones[min(i, len(tones) - 1)]
        col = "#FFFFFF" if bg in (th.primary, th.secondary, th.accent) else th.primary_deep
        inner = (TC(wseg - 10, s.get("label", ""), 20, col, bold=True, align="center")
                 + TC(wseg - 10, "%d%%" % pct, 26, col, bold=True, align="center", mt=2))
        out.append(card(x, 214, wseg, 72, bg, inner, pad_l=0, pad_t=12))
        x += wseg
    details = d.get("details", [])[:3]
    dw = int((CW - 2 * 22) / 3)
    for i, det in enumerate(details):
        x = MX + i * (dw + 22)
        inner = (TC(dw - 40, det.get("title", ""), 22, th.primary_deep, bold=True)
                 + TC(dw - 40, det.get("lines", []), 20, th.text, mt=8, lh=1.5))
        out.append(card(x, 316, dw, 210, th.neutral if i % 2 == 0 else th.tint2, inner,
                        pad_l=20, pad_t=16))
    if d.get("note"):
        out.append(T(MX, 554, CW, d["note"], FS_BODY, th.text, lh=1.5))
    if d.get("band"):
        out.append(band(MX, 600, CW, 40, th.tint2, d["band"], 20, th.primary_deep))
    return "".join(out)


# ------------------------------------------------------------------ 23 特色创新

def L_features(p, th, ctx):
    d = p.get("data", {})
    items = d.get("items", [])[:3]
    out = []
    gap = 26
    w = int((CW - gap * 2) / 3)
    for i, it in enumerate(items):
        x = MX + i * (w + gap)
        inner = (TC(w - 44, "0%d" % (i + 1), 20, th.secondary, bold=True)
                 + TC(w - 44, it.get("title", ""), 24, th.primary_deep, bold=True, mt=4, lh=1.3))
        for lab, txt in it.get("layers", [])[:3]:
            inner += (TC(w - 44, lab, 20, th.muted, mt=12)
                      + TC(w - 44, txt, 20, th.text, mt=2, lh=1.35))
        out.append(card(x, 196, w, 336, th.tint if i % 2 == 0 else th.tint2, inner,
                        pad_l=22, pad_t=18))
        if it.get("limit"):
            out.append(T(x + 4, 540, w - 8, "局限：" + it["limit"], 20, th.accent, lh=1.25))
    if d.get("note"):
        out.append(T(MX, 608, CW, d["note"], FS_BODY, th.text))
    return "".join(out)


# ------------------------------------------------------------------ 24 问题诊断

def L_problems(p, th, ctx):
    d = p.get("data", {})
    items = d.get("items", [])[:3]
    out = []
    for i, it in enumerate(items):
        y = 196 + i * 140
        out.append(card(MX, y, CW, 124, th.neutral if i % 2 == 0 else th.tint2, "", pad_l=0, pad_t=0))
        out.append(card(MX + 16, y + 20, 64, 84, th.grad_deep(135),
                        TC(54, "0%d" % (i + 1), 30, "#FFFFFF", bold=True, align="center"),
                        pad_l=0, pad_t=24, radius=8))
        out.append(T(MX + 96, y + 18, 460, it.get("title", ""), 24, th.primary_deep, bold=True))
        out.append(T(MX + 96, y + 56, 460, it.get("symptom", ""), 20, th.text, lh=1.4))
        out.append(Box(MX + 580, y + 18, 1, 88, "background: '%s'" % th.line))
        out.append(T(MX + 600, y + 18, 300, it.get("cause", ""), 20, th.secondary, bold=False, lh=1.4))
        out.append(T(MX + 920, y + 18, 240, it.get("evidence", ""), 20, th.muted, lh=1.4))
    if d.get("note"):
        out.append(T(MX, 616, CW, d["note"], FS_NOTE, th.muted))
    return "".join(out)


# ------------------------------------------------------------------ 25 改革闭环

def L_reform(p, th, ctx):
    d = p.get("data", {})
    rows = d.get("rows", [])[:4]
    heads = d.get("headers", ["问题", "改进措施", "时间 / 条件", "验证证据"])
    widths = d.get("widths") or [300, 400, 220, 254]
    scale = CW / float(sum(widths))
    widths = [int(w * scale) for w in widths]
    out = []
    out.append(card(MX, 186, CW, 42, th.neutral, "", pad_l=0, pad_t=0, radius=6))
    x = MX
    for w, h in zip(widths, heads):
        out.append(T(x + 14, 195, w - 18, h, 20, th.muted, bold=True))
        x += w
    n = max(1, len(rows))
    rh = int((500 - 234 - (n - 1) * 6) / n)
    for i, r in enumerate(rows):
        y = 234 + i * (rh + 6)
        out.append(card(MX, y, CW, rh, "#FFFFFF" if i % 2 == 0 else th.neutral, "",
                        pad_l=0, pad_t=0, radius=6, border=th.line))
        out.append(Box(MX, y, 4, rh, "background: '%s'" % (th.accent if i == 0 else th.primary)))
        vals = [r.get("problem", ""), r.get("measure", ""), r.get("timing", ""), r.get("evidence", "")]
        x = MX
        for j, (w, v) in enumerate(zip(widths, vals)):
            out.append(T(x + 16, y + 10, w - 22, v, 20,
                         th.primary_deep if j == 0 else (th.secondary if j == 1 else th.text),
                         bold=(j == 0), lh=1.35))
            x += w
    if d.get("loop"):
        y = 512
        items = d["loop"][:4]
        iw = int((CW - 3 * 44) / 4)
        for i, s in enumerate(items):
            x = MX + i * (iw + 44)
            out.append(card(x, y, iw, 52, th.tint2,
                            TC(iw - 16, s, 20, th.primary_deep, align="center"),
                            pad_l=0, pad_t=0, radius=26, extra="justifyContent: 'center'"))
            if i < len(items) - 1:
                out.append(T(x + iw + 6, y + 12, 32, "→", 22, th.secondary, align="center"))
        if d.get("loop_note"):
            out.append(T(MX, y + 66, CW, d["loop_note"], 21, th.secondary))
    if d.get("note"):
        out.append(T(MX, 612, CW, d["note"], FS_BODY, th.text, lh=1.4))
    return "".join(out)


# ------------------------------------------------------------------ 26 结语

def L_closing(p, th, ctx):
    d = p.get("data", {})
    out = []
    out.append(Box(0, 0, W, H, "backgroundImage: '%s'" % grad(120, th.cover_bg, th.primary_deep)))
    out.append(Svg(0, 0, W, H,
                   "<circle cx='1120' cy='560' r='300' fill='%s' opacity='0.10' />"
                   "<circle cx='980' cy='120' r='180' fill='%s' opacity='0.08' />"
                   % (th.secondary, th.primary)))
    out.append(Box(MX, 96, 64, 4, "background: '%s'" % th.accent))
    y = 118
    big = d.get("big")
    if big:
        if isinstance(big, list):
            txt, nline, size = "\n".join(big), len(big), (42 if len(big) <= 2 else 36)
        else:
            txt = big
            size = 42
            nline = line_count(txt, 1030, size)
            if nline > 2:
                size = 36
                nline = line_count(txt, 1030, size)
        out.append(T(MX, y, 1040, txt, size, "#FFFFFF", bold=True, lh=1.32))
        y += int(nline * size * 1.34) + 16
    if d.get("sub"):
        out.append(T(MX, y, 1040, d["sub"], 26, "#C7DBF5", lh=1.5))
        y += int(line_count(d["sub"], 1040, 26) * 26 * 1.55) + 30
    pts = d.get("points", [])[:4]
    y = max(y + 10, 300)
    for i, t in enumerate(pts):
        yy = y + i * 62
        out.append(Box(MX, yy + 9, 8, 8, "background: '%s', borderRadius: 4" % th.accent))
        out.append(T(MX + 24, yy, 1010, t, 23, "#E4EEF2"))
    if d.get("foot"):
        out.append(T(MX, 608, 1000, d["foot"], 20, "#8FAFBD"))
    return "".join(out)


LAYOUTS = {
    "cover": ("视觉封面", L_cover),
    "agenda": ("五章目录", L_agenda),
    "ladder": ("岗位阶梯与能力结构", L_ladder),
    "task-grid": ("岗位任务高亮网格", L_task_grid),
    "bridge": ("任务到课程能力桥", L_bridge),
    "ability-flow": ("能力流程（多几何节点）", L_ability_flow),
    "system-position": ("课程体系位置", L_system_position),
    "course-facts": ("课程性质与开课事实", L_course_facts),
    "learner": ("学情与教学起点", L_learner),
    "objectives": ("目标—能力—证据", L_objectives),
    "module-bars": ("模块与学时重构", L_module_bars),
    "matrix": ("模块能力矩阵", L_matrix),
    "table": ("通用表格（实训/重难点）", L_table),
    "book-resource": ("教材与资源体系", L_book_resource),
    "shots": ("资源截图展示", L_shots),
    "cards3": ("三栏卡片", L_cards3),
    "resource-loop": ("资源与教学环节", L_resource_loop),
    "timeline": ("实施流程与时间分配", L_timeline),
    "case-questions": ("重点案例设问", L_case_questions),
    "case-flow": ("案例流程与成果", L_case_flow),
    "case-outcomes": ("现场与三层成果", L_case_outcomes),
    "assessment": ("考核评价结构", L_assessment),
    "features": ("教学特色（≤3）", L_features),
    "problems": ("问题诊断", L_problems),
    "reform": ("改革措施与闭环", L_reform),
    "closing": ("结语", L_closing),
}


def render(p, th, ctx):
    key = p.get("layout")
    if key not in LAYOUTS:
        raise KeyError("未知版式：%s（可用：%s）" % (key, ", ".join(sorted(LAYOUTS))))
    return LAYOUTS[key][1](p, th, ctx)
