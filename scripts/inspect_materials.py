# -*- coding: utf-8 -*-
"""材料清点：只读扫描目录，分级、抽事实、找冲突，输出缺件影响。

用法：
  python inspect_materials.py 材料目录 --out material-report.json [--json]
绝不修改材料文件。
"""
import argparse
import json
import os
import re
import sys

EXTS = {".docx": "word", ".doc": "word", ".pdf": "pdf", ".xlsx": "sheet", ".xls": "sheet",
        ".pptx": "slides", ".ppt": "slides", ".png": "image", ".jpg": "image",
        ".jpeg": "image", ".webp": "image", ".md": "text", ".txt": "text", ".csv": "text"}

# 关键词 → (材料编号, 层级, 名称)
KINDS = [
    ("scoring_rubric", "A", "学校说课评分标准", ["评分标准", "说课评分", "评价表", "rubric", "评分表"]),
    ("talent_plan", "A", "专业人才培养方案", ["人才培养方案", "人培", "培养方案"]),
    ("prof_ability", "A", "专业能力图谱", ["专业能力图谱", "岗位能力", "能力谱图", "能力图谱"]),
    ("course_standard", "A", "课程标准 / 教学大纲", ["课程标准", "教学大纲", "课标", "大纲"]),
    ("course_ability", "B", "课程能力图谱", ["课程能力图谱", "课程能力"]),
    ("teaching_plan", "B", "授课计划", ["授课计划", "教学进度", "授课进度", "教学计划"]),
    ("assessment_plan", "B", "考核评价方案", ["考核方案", "考核评价", "评价方案", "考核办法"]),
    ("textbook", "B", "教材（封面 / 目录 / PDF）", ["教材", "课本", "目录"]),
    ("learning_survey", "C", "学情调查 / 前测 / 观察", ["学情", "前测", "问卷", "观察", "调查"]),
    ("resources", "C", "教学资源 / 实训任务书", ["资源", "实训任务书", "任务书", "平台", "截图"]),
    ("student_work", "C", "学生作品 / 课堂照片", ["作品", "作业", "照片", "课堂"]),
    ("achievements", "C", "教学特色 / 改革成果", ["特色", "成果", "获奖", "改革", "创新"]),
]

IMPACT = {
    "scoring_rubric": "五章结构与自检项对不上学校口径，只能按通用说课逻辑组织",
    "talent_plan": "岗位定位、课程体系位置、先修后续课程无法核实，第一章只能写通用表述",
    "prof_ability": "第一章能力图谱失去来源，只能依据课程标准做「建议版」并标注",
    "course_standard": "教学目标、模块划分、学时分配无法核实，第二章内容不可信",
    "course_ability": "需构建课程能力图谱建议版，并在页面与备注中标注非学校正式发布",
    "teaching_plan": "实施流程与课时分配只能按课程标准推断，不能写具体周次",
    "assessment_plan": "考核结构页只能写原则，无法给出权重与评分主体",
    "textbook": "教材章节与模块重构缺少对应关系，第三章教材页只能放通用信息",
    "learning_survey": "学情页只能写课堂观察，不得出现任何统计比例",
    "resources": "第三章资源页只能用自建任务单占位，不能声称已投入使用",
    "student_work": "第四章现场与成果页缺少真实图片，只能留占位框",
    "achievements": "特色创新页最多写设计意图，不得写成已取得成效",
}

RE_COURSE = re.compile(r"《([^》]{2,30})》")
RE_CREDIT = re.compile(r"学分[：:]\s*(\d+(?:\.\d+)?)")
RE_CREDIT2 = re.compile(r"(\d+(?:\.\d+)?)\s*学分")
RE_HOURS = re.compile(r"学时[：:]\s*(\d{1,4})")
RE_HOURS2 = re.compile(r"(\d{1,4})\s*学时")
RE_MAJOR = re.compile(r"(\d{4}\s*级[^\s，。；、]{2,30}(?:专业|方向|班))")


def _field(t, primary, secondary):
    m = primary.search(t) or secondary.search(t)
    return m.group(1).strip() if m else None


