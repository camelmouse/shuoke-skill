---
name: course-presentation-skill
description: 把一门高职课程的原始材料（人才培养方案、专业能力图谱、课程标准、授课计划、考核方案、教材封面）变成一份可直接上台的说课 PPTX。当用户说"做说课PPT""课程说课""说课课件""评审说课""教学能力比赛说课""调用说课Skill 制作《××》说课"时使用。内含材料检查、版本冲突核对、能力图谱映射、五章内容框架、26 个版式原型、教材封面驱动配色、逐页自动质检与可编辑 PPTX 生成。
compatibility: 需要 Python 3.10+（python-pptx、Pillow、python-docx）与 slidep CLI（WorkBuddy 内置）。缺 python-docx 时无法读取 .docx，改用 .md/.txt 材料或手工填课程事实表。
---

# 高职课程说课 PPT 生成

一套把"课程材料"变成"说课 PPTX"的可复用流程。**先查材料、再算内容、最后排版**，不允许拿到课程名就直接写页面。

设计语言固定（16:9、1280×720、五章通栏导航、非对称构图、能力关系图优先），**封面固定使用学校实景图 + 深色渐变**，配色由教材封面驱动，内容每门课重算。

## 内容生成的五条硬规则（第二轮升级，优先级高于版式技巧）

1. **专业主体先摆正**：三级关系永远是「专业主体 → 本课程 → 岗位应用」。健康管理是主体，口腔健康管理只是微专业应用方向；不得把基础课讲成方向课。岗位名称以人才培养方案与能力图谱为准，不扩大就业承诺。
2. **一条逻辑链贯穿全篇**：专业培养目标 → 岗位任务 → 专业能力 → 本课程承担的能力 → 教学目标 → 模块 → 课堂活动 → 学生成果 → 评价 → 岗位迁移。每一环能向前追溯；生成前先写 `career-map.json`（见 `references/career-mapping.md`），生成后逐环检查。
3. **不写口号，写事实**：禁止「一本教材打底」「三种工具各管一件事」「每个模块都有出口」这类对仗金句。标题写成教师在介绍课程的陈述句，回答"用了什么、谁做了什么、学生交了什么、依据在哪"。见下文文案规范。
4. **案例教学是教学法的主体**：优先真实企业/管理者事件，按「背景 → 冲突 → 学生先判断 → 揭示真实措施 → 结果与局限 → 回扣理论并迁移」六步展开。企业事实、公开表述、专家分析、教师推论、课堂模拟五类必须分开写。见 `references/teaching-methods.md`。
5. **图片要有证据身份**：先跑 `collect_assets.py` 建素材库；真实课堂照片、教材封面、平台截图、模拟界面、任务单、学生成果优先。没有真实截图就不放截图，不用 AI 生成虚构课堂与学生成果。图片旁写清"证明什么、不证明什么"。

另外为每门课建立可变的教学风格档案（见 `references/teaching-methods.md` 第 5 节），不得把《管理学基础》的案例教学、翻转课堂、六模块复制到别的课程。

---

## 触发后的第一件事：查材料，不出页面

用户只说"做一份《××》说课 PPT"时，**不要开始写内容**，按下面三步走：

1. 扫材料目录：

```bash
python scripts/inspect_materials.py <材料目录> --out <工作目录>/material-report.json
```

2. 读报告里的 `missing`、`conflicts`、`questions`，用一段话告诉用户：
   - 已确认的事实（课程名、学分、学时、专业、年级）
   - 缺哪些材料，分别影响哪几页
   - 有哪些字段在不同文件里不一致
3. 只问真正影响制作的问题，一次问完，并给默认建议（见 `references/input-checklist.md` 第 4 节）。

材料齐全（A1—A5 + B7 + B8）后才进入内容阶段；只齐 A2+A4 时只能出结构草案。

---

## 七阶段流程

| 阶段 | 做什么 | 产出 | 命令/文件 |
|---|---|---|---|
| 1 材料检查 | 扫描、分级、抽事实、找冲突；扫描图片/截图/学生成果 | `material-report.json`、`asset-library.json` | `inspect_materials.py`、`collect_assets.py` |
| 2 课程分析 | 岗位任务→专业能力→课程能力→任务→成果→证据；写教学逻辑映射表 | `profile.json`、`course-map.json/.md`、`career-map.json` | `build_course_map.py`、`references/career-mapping.md` |
| 3 五章规划 | 逐页大纲：页码/版式/标题/内容/备注；逐页指定素材 ID | `outline.md` 或对话内表格 | `references/content-framework.md` |
| 4 视觉设计 | 封面取色 → 主题令牌 → 每页选版式 → 素材落位 | `palette.json`、`deck.json` | `extract_cover_palette.py` |
| 5 生成 | render → slidep create/upsert | `build/slides/*.slide`、`.pptx` | `build_deck.py` |
| 6 质检 | 逐页 lint + 结构校验 + 内容质量检查 + 看渲染图 | `lint.json`、校验报告 | `build_deck.py --render`、`validate_presentation.py` |
| 7 交付 | 只给 PPTX + 简短说明（缺证与待确认项） | `.pptx` | — |

