# -*- coding: utf-8 -*-
"""把 deck.json（课程事实 + 逐页内容）生成为可编辑 PPTX。

用法：
  python build_deck.py --deck deck.json --out 说课.pptx [--render] [--no-validate]

流程：deck.json → 逐页 DSL（slides/*.slide）→ slidep create → 逐页 upsert-dsl
      → 逐页 lint →（可选）逐页截图 → 交付
产物：pptx、slides/*.slide（可编辑源码）、deck.manifest.json（页—版式—章节对照）
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dsl
import layouts
from chapters import CHAPTERS

DEFAULT_PALETTE = {
    "primary": "#2563EB", "primary_deep": "#17324D", "secondary": "#0D9488",
    "accent": "#B45309", "tint": "#EFF6FF", "tint2": "#F0FDFA", "neutral": "#F8FAFC",
    "text": "#334155", "muted": "#64748B", "line": "#E2E8F0",
    "cover_bg": "#0E2F42", "cover_text": "#FFFFFF",
    "g1": "#17324D", "g2": "#2563EB", "g3": "#0D9488",
}

CH_COLOR = {1: "primary", 2: "primary", 3: "secondary", 4: "primary", 5: "accent"}


def load_palette(deck, deck_dir):
    p = deck.get("palette")
    if isinstance(p, dict):
        return p
    if isinstance(p, str):
        path = p if os.path.isabs(p) else os.path.join(deck_dir, p)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if deck.get("palette_file"):
        path = deck["palette_file"]
        path = path if os.path.isabs(path) else os.path.join(deck_dir, path)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    raise SystemExit("缺少配色：请先用 extract_cover_palette.py 生成 palette.json，"
                     "或在 deck.json 里写 palette。")


def chapter_meta(deck, pages):
    out = []
    for i in range(1, 6):
        no, name = CHAPTERS[i - 1]
        idx = [k + 1 for k, p in enumerate(pages) if p.get("chapter") == i]
        rng = ""
        if idx:
            rng = "P%02d—P%02d" % (min(idx), max(idx)) if len(idx) > 1 else "P%02d" % idx[0]
        ch = {"no": no, "title": name, "range": rng,
              "summary": (deck.get("chapter_summaries") or {}).get(str(i), ""),
              "color": DEFAULT_PALETTE[CH_COLOR[i]]}
        out.append(ch)
    # 章节色跟随主题
    return out


def build(deck, deck_dir, out_pptx, do_render=False, do_validate=False, do_lint=True):
    course = deck["course"]
    pages = deck["pages"]
    th = dsl.Theme(load_palette(deck, deck_dir))
    for ch in chapter_meta(deck, pages):
        ch["color"] = getattr(th, CH_COLOR[int(ch["no"])])
    ctx = {
        "course": course,
        "assets": deck.get("assets", {}),
        "chapter_meta": chapter_meta(deck, pages),
    }
    work = os.path.join(deck_dir, "build")
    slides_dir = os.path.join(work, "slides")
    os.makedirs(slides_dir, exist_ok=True)

    srcs = []
    for i, p in enumerate(pages, 1):
        body = layouts.render(p, th, ctx)
        if p["layout"] == "cover":
            note = (p.get("notes") or "").replace("`", "'")
            txt = ("<Slide style={{ width: 1280, height: 720, padding: 0, position: 'relative', "
                   "background: '%s' }} notes={`%s`}>%s</Slide>" % (th.cover_bg, note, body))
        elif p["layout"] == "closing":
            note = (p.get("notes") or "").replace("`", "'")
            txt = ("<Slide style={{ width: 1280, height: 720, padding: 0, position: 'relative', "
                   "background: '%s' }} notes={`%s`}>%s</Slide>" % (th.cover_bg, note, body))
        else:
            ch = p.get("chapter") or 1
            txt = dsl.page(th, i, ch, p.get("section", ""), p.get("title", ""),
                           p.get("subtitle", ""), body, p.get("source", ""), p.get("notes", ""))
        f = os.path.join(slides_dir, "%02d.slide" % i)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(txt)
        srcs.append(f)

    manifest = {
        "course": course.get("name"),
        "pages": [{"no": i + 1, "layout": p["layout"], "chapter": p.get("chapter"),
                   "title": p.get("title", ""), "file": os.path.basename(f)}
                  for i, (p, f) in enumerate(zip(pages, srcs))],
        "palette": {k: getattr(th, k) for k in dsl.Theme.KEYS},
        "chapter_meta": ctx["chapter_meta"],
    }
    with open(os.path.join(work, "deck.manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    if os.path.exists(out_pptx):
        os.remove(out_pptx)
    run(["slidep", "create", out_pptx, "--width", "1280", "--height", "720"], cwd=deck_dir,
        capture=True)
    for i, f in enumerate(srcs):
        run(["slidep", "upsert-dsl", out_pptx, "--dsl-file", f,
             "--project-dir", deck_dir], cwd=deck_dir, capture=True)

    # 逐页 lint（几何自检：遮挡/溢出/对比度/包含关系），只读，可并发
    diags = []
    from concurrent.futures import ThreadPoolExecutor

    def _lint(i_f):
        i, f = i_f
        full = os.path.join(work, "lint_%02d.json" % (i + 1))
        try:
            p = subprocess.run([slidep_bin(), "lint", out_pptx, "--page-index", str(i),
                                "--dsl-file", f, "--project-dir", deck_dir,
                                "--full-output", full], cwd=deck_dir, capture_output=True, text=True)
            raw = p.stdout.strip()
            try:
                j = json.loads(raw.splitlines()[-1]) if raw else {}
            except Exception:
                j = {}
            if os.path.exists(full):
                try:
                    with open(full, encoding="utf-8") as fh:
                        j = json.load(fh)
                except Exception:
                    pass
            out = []
            for d in j.get("diagnostics", []):
                out.append(dict(d, page=i + 1))
            return out
        except Exception as e:
            return [{"page": i + 1, "code": "lint-error", "msg": str(e)[:200]}]

    if do_lint:
        with ThreadPoolExecutor(max_workers=4) as ex:
            for res in ex.map(_lint, list(enumerate(srcs))):
                diags.extend(res)
    lint_path = os.path.join(work, "lint.json")

    if do_render:
        os.makedirs(os.path.join(work, "renders"), exist_ok=True)
        for i in range(len(srcs)):      # 串行：截图共用同一个 pptx，并发会抢锁
            out_png = os.path.join(work, "renders", "%02d.png" % (i + 1))
            for attempt in (1, 2):
                try:
                    run(["slidep", "screenshot", out_pptx, "--page-index", str(i),
                         "--out", out_png], cwd=deck_dir, capture=True)
                    break
                except SystemExit:
                    if attempt == 2:
                        diags.append({"page": i + 1, "code": "render-failed",
                                      "msg": "截图失败，需手动检查该页"})

    with open(lint_path, "w", encoding="utf-8") as fh:
        json.dump(diags, fh, ensure_ascii=False, indent=2)

    report = {"pptx": out_pptx, "pages": len(srcs), "lint": diags}
    if do_validate:
        import validate_presentation as V
        report["validate"] = V.validate(out_pptx, course=course.get("name"),
                                        manifest=os.path.join(work, "deck.manifest.json"))
    return report


def slidep_bin():
    for name in ("slidep", "slidep.cmd", "slidep.exe"):
        p = shutil.which(name)
        if p:
            return p
    return "slidep"


def run(cmd, cwd=None, capture=False):
    if cmd and cmd[0] == "slidep":
        cmd = [slidep_bin()] + cmd[1:]
    p = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=True)
    if p.returncode != 0:
        msg = (p.stderr or p.stdout or "")[-800:]
        raise SystemExit("命令失败：%s\n%s" % (" ".join(cmd), msg))
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--no-lint", action="store_true")
    ap.add_argument("--no-validate", action="store_true")
    a = ap.parse_args()
    deck_path = os.path.abspath(a.deck)
    deck_dir = os.path.dirname(deck_path)
    with open(deck_path, encoding="utf-8") as f:
        deck = json.load(f)
    rep = build(deck, deck_dir, os.path.abspath(a.out), a.render,
                not a.no_validate, not a.no_lint)
    print(json.dumps({"pptx": rep["pptx"], "pages": rep["pages"],
                      "lint_issues": len(rep["lint"]),
                      "validate": rep.get("validate", {}).get("summary", {})},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
