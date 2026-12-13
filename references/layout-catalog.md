# 版式目录（26 个原型）

每页在 `deck.json` 里写 `layout` 与 `data`。引擎按 `data` 里的条目数自动算间距，**不要手写坐标**。
下面是每个版式的数据契约、容量上限、超量处理策略。

通用字段（所有正文页）：

```json
{"layout": "...", "chapter": 1, "section": "1.4 课程能力图谱",
 "title": "页面主标题（写成一句结论）", "subtitle": "一行补充",
 "source": "来源：《…》…", "notes": "讲稿要点（进备注，不上页面）",
 "data": { }}
```

---

## 1. `cover` 视觉封面

`data`: `meta`（两行，课程属性 + 对象）、`title_lines`（默认「《课程名》/课程说课」）、`tagline`、`presenter`、`date`、`foot`
课程级字段从 `course` 读：`org_lines`、`type_line`、`hours_line`、`tagline`、`presenter`、`date`、`cover_foot`。
配图：背景固定为 `references/assets/school-cover.jpg`（学校实景）+ 三层渐变，**不读教材封面**；`assets.portrait` 为可选汇报人头像。图片缺失时降级为深色渐变 + 两个低透明圆形。

## 2. `agenda` 五章目录

`data`: `hint`、`audience`。章节名与页码由 `chapter` 自动算，不要手写页码。

## 3. `ladder` 岗位阶梯与能力结构

```json
"data": {"kicker": "岗位进阶三级：从…到…",
  "levels": [{"label": "高级岗位　毕业 8—10 年", "value": "岗位名"}, …3 条，从高到低],
  "capabilities": [{"name": "专业技术能力", "items": "A · B"},
                   {"name": "岗位发展能力", "items": "C · D", "highlight": true, "note": "↑ 本课程直接承载"}],
  "note": "一句话结论"}
```
容量：3 级 + 3 类。超量：合并同类能力，不缩字号。

## 4. `task-grid` 岗位任务高亮

```json
"data": {"kicker": "岗位方向（附件 2）",
  "directions": [{"name": "方向一", "range": "任务 1—6"}, …最多 3],
  "tasks": [{"no": 1}, {"no": 6, "hot": true}, …最多 18],
  "hot_box": {"title": "本课程直接支撑的 4 项", "items": ["任务 6　…"], "foot": "→ 下一页放大"},
  "note": "一句话结论"}
```
容量：3 行 × 6 列。超量：合并方向或只列与管理相关的任务。

## 5. `bridge` 岗位任务→课程能力桥

```json
"data": {"column_labels": ["① 全谱图", "② 放大这 N 项", "③ 课程承担的训练"],
  "overview": {"title": "本课程直接支撑的 4 项", "hot": [6, 16, 17, 18], "rest": "其余 14 项：…\n由技术课承担"},
  "zoom": [{"title": "任务 6　体检业务台账", "meta": "知识 6.1 · 技能 6.2 · 素养 6.3"}, …最多 5],
  "abilities": {"label": "六项基础训练", "items": ["…"], "foot": "用六次实训来练"},
  "note": "一句话结论"}
```
超量：`zoom` 超过 5 项说明筛得不够，回到"哪几项真正由本课程承担"重选。

## 6. `ability-flow` 能力流程（多几何节点）

```json
"data": {"stages": [{"name": "发现管理问题", "example": "两行例子"}, …4—7 项],
  "loop_note": "↺ 结果回到下一步…", "statement": "一句话结论", "disclaimer": "说明：非学校正式发布图谱"}
```
节点几何按顺序循环：圆 → 斜切 → 阶梯 → 菱形 → 叠框 → 虚线环。**不要改成统一矩形。**
能力名 6—7 字最佳（190px 宽 26px 字）；例子每行 ≤ 7 字，两行。
超过 7 项：合并相邻能力，或拆成两页（前半流程 + 后半流程），不要缩字。

## 7. `system-position` 课程体系位置

`data`: `top`（培养目标条）、`left`/`center`/`right`（三个课程块）、`bottom`（岗位应用条）、`notes`（两行：承接与衔接）

## 8. `course-facts` 课程性质与开课事实

`data`: `big`（`value`、`unit`、`lines`）、`rows`（6—7 条 `k`/`v`）、`closing`（一句话定位）

## 9. `learner` 学情与教学起点

`data`: `kicker`、`observations`（3 条 `tag`/`text`）、`start_title`、`start_points`（3—4 条）、`limit_title`、`limit_note`
**没有前测数据时，`limit_note` 必须写明"未做问卷/只写观察，不给比例"。**

## 10. `objectives` 目标—能力—证据

`data`: `headers`（4 列）、`rows`（3—4 条：`dim`/`text`/`abilities`/`evidence`）、`note`
`text` 控制在 34 字内（两行）。超量：把"了解/熟悉"改写成可观察动作，或拆到两页。

## 11. `module-bars` 模块与学时重构

```json
"data": {"modules": [{"name": "模块一", "hours": 8}, …3—8],
  "book": {"title": "教材与章节", "chapters": ["第一章 …"], "foot": "按模块重组"},
  "note1": "合计 48 学时，与课程标准一致。", "note2": "实训嵌入…"}
```
条形长度按学时严格成比例。`note1` 应写"合计 = 总学时"这一事实，避免被追问。