阶段 3 必须让用户看到大纲再往下做；用户已给完整大纲并说"直接生成"时跳过确认。

---

## 命令速查

```bash
# 1 材料清点（只读）
python scripts/inspect_materials.py 材料/ --out work/material-report.json

# 2 能力映射（校验来源与结构）
python scripts/build_course_map.py work/profile.json --register work/source-register.csv

# 3 封面取色（生成 palette.json）
python scripts/extract_cover_palette.py work/assets/cover.jpg --out work/palette.json
#    封面不可用且用户同意时：加 --fallback

# 4 生成（deck.json + palette.json + assets/）
python scripts/build_deck.py --deck work/deck.json --out work/《课程名》说课.pptx --render

# 5 只校验已有文件
python scripts/validate_presentation.py work/《课程名》说课.pptx \
  --manifest work/build/deck.manifest.json --course "课程名"
```

`build_deck.py` 会：生成 `.slide` 源码 → `slidep create` → 逐页 `upsert-dsl` → 逐页 `lint` → 可选逐页截图 → 可选结构校验。
`work/build/` 下留 `deck.manifest.json`（页—版式—章节对照）、`lint.json`、`renders/`。

---

## 结构：五章固定，内容重算

```
01 课程性质与定位   02 教学目标与内容   03 教学资源
04 教学设计与实施   05 存在问题与改革思路
```

- 五章顺序与含义固定；每章小标题、页数、模块数、案例必须按新课程重算。
- 页码由 `pages` 数组顺序决定；`chapter` 字段决定导航高亮；目录页码由引擎自动算，**不要手写**。
- 页数：22—24（≤32 学时）/ 26—28（约 48 学时）/ 28—30（≥64 学时），另加封面与目录。
- **不得**把参考课程的能力数量、模块数量、实训次数、翻转课堂案例照搬到别的课程。

详见 `references/content-framework.md`。

---

## 视觉：一套语言，26 个版式

画布 1280×720（=13.333×7.5 in），左右边距 53，正文区 186—648，页脚 660。
字号：主标题 40px(30pt)、卡片标题 26px(19.5pt)、正文 22px(16.5pt)、表格 20—21px、页脚 14px(10.5pt)。
红线：正文 ≥22px，卡片标题 ≥24px，只有页脚能到 14px；**放不下先删字再拆页，不缩字号**。

| 内容 | 版式 |
|---|---|
| 岗位阶梯、能力结构、课程位置 | `ladder`、`system-position` |
| 任务全景与筛选 | `task-grid`、`bridge` |
| 能力流程（不同几何节点） | `ability-flow` |
| 学情、目标、内容重构 | `learner`、`objectives`、`module-bars`、`matrix` |
| 清单类（实训、重难点） | `table` |
| 资源 | `book-resource`、`shots`、`cards3`、`resource-loop` |
| 实施与案例 | `timeline`、`case-questions`、`case-flow`、`case-outcomes` |
| 考核、特色 | `assessment`、`features` |
| 问题与改革 | `problems`、`reform`、`closing` |

同一章连续三页不得同一版式；全篇三栏卡片 ≤4 页。完整数据契约见 `references/layout-catalog.md`。

---

## 文案规范：替教师解释事实，不替教师提炼口号

页面优先回答六件事：用了什么教材/资源？教师具体做了什么？学生完成了什么任务？解决什么教学问题？如何判断学会了？对未来岗位有什么用？

**禁止的写法**：为了让标题像金句而强行对仗、比喻、排比；绝对化表述（全面实现、完全解决、精准赋能、全链条覆盖、全方位提升、每一项都、所有学生都）；把设计意图写成学生已获得的能力。

| 不推荐 | 推荐 |
|---|---|
| 一本教材打底，四类资源各管一段 | 课程以《管理学基础》第八版为主要教材，并结合企业案例、经营模拟和自编实训任务开展教学 |
| 三种工具，各管一件具体的事 | 学习通用于任务发布和成果提交，AI用于资料整理与情境模拟，教师自编任务单用于指导实训 |
| 把决策的后果压缩到一节课里发生 | 经营模拟让学生在一节课内完成多轮决策，并比较不同选择带来的经营结果 |
| 每个模块都要有一个能交出来的成果 | 各模块结合教学内容安排相应的练习或实训，并通过任务成果检查学习情况 |

标题允许朴素：`本课程主要支撑健康管理岗位中的组织协调与服务管理能力`、`通过企业案例理解不同管理者的决策方式`。`validate_presentation.py` 会对口号词、绝对化表述和"专业主体/微专业方向"比例做内容级检查。

---

## 封面：固定学校实景图 + 渐变

封面不读教材封面、不按课程换背景图。`scripts/layouts.py` 固定加载 `references/assets/school-cover.jpg`（学校拱门实景），叠三层渐变：整幅上深下透的压暗、左侧文字区渐变、底部承托渐变，渐变墨色由 `cover_bg` 压向近黑，保证任何课程配色下白字对比都 ≥7。

