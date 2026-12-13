# -*- coding: utf-8 -*-
"""DSL 基元与设计系统。

画布 1280×720 px = 13.333×7.5 in = 960×540 pt，1 px = 0.75 pt。
所有字号以 px 书写，导出后自动按 0.75 折算为 pt：
  40px = 30pt（页主标题）  26px = 19.5pt（卡片标题）  22px = 16.5pt（正文/副标）
  20px = 15pt（图注/辅助）  19px = 14.25pt（声明）  14px = 10.5pt（页脚）
硬约束：正文 ≥ 22px，卡片标题 ≥ 24px，页脚 14px 是唯一允许的极小字号。
"""

W, H = 1280, 720
MX, CW = 53, 1174          # 左右边距与内容宽度
NAV_H = 62                 # 顶部通栏导航高度
TITLE_Y, SUB_Y = 98, 152   # 主标题 / 副标题
BODY_Y, BODY_B = 186, 648  # 正文区上下界
FOOT_LINE, FOOT_Y = 660, 668

FS_TITLE, FS_SUB, FS_CARD = 40, 22, 26
FS_BODY, FS_SMALL, FS_NOTE = 22, 20, 20
FS_FOOT, FS_NAV = 14, 22

# DSL 里换行的唯一合法写法
NL = "{'" + chr(92) + "n'}"

_BAD = {"{": "｛", "}": "｝", "`": "＇", "<": "＜", ">": "＞", "&": "＆"}


def esc(s):
    s = "" if s is None else str(s)
    for k, v in _BAD.items():
        s = s.replace(k, v)
    return s.replace("\r", "").replace("\n", " ").strip()


def lines(items):
    """把字符串或字符串列表拼成 DSL 多行文本。

    列表 → 每项一行；字符串 → 按真实换行拆行（JSON 里的 "\n" 即换行）。
    已经是 DSL 片段（含 {'\\n'}）的字符串不要重复传入，否则花括号会被转义。
    """
    if isinstance(items, str):
        parts = items.replace("\r", "").split("\n")
        return NL.join(esc(p) for p in parts)
    return NL.join(esc(x) for x in items)


def grad(angle, *colors):
    stops = []
    n = len(colors) - 1
    for i, c in enumerate(colors):
        stops.append("%s %d%%" % (c, int(round(100.0 * i / max(n, 1)))))
    return "linear-gradient(%ddeg, %s)" % (angle, ", ".join(stops))


class Theme(object):
    """配色令牌。必须由 extract_cover_palette 输出或默认值填充。"""

    KEYS = ("primary", "primary_deep", "secondary", "accent", "tint", "tint2",
            "neutral", "text", "muted", "line", "cover_bg", "cover_text")

    def __init__(self, p):
        for k in self.KEYS:
            setattr(self, k, p[k])
        self.primary_soft = p.get("primary_soft", p["tint"])
        self.secondary_soft = p.get("secondary_soft", p["tint2"])
        self.accent_soft = p.get("accent_soft", "#FFFBEB")
        self.g1 = p.get("g1", self.primary_deep)
        self.g2 = p.get("g2", self.primary)
        self.g3 = p.get("g3", self.secondary)

    def grad_deep(self, angle=150):
        return grad(angle, self.primary_deep, self.primary)

    def grad_brand(self, angle=120):
        return grad(angle, self.secondary, self.primary)

    def grad_nav(self):
        return grad(180, self.tint, "#FFFFFF")

    def grad_top(self):
        return grad(90, self.primary_deep, self.primary, self.secondary)

    def grad_tint(self, angle=135):
        return grad(angle, self.tint, "#FFFFFF")

    def grad_tint2(self, angle=135):
        return grad(angle, self.tint2, "#FFFFFF")


# ---------------------------------------------------------------- 基元

def Box(x, y, w, h, style=""):
    extra = (", " + style) if style else ""
    return ("<Box style={{ position: 'absolute', left: %d, top: %d, width: %d, height: %d%s }} />"
            % (x, y, w, h, extra))


def panel(x, y, w, h, bg, radius=8, pad_l=0, pad_t=0, extra=""):
    st = "background: '%s', borderRadius: %d" % (bg, radius)
    if pad_l:
        st += ", paddingLeft: %d" % pad_l
    if pad_t:
        st += ", paddingTop: %d" % pad_t
    if extra:
        st += ", " + extra
    return '<Box style={{ position: \'absolute\', left: %d, top: %d, width: %d, height: %d, %s }}>' % (
        x, y, w, h, st)


def T(x, y, w, text, size=FS_BODY, color="#334155", bold=False, align="left", lh=None,
      ls=None, mt=None, extra=""):
    st = "position: 'absolute', left: %d, top: %d, width: %d, fontSize: %d, color: '%s'" % (
        x, y, w, size, color)
    if bold:
        st += ", fontWeight: 'bold'"
    if align != "left":
        st += ", textAlign: '%s'" % align
    if lh:
        st += ", lineHeight: %s" % lh
    if ls is not None:
        st += ", letterSpacing: %s" % ls
    if mt:
        st += ", marginTop: %d" % mt
    if extra:
        st += ", " + extra
    return "<Text style={{ %s }}>%s</Text>" % (st, lines(text))