def read_docx(path):
    try:
        import docx
    except Exception:
        return ""
    try:
        d = docx.Document(path)
    except Exception:
        return ""
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            parts.append(" ".join(c.text for c in row.cells))
    return "\n".join(parts)


def text_of(path, kind):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return read_docx(path)
    if ext in (".md", ".txt", ".csv"):
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception:
            return ""
    return ""


def classify(name):
    low = name.lower()
    for key, tier, label, kws in KINDS:
        for kw in kws:
            if kw.lower() in low:
                return key, tier, label
    return None, "C", ""


def scan(root):
    files = []
    for dirpath, _, names in os.walk(root):
        if any(x in dirpath for x in (".git", "__pycache__", ".cache")):
            continue
        for n in sorted(names):
            if n.startswith("~$") or n.startswith("."):
                continue
            ext = os.path.splitext(n)[1].lower()
            if ext not in EXTS:
                continue
            p = os.path.join(dirpath, n)
            key, tier, label = classify(n)
            item = {"path": os.path.relpath(p, root), "name": n, "ext": ext,
                    "type": EXTS[ext], "tier": tier, "kind": key, "label": label,
                    "size": os.path.getsize(p)}
            if key is None and EXTS[ext] == "image":
                try:
                    from PIL import Image
                    with Image.open(p) as im:
                        r = im.size[0] / float(im.size[1])
                    if 0.60 <= r <= 0.85:
                        item["kind"] = "textbook"
                        item["tier"] = "B"
                        item["label"] = "教材封面（按比例推测）"
                except Exception:
                    pass
            files.append(item)
    return files


def facts_from(files, root):
    facts, sources = {}, {}
    for f in files:
        if f["type"] not in ("word", "text"):
            continue
        t = text_of(os.path.join(root, f["path"]), f["kind"])
        if not t:
            continue
        for key, val in (("course_name", (RE_COURSE.match(t) or RE_COURSE.search(t))),
                         ("credits", _field(t, RE_CREDIT, RE_CREDIT2)),
                         ("hours", _field(t, RE_HOURS, RE_HOURS2)),
                         ("major", RE_MAJOR.search(t))):
            if not val:
                continue
            v = val.group(1).strip() if hasattr(val, "group") else str(val).strip()
            if key == "course_name" and ("管理" in v or "基础" in v) and f["kind"] not in (
                    "course_standard", "teaching_plan", "assessment_plan", "talent_plan"):
                continue
            facts.setdefault(key, []).append({"value": v, "file": f["path"]})
            sources.setdefault(key, []).append(f["path"])
    conflicts = []
    for k, vals in facts.items():
        uniq = sorted({v["value"] for v in vals})
        if len(uniq) > 1:
            conflicts.append({"field": k, "values": vals})
    return ({k: sorted({v["value"] for v in vals})[0] for k, vals in facts.items()},
            conflicts)


def report(root):
    files = scan(root)
    present = {}
    for f in files:
        if f["kind"]:
            present.setdefault(f["kind"], []).append(f["path"])
    missing = []
    for key, tier, label, _ in KINDS:
        if key not in present:
            missing.append({"item": key, "label": label, "tier": tier, "impact": IMPACT[key]})
    facts, conflicts = facts_from(files, root)
    has_cover = any(f["kind"] == "textbook" and f["type"] == "image" for f in files)
    questions = []
    for m in missing:
        if m["tier"] == "A":
            questions.append("缺少《%s》：%s。请补充，或明确同意按建议版处理。" % (m["label"], m["impact"]))
    if not has_cover:
        questions.append("缺少教材封面图片：无法提取主题色。请补充封面，或同意使用默认配色。")
    return {"dir": os.path.abspath(root), "count": len(files), "files": files,
            "present": present, "missing": missing, "facts": facts,
            "conflicts": conflicts, "has_cover_image": has_cover,
            "questions": questions,
            "ready_for_structure": all(k in present for k in
                                       ("talent_plan", "course_standard", "prof_ability")),
            "ready_for_final": not [m for m in missing if m["tier"] in ("A", "B")]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if not os.path.isdir(a.dir):
        raise SystemExit("目录不存在：%s" % a.dir)
    r = report(a.dir)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(s)
    print(s)


if __name__ == "__main__":
    main()