换学校只需替换这一张图（建议 16:9、≥1600×900），不要改代码；换图后重跑任意一份封面渲染确认对比度。`deck.json` 的 `assets.cover` 会被忽略，`assets.portrait` 仍用于汇报人头像。

---

## 配色：教材封面驱动

```bash
python scripts/extract_cover_palette.py 封面图 --out palette.json
```

规则：排除白底黑字与低饱和灰；主色取"识别度高且能撑住白字"的簇；辅色与主色色相距离 ≥22°；强调色优先取封面暖色，没有则用低饱和暖金；所有文字底色组合做 WCAG 校正（`muted` 对白 ≥4.6，白字压主色 ≥3.2）。
封面接近灰度时输出 `needs_manual_review: true`，先问用户，再决定是否用 `--fallback` 默认配色。

`deck.json` 里写 `"palette_file": "palette.json"`（相对 deck 所在目录），或直接内联 `palette` 对象。

---

## 质量闸门（不过不算完成）

1. `lint.json` 中 `severity=error` 必须为 0：文字重叠、遮挡、child 越界、文字溢出、对比度不足。
2. `validate_presentation.py` 的 `errors` 必须为 0，`warnings` 逐条看过：
   - 画布 1280×720
   - 无元素越界
   - 正文 ≥15pt（封面辅助 ≥12pt）
   - 无 `TODO/XXX/待补/{{}}`
   - 每页五个导航段齐全、恰好一个高亮且与 `chapter` 一致
   - 页码与页序一致
   - 无重复页、无图片比例异常
   - 每页有备注
3. 逐页看 `renders/*.png`（至少抽看：封面、目录、能力流程、矩阵、表格、案例、改革、结语）。
4. 内容自查（`references/evidence-rules.md` 第 7 节）：每个数字能指到文件位置；没有把计划写成已做；能力图谱标注了"建议版"；案例标了"改编"。
5. 内容质量检查（`validate_presentation.py` 的 `content-*` 项）：无口号式/绝对化文案；专业主体与微专业方向关系正确；能从模块追到学生成果、从成果追到评价；教学资源与实施章节有真实图片而不是纯文字；案例写清"学生先判断"和事实/分析分界。
6. 素材落位检查：逐页对照 `asset-library.json`，课件里出现的图片都能指到原始文件；教学资源与实施章节没有用示意图冒充真实证据。

---

## 异常处理

| 情况 | 处理 |
|---|---|
| 材料目录为空 | 只问课程名/专业/年级/课程性质/教材，不生成；说明至少需要哪些材料 |
| 缺专业能力图谱 | 用课程标准构建"建议版"，页面与页脚标注"课程组梳理，非学校正式发布" |
| 缺课程能力图谱 | 同上；`profile.json` 里 `official_course_ability_graph: false` |
| 缺教材封面 | 询问；用户同意后 `--fallback` 用默认配色，并在说明里注明"配色为默认" |
| 两文件学时/学分冲突 | 列冲突清单请用户确认，未确认前页面写不冲突的部分 |
| 无学情数据 | `learner` 只写课堂观察，`limit_note` 明写"未做问卷，不给比例" |
| 能力超过 7 项 | 合并相邻能力，不缩字号；仍超出则拆两页 |
| 表格超过 6 行 | 拆页或改 `cards3` |
| lint 报重叠 | 先删该页一行字或缩小卡片内文字量，再调 `data` 的条目数，**不要改字号** |
| `slidep` 不存在 | 提示需要 WorkBuddy 内置 slidep，或改用 `master-reference.pptx` 手工套版 |
| 文件被 PowerPoint 占用 | 关闭文件后重跑；不要写同名临时文件 |
| 生成中途失败 | 保留 `build/slides/*.slide`，修 `deck.json` 后重跑，不要手工改 pptx |

---

## 交付物

1. `《课程名》说课.pptx`——16:9、全文字可编辑、含备注。
2. 一句话到一段话的说明：页数、章节分布、用了哪些版式、缺证与待确认项。
3. 工作目录下的 `material-report.json`、`course-map.md`、`deck.json`、`palette.json`、`lint.json`、`renders/` 供复查。

不自动生成逐字稿、评分覆盖表、修改说明；用户明确要求时才做。

---

## 参考文件

| 文件 | 用途 |
|---|---|
| `references/master-reference.pptx` | 视觉母版（《管理学基础》说课 27 页），改版对照用 |
| `references/visual-design-system.md` | 画布、字号、配色、导航、图形、图片规范 |
| `references/layout-catalog.md` | 26 个版式的数据契约、容量、超量处理 |
| `references/content-framework.md` | 五章内容逻辑、标题写法、页数分配 |
| `references/evidence-rules.md` | 事实/已实施/建议/预期的区分与禁止编造清单 |
| `references/input-checklist.md` | 材料分级、缺失影响、冲突检查 |
| `references/scoring-rubric.md` | 通用说课评分模板与页面对应（本校标准优先） |
| `templates/` | 课程事实表、大纲、能力映射、来源台账模板 |
| `tests/` | 7 项验收测试与一份完整样例课程（`tests/fixtures/course_b`） |
