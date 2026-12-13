# -*- coding: utf-8 -*-
"""能力映射构建与溯源校验。

输入：course-profile.json（专业岗位/能力、课程能力、模块）、source-register.csv（来源台账）
输出：course-map.json、course-map.md
校验：每个课程能力必须有来源、必须挂在至少一项专业能力下；每个模块必须落到能力；
     能力名称与参考课程雷同时报警（防止把《管理学基础》的六项能力照搬）。
"""
import argparse
import csv
import json
import os
import sys

REF_ABILITY_NAMES = {"发现管理问题", "制定工作计划", "明确岗位分工",
                     "激励与带领团队", "协调沟通冲突", "检查与持续改进"}
DISCLAIMER = ("课程能力图谱为课程组依据专业能力图谱与课程标准梳理的建议版，"
              "不是学校正式发布的课程能力图谱。")
DISCLAIMER_OFFICIAL = "课程能力图谱采用学校正式发布的版本。"


def load_register(path):
    if not path or not os.path.exists(path):
        return {}
    out = {}
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rid = (row.get("id") or "").strip()
            if rid:
                out[rid] = row
    return out


def build(profile, register):
    errs, warns = [], []
    prof_abs = {a["id"]: a for a in profile.get("professional", {}).get("abilities", [])}
    course_abs = profile.get("course_abilities", [])
    modules = profile.get("modules", [])

    if not course_abs:
        errs.append("course_abilities 为空：至少需要一项课程能力")
    names = [a.get("name", "") for a in course_abs]
    if len(set(names)) != len(names):
        errs.append("课程能力名称重复：%s" % names)
    if len(course_abs) == 6 and set(names) == REF_ABILITY_NAMES:
        errs.append("六项能力与参考课程《管理学基础》完全一致：请按本课程材料重新提炼，不得照搬")
    if len(course_abs) > 8:
        warns.append("课程能力 %d 项，超过 8 项后一页流程图会挤，建议合并" % len(course_abs))

    for a in course_abs:
        srcs = a.get("sources", [])
        if not srcs:
            errs.append("课程能力「%s」没有来源编号" % a.get("name"))
        for s in srcs:
            if register and s not in register:
                warns.append("课程能力「%s」引用的来源 %s 不在 source-register.csv" % (a.get("name"), s))
        from_prof = a.get("from_prof", [])
        if not from_prof:
            errs.append("课程能力「%s」未挂到任何专业能力" % a.get("name"))
        for pid in from_prof:
            if pid not in prof_abs:
                errs.append("课程能力「%s」引用的专业能力 %s 不存在" % (a.get("name"), pid))
        if not a.get("task"):
            warns.append("课程能力「%s」缺少对应的教学任务（学生练什么）" % a.get("name"))

    covered = set()
    for m in modules:
        if not m.get("abilities"):
            errs.append("模块「%s」没有对应能力" % m.get("name"))
        covered.update(m.get("abilities", []))
    for a in course_abs:
        if a["id"] not in covered:
            warns.append("课程能力「%s」没有任何模块承载" % a.get("name"))

    total_h = sum(m.get("hours", 0) for m in modules)
    if profile.get("course", {}).get("hours") and total_h != profile["course"]["hours"]:
        warns.append("模块学时合计 %s ≠ 课程总学时 %s" % (total_h, profile["course"]["hours"]))

    official = bool(profile.get("official_course_ability_graph"))
    mapping = []
    for a in course_abs:
        mapping.append({
            "course_ability": a.get("name"),
            "from_prof": [prof_abs[p]["name"] if p in prof_abs else p for p in a.get("from_prof", [])],
            "task": a.get("task", ""),
            "outcome": a.get("outcome", ""),
            "evidence": a.get("evidence", ""),
            "sources": a.get("sources", []),
        })
    out = {
        "course": profile.get("course", {}).get("name"),
        "official": official,
        "disclaimer": DISCLAIMER_OFFICIAL if official else DISCLAIMER,
        "abilities": mapping,
        "modules": [{"name": m.get("name"), "hours": m.get("hours"),
                     "abilities": m.get("abilities", [])} for m in modules],
        "errors": errs, "warnings": warns,
        "traceable": all(a.get("sources") for a in course_abs) and not errs,
    }
    return out


def to_md(m):
    L = ["# 能力映射表：%s" % m["course"], "",
         "> %s" % m["disclaimer"], "",
         "| 专业能力 | 课程能力 | 学生任务 | 学习成果 | 评价证据 | 来源 |",
         "|---|---|---|---|---|---|"]
    for a in m["abilities"]:
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            "、".join(a["from_prof"]), a["course_ability"], a["task"], a["outcome"],
            a["evidence"], "、".join(a["sources"])))
    L += ["", "## 模块承载", "", "| 模块 | 学时 | 支撑能力 |", "|---|---|---|"]
    for md in m["modules"]:
        L.append("| %s | %s | %s |" % (md["name"], md["hours"], "、".join(md["abilities"])))
    if m["errors"]:
        L += ["", "## 阻断项", ""] + ["- " + e for e in m["errors"]]
    if m["warnings"]:
        L += ["", "## 提醒", ""] + ["- " + w for w in m["warnings"]]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("--register", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    with open(a.profile, encoding="utf-8") as f:
        profile = json.load(f)
    reg = load_register(a.register)
    m = build(profile, reg)
    out_json = a.out or os.path.join(os.path.dirname(os.path.abspath(a.profile)), "course-map.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    with open(os.path.splitext(out_json)[0] + ".md", "w", encoding="utf-8") as f:
        f.write(to_md(m))
    print(json.dumps({"out": out_json, "traceable": m["traceable"],
                      "errors": m["errors"], "warnings": m["warnings"]},
                     ensure_ascii=False, indent=2))
    sys.exit(1 if m["errors"] else 0)


if __name__ == "__main__":
    main()
