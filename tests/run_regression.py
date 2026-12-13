# -*- coding: utf-8 -*-
"""七项验收测试。对应 SKILL.md 第九部分。

用法：
  python tests/run_regression.py            # 用已有产物（若缺则自动生成）
  python tests/run_regression.py --no-build # 只跑不需要重新生成的项目

结果写入 tests/REPORT.md，退出码 1 表示有测试不通过。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
OUT = os.path.join(HERE, ".out")
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, SCRIPTS)

import extract_cover_palette as PAL
import inspect_materials as INS
import build_course_map as MAP
from PIL import Image

RESULTS = []


def rec(no, name, ok, detail):
    RESULTS.append({"no": no, "name": name, "ok": bool(ok), "detail": detail})
    print("[%s] %s %s" % ("PASS" if ok else "FAIL", no, name))
    if not ok:
        print("      " + str(detail)[:400])


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


# ------------------------------------------------------------------ T1
def t1_empty():
    d = tempfile.mkdtemp(prefix="t1_")
    try:
        r = INS.report(d)
        ok = (r["count"] == 0 and not r["ready_for_final"]
              and len(r["missing"]) >= 4 and r["questions"]
              and not any(f["kind"] for f in r["files"]))
        rec("T1", "空材料启动（只问不生成）", ok,
            "文件数=%d 缺失=%d 待问=%d" % (r["count"], len(r["missing"]), len(r["questions"])))
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ T2
def t2_partial():
    import docx
    d = tempfile.mkdtemp(prefix="t2_")
    try:
        doc = docx.Document()
        doc.add_paragraph("专业人才培养方案（测试）")
        doc.add_paragraph("《健康服务营销》 2 学分 32 学时 2026 级健康管理专业")
        doc.save(os.path.join(d, "人才培养方案.docx"))
        doc2 = docx.Document()
        doc2.add_paragraph("课程标准（测试）")
        doc2.add_paragraph("课程名称：健康服务营销　学分：2　学时：32")
        doc2.save(os.path.join(d, "课程标准.docx"))
        r = INS.report(d)
        names = [m["item"] for m in r["missing"]]
        ok = ("talent_plan" not in names and "course_standard" not in names
              and "prof_ability" in names and "textbook" in names
              and any("建议版" in m["impact"] for m in r["missing"])
              and r["facts"].get("hours") == "32")
        rec("T2", "部分材料启动（指出缺件与影响）", ok,
            "已识别=%s 缺失=%s 学时=%s" % (sorted(r["present"]), names, r["facts"].get("hours")))
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ T3
def t3_missing_course_graph():
    prof = json.load(open(os.path.join(FIX, "course_b", "profile.json"), encoding="utf-8"))
    reg = MAP.load_register(os.path.join(FIX, "course_b", "source-register.csv"))
    m = MAP.build(prof, reg)
    ok1 = (m["official"] is False and "不是学校正式发布" in m["disclaimer"]
           and m["traceable"] and not m["errors"])
    # 照搬参考课程六项能力必须被拒绝
    bad = {"course": {"name": "X", "hours": 32},
           "course_abilities": [{"id": "K%d" % i, "name": n, "from_prof": ["P1"], "sources": ["S1"]}
                                for i, n in enumerate(["发现管理问题", "制定工作计划", "明确岗位分工",
                                                       "激励与带领团队", "协调沟通冲突", "检查与持续改进"])],
           "modules": [{"name": "M", "hours": 32, "abilities": ["K1"]}]}
    m2 = MAP.build(bad, {})
    ok2 = any("参考课程" in e for e in m2["errors"])
    rec("T3", "缺课程能力图谱→建议版并标注；照搬六项能力被拒", ok1 and ok2,
        "disclaimer=%s traceable=%s 拒绝照搬=%s" % (m["disclaimer"][:20], m["traceable"], ok2))


# ------------------------------------------------------------------ T4
def t4_palette():
    a = PAL.build_palette(Image.open(os.path.join(FIX, "cover_a.png")))
    b = PAL.build_palette(Image.open(os.path.join(FIX, "cover_b.png")))
    ha, hb = PAL.rgb(a["primary"]), PAL.rgb(b["primary"])
    import colorsys
    h_a = colorsys.rgb_to_hls(*[c / 255.0 for c in ha])[0] * 360
    h_b = colorsys.rgb_to_hls(*[c / 255.0 for c in hb])[0] * 360
    dist = min(abs(h_a - h_b), 360 - abs(h_a - h_b))
    keys_ok = set(PAL.PALETTE_KEYS) <= set(a) and set(PAL.PALETTE_KEYS) <= set(b)
    contrast_ok = (a["checks"]["muted_on_white"] >= 4.5 and b["checks"]["muted_on_white"] >= 4.5
                   and a["checks"]["white_on_primary"] >= 3.0 and b["checks"]["white_on_primary"] >= 3.0)
    ok = dist > 40 and contrast_ok and keys_ok
    rec("T4", "两本不同主色封面的动态配色", ok,
        "A=%s B=%s 色相距离=%.0f° muted对比=%.1f/%.1f"
        % (a["primary"], b["primary"], dist, a["checks"]["muted_on_white"], b["checks"]["muted_on_white"]))


# ------------------------------------------------------------------ T5/T7 依赖产物
def ensure_deck(build=True):
    pptx = os.path.join(OUT, "course_b.pptx")
    if build or not os.path.exists(pptx):
        os.makedirs(OUT, exist_ok=True)
        r = run([sys.executable, os.path.join(SCRIPTS, "build_deck.py"),
                 "--deck", os.path.join(FIX, "course_b", "deck.json"),
                 "--out", pptx, "--render"], cwd=ROOT)
        if r.returncode != 0:
            print(r.stdout[-800:], r.stderr[-400:])
    return pptx


def t5_structure(build):
    pptx = ensure_deck(build)
    from pptx import Presentation
    prs = Presentation(pptx)
    texts = []
    for s in prs.slides:
        for sh in s.shapes:
            if sh.has_text_frame:
                texts.append(sh.text_frame.text)
    body = "\n".join(texts)
    deck = json.load(open(os.path.join(FIX, "course_b", "deck.json"), encoding="utf-8"))
    prof = json.load(open(os.path.join(FIX, "course_b", "profile.json"), encoding="utf-8"))
    n_mod = len(prof["modules"])
    ok = (len(prs.slides) == len(deck["pages"]) and n_mod == 4
          and "翻转课堂" not in body and "六项能力" not in body
          and "健康服务营销" in body and "管理学基础" not in body)
    rec("T5", "不同课程结构（4 模块 / 5 能力，不套用参考课程）", ok,
        "页数=%d/%d 模块=%d 含翻转课堂=%s" % (len(prs.slides), len(deck["pages"]), n_mod,
                                          "翻转课堂" in body))


def t6_truthfulness():
    deck = json.load(open(os.path.join(FIX, "course_b", "deck.json"), encoding="utf-8"))
    s = json.dumps(deck, ensure_ascii=False)
    pct = re.findall(r"\d+(?:\.\d+)?%", s)
    allowed = {"20%", "50%", "10%", "100%", "40%", "60%", "35%"}
    bad_pct = [p for p in pct if p not in allowed]
    words = ["显著提升", "提升了", "优秀率", "获奖", "达标率", "满意度达"]
    hits = []
    for w in words:
        for mm in re.finditer(w, s):
            ctx = s[max(0, mm.start() - 8):mm.start()]
            if not re.search(r"不写|不含|不得|未|避免|没有|不将", ctx):
                hits.append(w)
    learner = [p for p in deck["pages"] if p["layout"] == "learner"][0]["data"]
    ok = (not bad_pct and not hits and "未做前测" in learner["limit_note"]
          and any("计划" in str(p) or "未取得" in str(p) for p in deck["pages"]))
    rec("T6", "内容真实性（无编造比例/成效）", ok,
        "百分比=%s 违规词=%s 学情边界=%s" % (pct, hits, learner["limit_note"][:24]))


def t7_quality(build):
    import validate_presentation as V
    pptx = ensure_deck(build)
    man = os.path.join(FIX, "course_b", "build", "deck.manifest.json")
    rep = V.validate(pptx, course="健康服务营销", manifest=man)
    lint = json.load(open(os.path.join(FIX, "course_b", "build", "lint.json"), encoding="utf-8"))
    errs = [x for x in lint if x.get("severity") == "error"]
    ok = rep["summary"]["errors"] == 0 and not errs and rep["pages"] >= 20
    rec("T7", "PPT 质量（越界/字号/导航/占位/重复页/lint）", ok,
        "结构校验=%s lint错误=%d" % (rep["summary"], len(errs)))
    return rep, lint


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    t1_empty()
    t2_partial()
    t3_missing_course_graph()
    t4_palette()
    t5_structure(not a.no_build)
    t6_truthfulness()
    rep, lint = t7_quality(not a.no_build)

    passed = sum(1 for x in RESULTS if x["ok"])
    lines = ["# 验收测试结果", "",
             "共 %d 项，通过 %d 项。样例课程：《健康服务营销》（测试夹具，非真实课程）。" % (len(RESULTS), passed),
             "", "| # | 测试 | 结果 | 说明 |", "|---|---|---|---|"]
    for x in RESULTS:
        lines.append("| %s | %s | %s | %s |" % (x["no"], x["name"],
                                                "通过" if x["ok"] else "**不通过**",
                                                str(x["detail"]).replace("|", "/")[:160]))
    lines += ["", "结构校验：%s；lint 错误 %d 条。" % (rep["summary"],
                 len([x for x in lint if x.get("severity") == "error"]))]
    with open(os.path.join(HERE, "REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n%d/%d passed" % (passed, len(RESULTS)))
    sys.exit(0 if passed == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
