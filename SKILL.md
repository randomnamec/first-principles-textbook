---
name: first-principles-textbook
description: >-
  Reverse-engineer any AI-generated project, codebase, bioinformatics pipeline
  (such as nf-core), medical study, quantitative finance strategy, investment
  model, or mathematical topic into a multi-chapter, zero-prerequisite,
  American-textbook-style (Alberts / Pevzner / Bodie-Kane-Marcus / Strang)
  offline HTML electronic textbook. Enforces historical discovery narratives,
  three-rail margin-note layout with zero jargon debt, 4 functional deep-dive
  boxes, Python-verified 5-stage paper-and-pencil toy-data hand-calculation
  ledgers, the 5 Deep-Audit Protocols (reality/wet-lab/market generation
  mechanism, reagent & magic-number provenance, formula genealogy & 3-tier
  academic consensus rating, 4-quadrant operating envelope with silent-failure
  alerts, plot coordinate forensics & head-to-head method verdicts), strict
  written anti-AI prose linting, and an in-browser question notebook for
  incremental textbook patching. Use whenever the user wants a deep,
  zero-AI-fluff textbook, rigorous mechanistic sweeping tutorial, or
  hand-calculated walkthrough of a project or domain topic across life sciences,
  medicine, finance, quant, or mathematics.
---

# 美式第一性原理深潜电子教材引擎（`first-principles-textbook`）

## Overview

本技能面向**“希望从绝对零基础出发，却又极度钻牛角尖、绝不接受黑箱与敷衍”**的学习者与研究者。它将任意 AI 完成的黑箱项目（如 `nf-core` 生信管线、临床统计分析、量化因子回测策略）或硬核学科专题（生命科学、基础与临床医学、金融投资与量化、纯粹与应用数学），逆向拆解并编译为一本**单文件离线可用、美式经典教科书三轨版面（左依赖目录 + 中绵密长文与四类 Box + 右对齐词源/实体旁注）**的交互式电子教材（`.html`）。

核心架构采用 **「1 个通用五维钻牛角尖内核 × 4 套可插拔学科透镜（`bio-med` / `fin-quant` / `math-stat` / `general-stem`）」**，并通过 **分章状态机 CLI + 四道硬质检门** 从工程机制上封死大模型一次性吐大纲水文、心算出错与 AI 八股腔。

---

## Dependencies & Literature Routing

- **Python 3 标准库 / `uv`**（必需）：CLI 与 HTML 编译引擎仅依赖 Python 3 标准库，跨设备零安装拷贝即用；推荐统一通过 `uv run` 或 `python3` 调用。
- **Node.js**（推荐）：用于 `build-book` 自动提取内联 `<script>` 执行 `node --check` 语法零错误校验。
- **跨学科一手文献核查路由（动笔前强制调用，严禁凭记忆瞎编年份、人名、化学机理或公式参数）**：
  - `bio-med`（生命科学 / 医学 / 生信 `nf-core`）：优先调用 `pubmed-database`、`literature-search-europepmc`、`clinical-trials-database`、`uniprot-database`、`chembl-database`。
  - `fin-quant`（金融 / 投资 / 量化）与 `math-stat`（数学 / 统计）：优先调用 `literature-search-arxiv`（`q-fin` / `math` / `stat`）、`literature-search-openalex` 及 `search_web` 核实原始论文、监管协议（如 Basel III）或经典教材定义。

---

## Quick Start（分章工程化标准流）

```bash
SKILL_DIR="$HOME/.gemini/config/skills/first-principles-textbook"
CLI="$SKILL_DIR/scripts/fp_textbook_cli.py"
BOOK_DIR="./my_deep_textbook"

# 1. 初始化教材工程目录与 book.json 逆向知识依赖骨架
python3 "$CLI" init-book \
  --book-dir "$BOOK_DIR" \
  --slug "rnaseq_deseq2_first_principles" \
  --title "从试管 mRNA 到火山图：转录组差异表达第一性原理" \
  --subtitle "逆向拆解 nf-core/rnaseq 湿实验失真、DESeq2 手算推导与静默翻车边界" \
  --lens bio-med \
  --accent cobalt

# 2. 为第 1 章编写独立 Python 玩具数据验算脚本并写入防篡改算术签名
#    （脚本输出精确中间表并由 verify-math 对手算台账写入 SHA-256 签名）
python3 "$BOOK_DIR/math_scripts/verify_ch01.py"
python3 "$CLI" verify-math \
  --chapter "$BOOK_DIR/chapters/ch01.json" \
  --script "$BOOK_DIR/math_scripts/verify_ch01.py"

# 3. 执行单章四道硬质检门（去 AI 套话 + 零跳步词 + 术语旁注 + 五大审计协议完备性 + SVG 校验）
python3 "$CLI" lint-chapter \
  --chapter "$BOOK_DIR/chapters/ch01.json" \
  --lens bio-med \
  --report "$BOOK_DIR/reports/ch01_lint.json"

# 4. 合编已通过质检的全部章节为单文件离线美式三轨 HTML 电子教材（含内联 JS node --check）
python3 "$CLI" build-book \
  --book-dir "$BOOK_DIR" \
  --output "$BOOK_DIR/dist/rnaseq_deseq2_first_principles.html" \
  --report "$BOOK_DIR/reports/build_report.json"

# 5. （增量闭环）当读者在网页中导出 questions_patch.md 后，解析追问锚点并原地打补丁重编
python3 "$CLI" parse-questions \
  --markdown "./questions_patch.md" \
  --output "$BOOK_DIR/reports/pending_questions.json"
```

---

## Standard Operating Workflow（五阶段铁律）

