# 使用说明（course-presentation-skill）

一套把课程材料变成说课 PPTX 的 Skill。已安装在 `~/.workbuddy/skills/course-presentation-skill`，
在对话里说"调用说课 Skill，做《××》说课 PPT"即可触发。

## 三步上手

**1. 把材料放进一个目录**

```
我的课程/
  人才培养方案.docx
  课程标准.docx
  专业能力图谱.pdf
  授课计划.docx
  考核方案.docx
  教材封面.jpg
```

**2. 让 Skill 清点材料**

```bash
python scripts/inspect_materials.py 我的课程/ --out work/material-report.json
```
它会告诉你：认出了哪些材料、缺哪些、缺了影响哪几页、哪些字段互相打架。

**3. 填三份 JSON，然后生成**

| 文件 | 内容 | 从哪来 |
|---|---|---|
| `work/profile.json` | 课程事实 + 专业能力 + 课程能力 + 模块 | 照 `templates/course-profile.json` 填，值必须来自材料 |
| `work/palette.json` | 配色令牌 | `python scripts/extract_cover_palette.py 教材封面.jpg --out work/palette.json` |
| `work/deck.json` | 逐页内容（版式 + 文案 + 备注） | 照 `templates/slide-outline.json` 与 `references/layout-catalog.md` 写 |

```bash
python scripts/build_deck.py --deck work/deck.json --out "work/《课程名》说课.pptx" --render
```

生成的 `work/build/` 里有：`slides/*.slide`（可编辑源码）、`deck.manifest.json`（页—版式—章节）、
`lint.json`（几何自检）、`renders/*.png`（逐页截图）。

## 常用命令

```bash
# 能力映射校验（来源是否可追溯、有没有照搬参考课程）
python scripts/build_course_map.py work/profile.json --register work/source-register.csv

# 已有文件单独体检
python scripts/validate_presentation.py "work/《课程名》说课.pptx" \
  --manifest work/build/deck.manifest.json --course "课程名"

# 七项验收测试（含样例课程完整生成）
python tests/run_regression.py
```

## 它会守住的几条线

- 材料没查清不出页面；缺核心材料只出结构草案。
- 五章顺序固定，但能力数量、模块数量、案例必须按新课程重算，不套用参考课程。
- 配色来自教材封面；封面不可用时先问，同意后才用默认色。
- 封面固定为学校实景图（`references/assets/school-cover.jpg`）+ 深色渐变，不随课程换背景；换学校只换这一张图。
- 正文 ≥16.5pt，主标题 30pt，导航 16.5pt；放不下先删字、再拆页，不缩字号。
- 每页都有五章导航、页码、备注；全部文字可编辑，无整页截图。
- 不编造比例、次数、获奖、成效；能力图谱若为课程组梳理，页面上必须标注"非学校正式发布"。

## 交付

`《课程名》说课.pptx` + 一段说明（页数、章节分布、缺证与待确认项）。
逐字稿、评分覆盖表等附加文件只在明确要求时生成。

## 目录

```
SKILL.md                    触发条件与七阶段流程
references/                 设计系统、版式目录、内容框架、真实性规则、材料清单、评分模板、视觉母版
scripts/                    五个可执行脚本 + 版式引擎（dsl.py / layouts.py）
templates/                  课程事实表、大纲、能力映射、来源台账
tests/                      七项验收测试、样例课程 course_b、REPORT.md
```
