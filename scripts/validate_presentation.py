# -*- coding: utf-8 -*-
"""成品 PPTX 质检：尺寸、越界、字号、占位符、备注、导航高亮、重复页、页码。

用法：
  python validate_presentation.py 说课.pptx [--course 课程名] [--manifest deck.manifest.json]
退出码 1 表示存在 error。
"""
import argparse
import json
import os
import sys

from pptx import Presentation
from pptx.util import Emu

EMU_PX = 9525.0  # 1 px = 9525 EMU（96 dpi）
CHAPTERS = ["课程性质与定位", "教学目标与内容", "教学资源", "教学设计与实施", "存在问题与改革思路"]
PLACEHOLDERS = ["TODO", "XXX", "待补", "lorem", "{{", "}}", "示例文本", "占位"]
# 第二轮升级：口号式/绝对化表达，出现即视为内容不合格
SLOGANS = ["一本教材打底", "各管一段", "不是越多越好", "各管一件具体的事",
           "压缩到一节课里发生", "每个模块，都要有一个能交出来的成果",
           "给材料、给留痕、给情境、给标准", "全链条覆盖", "全方位提升"]
ABSOLUTES = ["全面实现", "完全解决", "精准赋能", "所有学生都", "每一项都", "每一项都"]


def px(v):
    return round(v / EMU_PX, 1)


def shape_text(s):
    if not s.has_text_frame:
        return ""
    return "\n".join(p.text for p in s.text_frame.paragraphs).strip()