## 12. `matrix` 模块×能力矩阵

`data`: `corner`、`cols`（能力名，最多 8）、`rows`（`name` + `marks`，最多 8）、`legend`、`note`
符号统一 `●`/`○`/空。行全空或列全空都说明结构有问题，应在 `note` 里自查说明。

## 13. `table` 通用表格（实训安排、重难点、任何行列内容）

```json
"data": {"headers": ["序号","实训任务","对应能力","成果与评分"],
  "widths": [90, 400, 280, 404], "rows": [["①","…","…","…"]],
  "note": "四次实训各按百分制评分、等权折算后乘 35%"}
```
`widths` 会等比缩放到 1174。行高由行数自动算；超过 6 行改用两页或改成 `cards3`。
单元格文字 ≤ 20 字（两行），超量优先删修饰词。

## 14. `book-resource` 教材与资源体系

`data`: `book`（`img`、`title`、`meta` 4 行）、`cards`（3 条 `title`/`lines` 最多 2 行）、`note`
无书封图片：删掉 `img`，引擎自动改为文字卡。

## 15. `shots` 资源截图

`data`: `shots`（2—4 条 `label`/`img`/`caption`）、`tags`（状态标签）、`note`
图注必须写"这张图证明什么"。缺图时不要用假截图，改用 `cards3`。

## 16. `cards3` 三栏卡片

`data`: `cards`（3 条 `title`/`tag`/`lines` 3 行/`foot`）、`note`
三栏卡片每章最多 2 页，不得全篇都是三栏。

## 17. `resource-loop` 资源与教学环节

`data`: `columns`（课前/课中/课后，各 3—5 条）、`note`

## 18. `timeline` 实施流程与时间分配

```json
"data": {"steps": [{"no":"①","title":"课前预判","text":"看微课"}, …最多 6],
  "bar_title": "一次 90 分钟课时的时间分配",
  "segments": [{"label":"回看 10′","minutes":10}, …],
  "note": "四段共 90 分钟",
  "band": {"small": "小字前提", "big": "一句结论"}}
```
`minutes` 决定条宽，必须写真实分钟数并让合计等于课时。

## 19. `case-questions` 重点案例四问

`data`: `kicker`、`questions`（4 条 `q`/`a`）、`note`、`band`
四问固定：任务是什么 / 为什么选它 / 教师怎么组织 / 怎么评价。

## 20. `case-flow` 案例流程与成果

`data`: `steps`（4—5 条）、`outcomes`（3 条 `title`/`lines`）、`note`

## 21. `case-outcomes` 现场与三层成果

`data`: `shots`（最多 2 张 `img`/`caption`）、`layers`（3 条 `title`/`text`）、`note`
用于真实课堂照片；无照片改用 `case-flow`。

## 22. `assessment` 考核评价结构

`data`: `kicker`、`segments`（`label`/`percent`，合计 100）、`details`（3 条）、`note`、`band`
百分比条严格按比例。写权重时必须避免"六项各占 35%"这类口径错误。

## 23. `features` 教学特色（≤3）

`data`: `items`（3 条 `title`/`layers`（做法/证据/效果）/`limit`）、`note`
`limit` 必填，用来写局限，避免只讲优点。

## 24. `problems` 问题诊断

`data`: `items`（3 条 `title`/`symptom`/`cause`/`evidence`）、`note`
`evidence` 写证据来源；没有统计就写"未做统计，只记录现象"。

## 25. `reform` 改革措施与闭环

`data`: `headers`、`widths`、`rows`（`problem`/`measure`/`timing`/`evidence`）、`loop`（4 个短词）、`loop_note`、`note`
`timing` 必须写"何时/在什么条件下"，未实施的写"计划"。

## 26. `closing` 结语

`data`: `big`、`sub`、`points`（3—4 条）、`foot`
回到学生成长与岗位能力，不总结评分标准。

---

## 版式选择规则

1. **关系**（岗位—能力—课程）用 `ladder` / `bridge` / `ability-flow` / `system-position`，不要用表格。
2. **结构**（模块、学时、矩阵）用 `module-bars` / `matrix`。
3. **清单**（任务、实训、重难点）用 `table`；超过 6 行拆页。
4. **证据**（截图、作品、照片）用 `shots` / `case-outcomes`，图注写"证明什么"。
5. **过程**（实施、案例）用 `timeline` / `case-flow`。
6. **问题—措施**用 `problems` + `reform`，成对出现，不要只讲问题。
7. 同一章连续三页不得使用同一版式；全篇三栏卡片不超过 4 页。

---

## 数据写法补充

- `ability-flow` 的 `example` 用 `\n` 断行，每行 ≤7 字。
- `closing` 的 `big` 可以写成字符串（自动断行）或字符串数组（手动断行，推荐 2 行、每行 ≤ 14 字）。
- 任何 `lines` 字段都是数组，每项一行；单行超过版心宽度会自动折行，但会破坏节奏，宁可自己断。