### Phase 1 · 项目/专题逆向解剖与依赖树规划（Reverse Autopsy）
1. 阅读 [references/domain_lenses.md](./references/domain_lenses.md)，选定匹配的学科透镜（`bio-med`、`fin-quant`、`math-stat` 或 `general-stem`）。
2. 若用户提供了项目目录/代码/报告，先完整扫描所有脚本、参数配置与结果图，盘点全部隐性前置假设；若当前无项目代码、仅有方向或专题，按该领域的真实工业/科研标准管线建立逆向依赖树（`L0 底层现实实体 → L1 测量/市场/公理生成机制 → L2 核心算法手算 → L3 图谱解剖与实战静默陷阱`）。
3. 调用 `init-book` 创建工程目录，更新 `book.json` 中的 `syllabus_nodes`（全书章节规划）。**严禁把整本书压缩在一次回复里写完**——多章教材必须先确认课纲或逐章深写，每章正文不少于 3500 汉字，确保真正美式教科书的叙事厚度。

### Phase 2 · 一手文献与事实核查（Primary Source Grounding）
动笔写任何一章前，必须核查并记录真实引用：
- **历史现场**：哪一年、哪位学者遇到了什么实验/市场/数学反常？设计了什么对照实验或反例证明了该机制？
- **公式与参数出身**：核实原始论文中的精确公式、默认阈值出处及学术界代表性批评文献（用于三色共识评级）。

### Phase 3 · Python 玩具数据验算（Verified 5-Stage Hand Calculation）
1. 阅读 [references/chapter_schema.md](./references/chapter_schema.md) 中 `hand_calc_ledger` 的五步规范。
2. 在 `<book_dir>/math_scripts/verify_chXX.py` 中编写纯 Python 验算脚本，构造极小干净玩具数据集（3–5 行 × 3–5 列，必须埋入零值、离群值或尺度失衡等真实陷阱），用代码精确算出每一步中间值，直接注入或校验 `chXX.json` 的 `hand_calc_ledger`，再运行 `verify-math` 生成 SHA-256 验算签名。**严禁大模型心算小数、对数、矩阵求逆或概率统计量！**

### Phase 4 · 美式长文精写与四道质检门（Authoring & Hard Linting）
1. 严格遵循 [references/anti_ai_and_prose_rules.md](./references/anti_ai_and_prose_rules.md) 与 [references/chapter_schema.md](./references/chapter_schema.md) 撰写 `chapters/chXX.json`：
   - **主线绵密自然段**：讲清“历史痛点 → 朴素方案翻车 → 物理/制度/几何机制 → 手算归纳 → 边界反例”，拒绝 `1. 2. 3.` 碎片清单体。
   - **右轨术语零欠账**：所有首次出现的专业术语必须在对应段落挂载 `margin_notes`（英文词源 + 现实物理/金融/几何实体 + 一句话大白话）。
   - **四类结构化 Box**：按需嵌入 `prerequisite`（绝对零基础数学/学科补丁）、`history`（真实发现史）、`deep_dive`（为什么不选方案 X？）、`project_anatomy`（代码参数逐个溯源）。
   - **五大钻牛角尖审计协议全覆盖**：每章必须完整填写 `reality_mechanism`、`provenance_items`（化学试剂/魔法数字溯源 + 翻倍/减半敏感性）、`stage5_formula_unmasking`（公式谱系 + `green/yellow/red` 三色共识牌）、`operating_envelope`（含**静默翻车区**）、`plot_forensics`（1 个点代表什么 + X/Y 轴算术溯源 + 健康图 vs 伪影图双 SVG）及 `pipeline_and_verdict`（上下游耦合 + 同类方法正面选型裁决）。
2. 运行 `lint-chapter`，若有任意 `error`，逐条修正直至 `status == "PASS"`。

### Phase 5 · 离线三轨 HTML 编译与增量追问生长（Compile & Patch Loop）
1. 运行 `build-book` 生成 100% 离线自包含 HTML（零外网 CDN 依赖）。
2. 若读者在阅读 HTML 时点击段落旁 `📌 追问` 并导出了 `questions_patch.md` 发回：
   - 运行 `parse-questions` 提取精确 `chapter_id`、`section_id`、`paragraph_id` 与读者追问；
   - 查证文献或补跑 Python 算例后，在对应小节的 `boxes` 中新增 `kind: "reader_patch"` 的深潜回答 Box，重新运行 `lint-chapter` 与 `build-book`，让教材随读者的钻牛角尖持续生长。

---

## Common Mistakes to Avoid

1. **跳过朴素方案翻车直接丢公式**：读者只有先看到“直接求平均/直接用未复权价格/直接用正态近似”在玩具数据上算出了荒谬结论，才会真正理解公式里每一项修补零件的意义。
2. **用拟人黑箱动词代替物理/制度动作**：严禁只写“蛋白 A 招募蛋白 B”或“市场消化了风险”或“算子平滑了噪声”——必须写出是正负电荷吸引/磷酸化构象弹开、做市商套利平仓订单流，还是高频特征值衰减。
3. **和稀泥式的方法对比**：在 `pipeline_and_verdict` 中严禁写“方法 A 和方法 B 各有千秋，视情况而定”，必须给出样本量、分布假设与计算代价的硬分界线。
4. **多张 SVG 复用相同 `<marker>` / `<linearGradient>` ID**：单文件 HTML 内所有 SVG 共享同一 DOM，所有 `<defs>` 内的 ID 必须带章节与图号前缀（如 `arr-ch01-mech`、`arr-ch01-healthy`、`arr-ch01-artifact`）。