def validate(path, course=None, manifest=None, slides_dir=None):
    prs = Presentation(path)
    W, H = px(prs.slide_width), px(prs.slide_height)
    items = []
    titles = []

    def add(level, code, page, msg):
        items.append({"level": level, "code": code, "page": page, "msg": msg})

    if abs(W - 1280) > 2 or abs(H - 720) > 2:
        add("error", "canvas", 0, "画布 %.0f×%.0f px，应为 1280×720" % (W, H))

    exp = None
    if manifest and os.path.exists(manifest):
        with open(manifest, encoding="utf-8") as f:
            exp = json.load(f)

    seen = {}
    for i, slide in enumerate(prs.slides, 1):
        layout = None
        if exp:
            m0 = [p for p in exp["pages"] if p["no"] == i]
            layout = m0[0]["layout"] if m0 else None
        bare = layout in ("cover", "closing")   # 满版页无导航、无页码
        texts = []
        nav = []
        min_body = 99
        for s in slide.shapes:
            if s.left is None:
                continue
            x, y, w, h = px(s.left), px(s.top), px(s.width), px(s.height)
            if x < -2 or y < -2 or x + w > W + 2 or y + h > H + 2:
                add("error", "out-of-page", i, "元素越界：(%.0f,%.0f,%.0f,%.0f) %s"
                    % (x, y, w, h, shape_text(s)[:18]))
            t = shape_text(s)
            if t:
                texts.append(t)
                if y < 66 and any(c in t for c in CHAPTERS):
                    for c in CHAPTERS:
                        if c in t:
                            nav.append((c, s))
                min_pt, min_txt = 99, ""
                for p in s.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size is None:
                            continue
                        pt = r.font.size.pt
                        if r.font.size.pt < min_pt:
                            min_pt, min_txt = pt, t
                if min_pt < 99:
                    floor = 12.0 if i == 1 else 15.0   # 封面辅助信息允许 12—14pt
                    if min_pt < floor and not (i > 1 and y > 655):
                        add("error", "font-small", i, "字号 %.1fpt 低于 %.0fpt：%s"
                            % (min_pt, floor, min_txt[:22]))
            if s.shape_type == 13:  # PICTURE
                if w > 0 and h > 0 and (w / h > 6 or w / h < 0.15):
                    add("warn", "image-ratio", i, "图片宽高比异常 %.2f：%s" % (w / h, s.name))
        body = "\n".join(texts)
        for ph in PLACEHOLDERS:
            if ph in body:
                add("error", "placeholder", i, "疑似占位内容：%s" % ph)
        titles.append((i, texts[2] if len(texts) > 2 else (texts[0] if texts else "")))
        key = body.replace(" ", "")
        if key in seen:
            add("warn", "duplicate", i, "与第 %d 页正文完全相同" % seen[key])
        else:
            seen[key] = i
        if not bare and len(nav) < 5:
            add("warn", "nav-missing", i, "顶部导航仅识别到 %d 段（应为 5 段）" % len(nav))
        elif not bare:
            bold = [c for c, s in nav
                    if any(r.font.bold for p in s.text_frame.paragraphs for r in p.runs)]
            want = None
            if exp:
                m = [p for p in exp["pages"] if p["no"] == i]
                if m and m[0].get("chapter"):
                    want = CHAPTERS[m[0]["chapter"] - 1]
            if len(bold) != 1:
                add("error", "nav-highlight", i, "高亮章节数 %d（应恰好 1）" % len(bold))
            elif want and bold[0] != want:
                add("error", "nav-chapter", i, "高亮 %s，应为 %s" % (bold[0], want))
        if not slide.has_notes_slide or not slide.notes_slide.notes_text_frame.text.strip():
            if i > 1:
                add("warn", "notes", i, "缺少备注（讲稿要点）")
        # 页码
        if not bare and i > 1:
            nums = [t for t in texts if t.strip() == "%02d" % i]
            if not nums:
                add("warn", "page-number", i, "页脚未见页码 %02d" % i)

    if course:
        cover = "\n".join(shape_text(s) for s in prs.slides[0].shapes)
        if course not in cover:
            add("error", "course-name", 1, "封面未出现课程名《%s》" % course)

    # 第二轮升级：内容质量检查（有 career-map.json 时才做逻辑链检查）
    all_text = []
    for slide in prs.slides:
        all_text.append("\n".join(shape_text(s) for s in slide.shapes if s.has_text_frame))
    whole = "\n".join(all_text)
    for phrase in SLOGANS + ABSOLUTES:
        for i, t in enumerate(all_text, 1):
            if phrase in t:
                add("error", "content-slogan", i, "口号式/绝对化表达：%s" % phrase)
    cmap_path = os.path.join(os.path.dirname(os.path.abspath(path)), "career-map.json")
    if os.path.exists(cmap_path):
        with open(cmap_path, encoding="utf-8") as f:
            cmap = json.load(f)
        subject = cmap.get("professional_subject", "")
        micro = cmap.get("micro_direction", "")
        if subject and micro and whole.count(micro) > whole.count(subject) * 2:
            add("error", "content-subject", 0,
                "微专业方向“%s”出现 %d 次，远超专业主体“%s”的 %d 次"
                % (micro, whole.count(micro), subject, whole.count(subject)))
        for link in cmap.get("links", []):
            for key, label in (("course_ability", "课程能力"), ("outcome", "学习成果")):
                v = link.get(key)
                if v and v not in whole:
                    add("warn", "content-chain", 0, "逻辑链中的%s未在 PPT 出现：%s" % (label, v))
        ch4 = "".join(all_text[18:25])
        if "判断" not in ch4 or ("公开资料" not in ch4 and "教师分析" not in ch4):
            add("warn", "content-case", 0, "第四章未见“学生先判断”或事实/教师分析分界标识")

    errs = sum(1 for x in items if x["level"] == "error")
    warns = len(items) - errs
    return {"file": path, "pages": len(prs.slides), "size_px": [W, H],
            "summary": {"errors": errs, "warnings": warns},
            "items": items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--course", default=None)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--json-out", default=None)
    a = ap.parse_args()
    rep = validate(a.pptx, a.course, a.manifest)
    print(json.dumps({"pages": rep["pages"], "size_px": rep["size_px"],
                      "summary": rep["summary"], "items": rep["items"][:40]},
                     ensure_ascii=False, indent=2))
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
    sys.exit(1 if rep["summary"]["errors"] else 0)


if __name__ == "__main__":
    main()