def TC(w, text, size=FS_BODY, color="#334155", bold=False, align=None, lh=None,
       ls=None, mt=None):
    """卡片内的流式文字（不定位，随父 Box 的 flex 布局排）。"""
    st = "width: %d, fontSize: %d, color: '%s'" % (w, size, color)
    if bold:
        st += ", fontWeight: 'bold'"
    if align:
        st += ", textAlign: '%s'" % align
    if lh:
        st += ", lineHeight: %s" % lh
    if ls is not None:
        st += ", letterSpacing: %s" % ls
    if mt:
        st += ", marginTop: %d" % mt
    return "<Text style={{ %s }}>%s</Text>" % (st, lines(text))


def Img(src, x, y, w, h, radius=None, fit="cover", border=None):
    st = "position: 'absolute', left: %d, top: %d, width: %d, height: %d, objectFit: '%s'" % (
        x, y, w, h, fit)
    if radius:
        st += ", borderRadius: %d" % radius
    if border:
        st += ", border: '%s'" % border
    return "<Image src='%s' style={{ %s }} />" % (src, st)


def Svg(x, y, w, h, inner):
    return ("<svg style={{ position: 'absolute', left: %d, top: %d }} width='%d' height='%d' "
            "viewBox='0 0 %d %d'>%s</svg>" % (x, y, w, h, w, h, inner))


def spacer(n=1):
    return "\n" + "    " * n


# ---------------------------------------------------------------- 页头 / 页脚

_NAV_W = 256


def header(th, ch, sec, total=5):
    """五段等分通栏导航；当前章浅色渐变高亮 + 底部 3px 主色条。"""
    from chapters import CHAPTERS
    segs = []
    w = W / float(total)
    for i in range(1, total + 1):
        no, name = CHAPTERS[i - 1]
        cur = (i == ch)
        bg = th.grad_nav() if cur else "transparent"
        color = th.primary if cur else th.muted
        weight = "bold" if cur else "normal"
        segs.append(
            '<Box style={{ flex: 1, height: 57, justifyContent: \'center\', alignItems: \'center\', '
            'background: \'%s\' }}><Text style={{ fontSize: %d, fontWeight: \'%s\', color: \'%s\', '
            'letterSpacing: 0.5 }}>%s %s</Text></Box>'
            % (bg, FS_NAV, weight, color, no, esc(name)))
    s = Box(0, 0, W, 5, "background: '%s'" % th.grad_top())
    s += ('<Box style={{ position: \'absolute\', left: 0, top: 5, width: %d, height: 57, '
          'flexDirection: \'row\', alignItems: \'center\' }}>%s</Box>' % (W, "".join(segs)))
    s += Box(0, NAV_H, W, 1, "background: '%s'" % th.line)
    if ch:
        s += Box(int((ch - 1) * w), 59, int(w), 3, "background: '%s'" % th.primary)
    if ch == 0:
        s += T(MX, 70, 600, "说课内容 · 目录", FS_SMALL, th.muted, ls=1)
    else:
        no, name = CHAPTERS[ch - 1]
        s += T(MX, 70, 44, no, FS_SMALL, th.primary, bold=True)
        s += T(MX + 48, 70, 900, "/ %s · %s" % (name, sec or ""), FS_SMALL, th.muted)
    return s


def footer(th, no, src):
    s = Box(MX, FOOT_LINE, CW, 1, "background: '%s'" % th.line)
    s += T(MX, FOOT_Y, 1010, src or " ", FS_FOOT, th.muted)
    s += T(1127, FOOT_Y, 100, "%02d" % no, FS_FOOT, th.muted, align="right")
    return s


def page(th, no, ch, sec, title, subtitle, body, src="", notes="", bg="#FFFFFF"):
    txt = ("<Slide style={{ width: 1280, height: 720, padding: 0, position: 'relative', "
           "background: '%s' }} notes={`%s`}>" % (bg, (notes or "").replace("`", "'").replace("{", "｛").replace("}", "｝")))
    txt += header(th, ch, sec)
    txt += T(MX, TITLE_Y, CW, title, FS_TITLE, th.primary_deep, bold=True, lh=1.2)
    if subtitle:
        txt += T(MX, SUB_Y, CW, subtitle, FS_SUB, th.muted)
    txt += body
    txt += footer(th, no, src)
    txt += "</Slide>"
    return txt


# ---------------------------------------------------------------- 断行估算（供校验与自检）

def char_w(ch):
    if ord(ch) > 0x2E7F:
        return 1.0
    if ch in " .,:;'|!i l":
        return 0.32
    if ch in "ABCDEFGHJKLMNOPQRSTUVWXYZ":
        return 0.62
    return 0.55


def text_width(s, size):
    return sum(char_w(c) for c in s) * size


def est_height(text, width, size, lh=1.3):
    """估算一段文本在给定宽度下的渲染高度（px）。"""
    total = 0.0
    for line in str(text).split("\n"):
        w = text_width(line, size)
        n = max(1, int(w // max(width, 1)) + (1 if w % max(width, 1) else 0))
        total += n * size * lh
    return total


def line_count(text, width, size):
    """估算行数，用于把后续元素接在文字下方（例如结语页）。"""
    n = 0
    for line in str(text).split("\n"):
        w = text_width(line, size)
        n += max(1, int((w - 1) // max(width, 1)) + 1)
    return n
