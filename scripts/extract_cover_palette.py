# -*- coding: utf-8 -*-
"""从教材封面提取配色，生成统一设计令牌（palette.json）。

用法：
  python extract_cover_palette.py 封面.jpg --out palette.json [--debug]

规则（对应 SKILL.md 第二部分）：
  · 不按像素占比直接取色，先排除白底、黑字、低饱和灰、过亮过暗色
  · 主色取"识别度高且适合大面积投影"的簇；辅色取色相距离足够的第二簇
  · 强调色优先取封面里的暖色/对比色，没有则按色相推出
  · 所有文字/底色组合做 WCAG 对比度校正，保证投影可读
"""
import argparse
import colorsys
import json
import sys

from PIL import Image

PALETTE_KEYS = ("primary", "primary_deep", "secondary", "accent", "tint", "tint2",
                "neutral", "text", "muted", "line", "cover_bg", "cover_text")


def lum(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = map(f, rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def hx(rgb):
    return "#%02X%02X%02X" % tuple(int(round(max(0, min(255, c)))) for c in rgb)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def shift(rgb_, dl=0.0, ds=0.0, dh=0.0):
    h, l, s = colorsys.rgb_to_hls(*[c / 255.0 for c in rgb_])
    h = (h + dh) % 1.0
    l = max(0.02, min(0.98, l + dl))
    s = max(0.0, min(1.0, s + ds))
    return tuple(c * 255 for c in colorsys.hls_to_rgb(h, l, s))


def clusters(img, n=8):
    im = img.convert("RGB")
    im.thumbnail((160, 160))
    px = list(im.getdata())
    q = im.quantize(colors=12, method=Image.MEDIANCUT).convert("RGB")
    counts = {}
    for c in q.getdata():
        counts[c] = counts.get(c, 0) + 1
    total = float(sum(counts.values()))
    out = []
    for c, k in counts.items():
        h, l, s = colorsys.rgb_to_hls(*[v / 255.0 for v in c])
        out.append({"rgb": c, "share": k / total, "h": h * 360, "l": l, "s": s, "n": k})
    out.sort(key=lambda x: -x["share"])
    return out


def pick(cands, used_hues, need_hue=None, min_share=0.004):
    best, score = None, -1
    for c in cands:
        if c["share"] < min_share or c["l"] > 0.90 or c["l"] < 0.08 or c["s"] < 0.16:
            continue
        if any(min(abs(c["h"] - u), 360 - abs(c["h"] - u)) < 22 for u in used_hues):
            continue
        if need_hue is not None:
            d = min(abs(c["h"] - need_hue), 360 - abs(c["h"] - need_hue))
            if d < 70:
                continue
        s = c["share"] * (0.4 + c["s"]) * (1 - abs(c["l"] - 0.42) * 0.9)
        if need_hue is not None:
            s *= 1.15
        if s > score:
            best, score = c, s
    return best


def fallback_primary(cands):
    """封面是黑白/灰度时，退到最深的非黑色簇，并提示需要人工确认。"""
    dark = [c for c in cands if c["l"] < 0.45 and c["share"] > 0.02]
    if not dark:
        return None
    c = sorted(dark, key=lambda x: x["l"])[0]
    return c


def set_l(rgb_, l):
    h, _, s = colorsys.rgb_to_hls(*[c / 255.0 for c in rgb_])
    return tuple(c * 255 for c in colorsys.hls_to_rgb(h, l, s))


def set_s(rgb_, s):
    h, l, _ = colorsys.rgb_to_hls(*[c / 255.0 for c in rgb_])
    return tuple(c * 255 for c in colorsys.hls_to_rgb(h, l, s))


def build_palette(img):
    cands = clusters(img)
    p = pick(cands, [])
    manual = False
    if p is None:
        p = fallback_primary(cands)
        manual = True
    if p is None:
        raise SystemExit("封面没有可用颜色（可能全白/全黑），请改用 --fallback 默认配色")
    prim = p["rgb"]
    # 投影用主色：过亮看不清白字，过暗失去辨识度
    if colorsys.rgb_to_hls(*[c / 255.0 for c in prim])[1] > 0.60:
        prim = set_l(prim, 0.52)
    if colorsys.rgb_to_hls(*[c / 255.0 for c in prim])[1] < 0.22:
        prim = set_l(prim, 0.34)
    used = [p["h"]]
    s2 = pick(cands, used)
    if s2 is None:
        sec = shift(prim, dl=-0.04, ds=0.05, dh=38 / 360.0)
    else:
        sec = s2["rgb"]
        used.append(s2["h"])
    acc_c = pick(cands, used, need_hue=(p["h"] + 180) % 360)
    if acc_c is not None and colorsys.rgb_to_hls(*[c / 255.0 for c in acc_c["rgb"]])[1] < 0.62:
        acc = acc_c["rgb"]
    else:
        # 封面上没有可用的强调色：用一个低饱和暖金，跨色相都稳定
        acc = tuple(c * 255 for c in colorsys.hls_to_rgb(32 / 360.0, 0.40, 0.62))

    # 主题色对白字必须能撑住大标题
    for _ in range(12):
        if contrast(prim, (255, 255, 255)) >= 3.2:
            break
        prim = set_l(prim, colorsys.rgb_to_hls(*[c / 255.0 for c in prim])[1] - 0.03)
    deep = set_l(set_s(prim, colorsys.rgb_to_hls(*[c / 255.0 for c in prim])[2] * 0.95), 0.15)
    cover_bg = set_l(prim, 0.10)
    tint = mix(prim, (255, 255, 255), 0.90)
    tint2 = mix(sec, (255, 255, 255), 0.92)
    neutral = mix(prim, (255, 255, 255), 0.965)

    text = set_l(set_s(prim, 0.22), 0.24)
    muted = set_l(set_s(prim, 0.14), 0.44)
    for _ in range(20):
        if contrast(muted, (255, 255, 255)) >= 4.6:
            break
        muted = set_l(muted, colorsys.rgb_to_hls(*[c / 255.0 for c in muted])[1] - 0.02)
    line = mix(prim, (255, 255, 255), 0.86)

    pal = {
        "source": "cover",
        "primary": hx(prim), "primary_deep": hx(deep), "secondary": hx(sec),
        "accent": hx(acc), "tint": hx(tint), "tint2": hx(tint2),
        "neutral": hx(neutral), "text": hx(text), "muted": hx(muted),
        "line": hx(line), "cover_bg": hx(cover_bg), "cover_text": "#FFFFFF",
        "g1": hx(deep), "g2": hx(prim), "g3": hx(sec),
        "checks": {
            "primary_on_white": round(contrast(prim, (255, 255, 255)), 2),
            "white_on_primary": round(contrast((255, 255, 255), prim), 2),
            "muted_on_white": round(contrast(muted, (255, 255, 255)), 2),
            "text_on_tint": round(contrast(text, tint), 2),
            "accent_on_white": round(contrast(acc, (255, 255, 255)), 2),
        },
        "evidence": [{"color": hx(c["rgb"]), "share": round(c["share"], 3),
                      "hue": round(c["h"]), "light": round(c["l"], 2), "sat": round(c["s"], 2)}
                     for c in cands[:6]],
        "needs_manual_review": manual,
    }
    if manual:
        pal["note"] = "封面接近灰度，主色由最深簇推断，建议人工确认后再生成"
    return pal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cover")
    ap.add_argument("--out", default="palette.json")
    ap.add_argument("--fallback", action="store_true", help="封面不可用时输出默认配色")
    a = ap.parse_args()
    if a.fallback:
        pal = {"source": "default",
               "primary": "#2563EB", "primary_deep": "#17324D", "secondary": "#0D9488",
               "accent": "#B45309", "tint": "#EFF6FF", "tint2": "#F0FDFA",
               "neutral": "#F8FAFC", "text": "#334155", "muted": "#64748B",
               "line": "#E2E8F0", "cover_bg": "#0E2F42", "cover_text": "#FFFFFF",
               "g1": "#17324D", "g2": "#2563EB", "g3": "#0D9488"}
    else:
        pal = build_palette(Image.open(a.cover))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(pal, f, ensure_ascii=False, indent=2)
    print(json.dumps(pal, ensure_ascii=False, indent=2))
    if pal.get("needs_manual_review"):
        print("提醒：配色需人工确认（见 needs_manual_review）", file=sys.stderr)


if __name__ == "__main__":
    main()
