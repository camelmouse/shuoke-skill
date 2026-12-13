# -*- coding: utf-8 -*-
"""扫描材料目录，建立可追溯的图片/实物素材资产库。只读，不修改素材。"""
import argparse, json, os, re

EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
RULES = [
    ("textbook", ("cover", "book", "教材", "书封", "封面"), "教材与参考书", "book-resource"),
    ("simulation", ("game", "模拟", "kingdom", "store", "plan", "market", "minister", "score", "console", "经营", "王国"), "经营/游戏模拟", "shots/cards3"),
    ("classroom", ("cls_", "class", "课堂", "汇报", "report", "screen"), "课堂教学照片", "shots"),
    ("platform", ("xuexi", "learn", "平台", "学习通", "lms", "submit"), "教学平台截图", "cards3/shots"),
    ("task_sheet", ("任务单", "task", "量表", "rubric", "评分", "score_sheet"), "任务单与评价量表", "table/cards3"),
    ("student_work", ("学生", "作业", "成果", "作品", "assignment", "work"), "学生成果", "shots"),
]


def classify(name):
    low = name.lower()
    for key, kws, label, layout in RULES:
        if any(k.lower() in low for k in kws):
            return key, label, layout
    return "other", "其他图片", "按内容判断"


def scan(root):
    items = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not d.startswith(".") and d not in ("node_modules", "__pycache__")]
        for f in fns:
            ext = os.path.splitext(f)[1].lower()
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            try:
                size = os.path.getsize(p)
            except OSError:
                size = 0
            if ext in EXTS:
                kind, label, layout = classify(f)
                items.append({"id": "IMG%02d" % (len(items) + 1), "path": rel, "kind": kind,
                              "label": label, "suggested_layout": layout, "bytes": size,
                              "verified": False, "used_pages": []})
            elif ext in (".docx", ".doc", ".pdf", ".md", ".txt", ".xlsx", ".csv"):
                items.append({"id": "DOC%02d" % (len([x for x in items if x["id"].startswith("DOC")]) + 1),
                              "path": rel, "kind": "document", "label": "文档材料",
                              "suggested_layout": "", "bytes": size, "verified": False, "used_pages": []})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", help="材料目录")
    ap.add_argument("--out", default="asset-library.json")
    a = ap.parse_args()
    items = scan(a.root)
    by_kind = {}
    for it in items:
        by_kind.setdefault(it["kind"], []).append(it["id"])
    rep = {"root": os.path.abspath(a.root), "items": items,
           "by_kind": by_kind,
           "missing": [k for k, *_ in RULES if k not in by_kind],
           "note": "图片必须人工核对内容与来源；verified 默认 false，核实后再置 true。"}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print("素材 %d 项（图片 %d），分类：%s" %
          (len(items), sum(1 for i in items if i["path"].lower().endswith(tuple(EXTS))),
           ", ".join("%s=%d" % (k, len(v)) for k, v in by_kind.items())))
    print("缺失类别：", ", ".join(rep["missing"]) or "无")
    print("已写", a.out)


if __name__ == "__main__":
    main()
