# 教材与单章 JSON 数据结构规范（`chapter_schema.md`）

本文件定义 `first-principles-textbook` 工程目录中的 `book.json`（全书总纲）与 `chapters/chXX.json`（单章深度内容）完整 Schema。`fp_textbook_cli.py lint-chapter` 与 `build-book` 将严格按此 Schema 校验必填字段。

---

## 1. 工程目录结构

```text
<book_dir>/
├── book.json                      # 全书元数据、学科透镜、逆向知识依赖树与章节注册表
├── chapters/
│   ├── ch01.json                  # 第 1 章完整结构化内容
│   └── ch02.json                  # 第 2 章完整结构化内容（逐章扩充）
├── math_scripts/
│   └── verify_ch01.py             # 第 1 章玩具数据手算台账的独立 Python 验算脚本
├── reports/
│   ├── ch01_lint.json             # 单章四道质检门诊断报告
│   └── build_report.json          # 全书合编与 JS 语法校验报告
└── dist/
    └── <slug>.html                # 编译产出的 100% 离线自包含美式三轨电子教材
```

---

## 2. `book.json` 结构

```json
{
  "slug": "rnaseq_deseq2_first_principles",
  "title": "从试管 mRNA 到火山图：转录组差异表达第一性原理",
  "subtitle": "逆向拆解 nf-core/rnaseq 湿实验失真、DESeq2 手算推导与静默翻车边界",
  "edition": "First-Principles Edition · v1.0",
  "lens": "bio-med",
  "accent": "cobalt",
  "target_audience": "绝对零基础直达领域专家（零术语欠账 + 全流程纸笔手算）",
  "project_anchor": "逆向目标：彻底看懂 nf-core/rnaseq 管线产出矩阵、DESeq2 统计检验代码参数与差异表达火山图真伪",
  "syllabus_nodes": [
    {
      "chapter_id": "ch01",
      "order": 1,
      "layer": "L1-L3 完整样板闭环",
      "title": "计数的幻觉：为什么测序读数不能直接相除，以及 DESeq2 如何用几何均值救场",
      "status": "published",
      "unlocks_question": "解开建库 PCR 失真、TPM 跨样本翻车、中位数比率手算与火山图静默假阳性"
    }
  ],
  "chapter_files": [
    "chapters/ch01.json"
  ]
}
```

- `lens` 枚举：`"bio-med"` | `"fin-quant"` | `"math-stat"` | `"general-stem"`。
- `accent` 枚举：`"cobalt"` | `"red"` | `"teal"` | `"green"` | `"violet"` | `"carmine"` | `"rust"` | `"ochre"` | `"indigo"`。

---

## 3. `chapters/chXX.json` 完整结构

```json
{
  "chapter_id": "ch01",
  "chapter_no": 1,
  "title": "计数的幻觉：为什么测序读数不能直接相除，以及 DESeq2 如何用几何均值救场",
  "subtitle": "从 Oligo-dT 磁珠捕获化学、成分数据陷阱到中位数比率法全表手算与火山图法医解剖",
  "reading_minutes": 35,
  "opening_puzzle": {
    "hook_title": "开篇悬念：一个把全实验室带进沟里的『上调基因』",
    "narrative": "2–3 段有现场感的具体悖论或真实科研/交易/数学翻车案例，把读者直接拉进问题核心（禁止空泛背景寒暄）。",
    "core_questions": [
      "本章要彻底刨根问底的牛角尖问题 1",
      "本章要彻底刨根问底的牛角尖问题 2",
      "本章要彻底刨根问底的牛角尖问题 3"
    ]
  },
  "primary_sources": [
    {
      "citation": "Anders S, Huber W (2010). Differential expression analysis for sequence count data. Genome Biology, 11:R106.",
      "identifier": "PMID: 20979621 / DOI: 10.1186/gb-2010-11-10-r106",
      "role": "首次提出中位数比率（Median-of-Ratios）尺寸因子归一化与负二项方差建模"
    }
  ],
  "sections": [
    {
      "section_id": "ch01_s1",
      "number": "1.1",
      "title": "小节标题",
      "epigraph_question": "一句话点出本节要攻克的具体机制或推导关卡",
      "paragraphs": [
        {
          "pid": "ch01_s1_p1",
          "html": "绵密连贯的美式教材正文自然段（允许使用 <strong>、<em>、<code>、<sub>、<sup>、<span class=\"term-ref\">术语</span> 等安全内联标签；严禁裸露原始 LaTeX 反斜杠）。单段建议 140–320 汉字，讲透完整因果链。",
          "margin_notes": [
            {
              "term": "Transcriptome（转录组）",
              "etymology": "拉丁词根 trans-（跨越、转写）+ script（书写抄本）+ -ome（全体集合）",
              "entity": "某一时刻细胞内真实漂浮的全部 RNA 分子集合（物理上是核糖核苷酸长链）",
              "plain_anchor": "如果基因组 DNA 是锁在保险柜里的全套建筑蓝图原件，转录组就是此刻工地上真正复印出来派发给工人的那几张施工便签。"
            }
          ]
        }
      ],
      "svg_figure": {
        "fig_id": "fig_ch01_s1",
        "title": "图 1.1 · 简洁高语义机制图标题",
        "caption": "详尽读图导览：明确指出图中左/中/右每一部分的物理动作与因果方向（美式教材长图注传统）。",
        "svg": "<svg role=\"img\" viewBox=\"0 0 820 300\" xmlns=\"http://www.w3.org/2000/svg\">...</svg>"
      },
      "boxes": [
        {
          "box_id": "box_ch01_prereq_log",
          "kind": "prerequisite",
          "label": "Box 1.1 · 基石补丁",
          "title": "为什么要取对数（log₂）？把『翻倍与折半的不对称尺子』掰直",
          "default_open": true,
          "paragraphs": [
            "面向绝对零基础的前置知识补齐段落 1...",
            "面向绝对零基础的前置知识补齐段落 2..."
          ],
          "citations": [],
          "code_snippet": "",
          "code_annotations": []
        }
      ]
    }
  ],
  "hand_calc_ledger": {
    "ledger_id": "ledger_ch01_deseq2_norm",
    "title": "五步纸笔手算沙盘：4 个基因 × 3 个样本的 DESeq2 中位数比率归一化全推演",
    "stage1_naive_failure": {
      "title": "第一步 · 天真方案翻车现场：直接按样本总读数（CPM / 百分比）相除会闯什么祸？",
      "narrative": "解释最符合小学生直觉的方案是什么，然后用下面这组数字当场算穿它的漏洞。",
      "counterexample_calc": "样本 A 与样本 B 中基因 G1–G3 真实分子数完全没变（各 100 个），唯独样本 B 有一个高表达基因 G4 暴增到 1700 个。样本 A 总数 = 400，G1 占比 = 100 ÷ 400 = 25%；样本 B 总数 = 2000，G1 占比 = 100 ÷ 2000 = 5%。天真总和归一化竟算出 G1『暴跌了 5 倍』！",
      "failure_verdict": "成分数据闭合效应（Compositional Bias）：分母被单个巨无霸特征绑架，导致所有无辜特征被动假下调。"
    },
    "stage2_toy_dataset": {
      "caption": "表 1.1 · 玩具原始计数矩阵（埋入 3 个真实陷阱：样本 B 存在单个超级暴增基因 G4、样本 C 整体测序深度翻倍、基因 G5 含零计数）",
      "headers": ["基因 ID", "生物学真相设定", "样本 A (对照)", "样本 B (G4 暴增)", "样本 C (深度×2)"],
      "rows": [
        ["G1 (管家基因)", "真实表达恒定", "10", "10", "20"],
        ["G2 (管家基因)", "真实表达恒定", "20", "20", "40"],
        ["G3 (管家基因)", "真实表达恒定", "40", "40", "80"],
        ["G4 (扰动基因)", "仅在 B 中真实暴增 9 倍", "10", "90", "20"],
        ["G5 (含零基因)", "A 中未检出 (0 值陷阱)", "0", "8", "16"]
      ],
      "traps_explained": [
        "陷阱 1（零值黑洞）：G5 在样本 A 中计数为 0，若直接连乘开根号求几何均值，0 会吞噬整行乘积。",
        "陷阱 2（巨无霸污染）：样本 B 的总读数（168）是样本 A（80）的 2.1 倍，但这多出来的读数几乎全来自 G4 一个基因！",
        "陷阱 3（纯粹深度变化）：样本 C 除了 G5 外，G1–G4 读数恰好都是样本 A 的 2 倍（纯粹测序仪多测了一倍深度）。"
      ]
    },
    "stage3_steps": [
      {
        "step_no": 1,
        "step_title": "剔除含零行并计算 G1 的跨样本几何均值（伪参考样本）",
        "target_cell": "G1 伪参考基准值",
        "highlight_row_indices": [0],
        "formula_plain": "几何均值 = (样本A计数 × 样本B计数 × 样本C计数) 开 3 次方",
        "arithmetic_substitution": "(10 × 10 × 20)^(1/3) = 2000^(1/3) ≈ 12.5992",
        "exact_result": "12.60",
        "intuition": "几何均值相当于在对数尺度上求平均，单个极端大值拉不动它；而含 0 的 G5 在求尺寸因子阶段暂时不参与基准构建（防止 0 乘穿一切，算完因子后再回头除它）。"
      }
    ],
    "stage4_result_table": {
      "caption": "表 1.2 · 完整手算归一化台账（最后两格留白供你草稿纸自测）",
      "headers": ["基因", "伪参考几何均值", "比率 A", "比率 B", "比率 C", "归一化后 A", "归一化后 B", "归一化后 C"],
      "rows": [
        ["G1", "12.60", "0.7937", "0.7937", "1.5874", "12.60", "12.60", "12.60"],
        ["G2", "25.20", "0.7937", "0.7937", "1.5874", "25.20", "25.20", "25.20"],
        ["G3", "50.40", "0.7937", "0.7937", "1.5874", "50.40", "50.40", "50.40"],
        ["G4", "26.21", "0.3816", "3.4342", "0.7631", "12.60", "{{YOUR_TURN_1}}", "{{YOUR_TURN_2}}"]
      ],
      "your_turn_items": [
        {
          "token": "{{YOUR_TURN_1}}",
          "cell_label": "G4 在样本 B 归一化后的表达量",
          "prompt": "已知样本 B 各基因比率排序为 [0.7937, 0.7937, 0.7937, 3.4342]，中位数尺寸因子 s_B = 0.7937，G4 原始计数为 90。请手算 90 ÷ s_B：",
          "answer": "113.40",
          "derivation": "样本 B 比率序列 4 个数按从小到大排：0.7937, 0.7937, 0.7937, 3.4342；中间两个数都是 0.7937，故尺寸因子 s_B = 0.7937（完全免疫了 3.4342 这个极端值的干扰！）。归一化计数 = 90 ÷ 0.7937 = 113.398 ≈ 113.40，恰好是样本 A 归一化值 12.60 的 9.00 倍！"
        }
      ]
    },
    "stage5_formula_unmasking": {
      "intro": "现在你已经亲手算通了整张表，论文里那行看似唬人的公式其实只是刚才四个算术动作的速记符号：",
      "formula_html": "<div class=\"fp-eq\"><span class=\"eq-sym\" data-sym=\"sj\">s<sub>j</sub></span> = <span class=\"eq-op\">median</span><sub>i : K<sub>i</sub><sup>R</sup> ≠ 0</sub> <span class=\"eq-frac\"><span class=\"eq-num\"><span class=\"eq-sym\" data-sym=\"kij\">K<sub>ij</sub></span></span><span class=\"eq-den\"><span class=\"eq-sym\" data-sym=\"kir\">K<sub>i</sub><sup>R</sup></span></span></span> , &nbsp;&nbsp; <span class=\"eq-sym\" data-sym=\"kir\">K<sub>i</sub><sup>R</sup></span> = <span class=\"eq-paren\">(</span>∏<sub>v=1</sub><sup>m</sup> <span class=\"eq-sym\" data-sym=\"kiv\">K<sub>iv</sub></span><span class=\"eq-paren\">)</span><sup>1/m</sup></div>",
      "symbol_map": [
        {
          "sym_key": "sj",
          "symbol_html": "s<sub>j</sub>",
          "meaning": "第 j 个样本的尺寸因子（Size Factor）——衡量该样本整体测序深度相对于伪参考样本的缩放倍数",
          "toy_value": "样本 A: s_A = 0.7937；样本 B: s_B = 0.7937；样本 C: s_C = 1.5874（恰好是 A 的 2 倍）"
        }
      ],
      "genealogy": {
        "origin_type": "稳健统计估计构造（Robust Statistical Estimator，非公理定理，而是针对成分闭合效应设计的工程统计量）",
        "paper_ref": "Anders & Huber (2010) Genome Biology Eq. (5); Love, Huber & Anders (2014) Genome Biology DESeq2",
        "derivation_story": "作者意识到总和（均值）对极端高表达基因毫无抵抗力，于是借用稳健统计学中崩溃点（Breakdown Point）高达 50% 的『中位数』替代求和，再借用对数对称的『几何均值』构建不偏向任何单一真实样本的虚拟标尺。"
      },
      "consensus": {
        "level": "yellow",
        "badge_text": "🟡 主流默认标准（但强依赖『过半数特征未发生单向全局改变』前提）",
        "rationale": "在常规转录组实验（差异基因占总基因 < 30% 且上下调大致均衡）中，它是 nf-core/rnaseq 与生信界公认的金标准之一；但它并非无条件真理。",
        "dissenting_refs": [
          "Lovén et al. (2012) Cell, 151(3):476-482 — 证明当 c-Myc 扩增引发全基因组 80% 基因普遍转录放大时，无外源 Spike-in 的中位数比率归一化会彻底抹平真实全局上调并制造假下调。",
          "Evans et al. (2018) Briefings in Bioinformatics, 19(5):776-792 — 系统剖析了各类基因表达归一化方法隐含的不对称分布假设失效边界。"
        ]
      }
    },
    "math_verification": {
      "script_relpath": "math_scripts/verify_ch01.py",
      "payload_sha256": "<由 fp_textbook_cli.py verify-math 自动计算写入>",
      "verified_at": "2026-12-08T15:00:00Z"
    }
  },
  "audit_protocols": {
    "reality_mechanism": {
      "title": "底层现实生成机制审计：测序矩阵里的整数到底是怎么从活细胞变成磁盘数字的？",
      "where_and_what": "精确物理空间与分子/市场/几何实体尺度...",
      "physical_or_institutional_driver": "真实物理化学作用力 / 市场制度撮合规则 / 公理构造驱动力（严禁拟人化黑箱词）...",
      "human_evidence_chain": "人类如何用对照实验 / 历史实证锁定这一机制...",
      "why_this_design": "演化或工程上为什么非要这样设计...",
      "data_footprint_and_artifacts": "投射到数据表里的数字指纹，以及哪些技术失误会伪造出同样的假象..."
    },
    "provenance_items": [
      {
        "item_name": "Oligo-dT 磁珠 / 参数 padj < 0.05 / |log₂FC| > 1",
        "item_kind": "reagent | parameter | threshold | constant",
        "exact_value_or_role": "具体化学职能或代码数值",
        "origin_category": "mathematical_definition | benchmark_empirical | convention",
        "origin_badge": "数学定义换算 | 基准测试经验甜点 | 历史人为约定",
        "source_ref": "具体化学原理或基准文献出处",
        "mechanism_detail": "底层分子反应或算术推导细节",
        "sensitivity_shift": "若将该浓度/阈值放大 2 倍或缩小一半，数据与结论会发生什么具体偏移？"
      }
    ],
    "operating_envelope": {
      "when_valid": "准入前提（样本量、分布假设、独立重复要求）...",
      "hard_no_go": "绝对禁区（绝不可喂入的数据形态，如把 TPM/log 矩阵喂给 DESeq2）...",
      "silent_failure": "静默翻车区（程序不报错、图很漂亮，但结论 100% 算反或假阳性的高危场景）...",
      "required_qc": "采信结果前必须先检查的质控图或独立对照指标..."
    },
    "plot_forensics": {
      "plot_name": "差异表达火山图（Volcano Plot）与 MA 诊断图法医解剖",
      "one_element_represents": "图上的 1 个散点 = 数据表里的 1 个基因（汇总了全部对照样本与处理样本的组间对比统计量，绝不是 1 个样本！）",
      "x_axis_math_and_unit": "横轴 log₂(Fold Change) 的精确算术来源、单位与正负对称含义...",
      "y_axis_math_and_unit": "纵轴 -log₁₀(padj) 的精确算术来源（含 Benjamini-Hochberg 多重检验校正含义）...",
      "healthy_svg": "<svg role=\"img\" viewBox=\"0 0 380 260\" xmlns=\"http://www.w3.org/2000/svg\">...</svg>",
      "artifact_svg": "<svg role=\"img\" viewBox=\"0 0 380 260\" xmlns=\"http://www.w3.org/2000/svg\">...</svg>",
      "forensics_guide": "如何一眼从点的不对称倾斜、顶部水平截断线或低表达扇形发散识破归一化失败、未做 LFC 收缩或批次混杂伪影..."
    },
    "pipeline_and_verdict": {
      "pipeline_context": "在 nf-core/rnaseq（或量化回测 / 统计建模管线）中的上下游咬合关系",
      "upstream_input": "必须接收上游哪一步的什么精确输出（如 Salmon tximport 基因级原始估计计数与转录本有效长度偏移矩阵）",
      "downstream_consumer": "它的输出分别喂给下游谁（如收缩后的 LFC 排序喂给 GSEA，VST/rlog 方差稳定变换矩阵喂给 PCA 与聚类热图——绝不能反过来喂！）",
      "coupling_warning": "拆散或错配上下游时的灾难后果",
      "competitors_headers": ["方法名称", "核心统计模型", "最小推荐样本量", "抗离群值/假阳性特征", "计算速度", "选型裁决场景"],
      "competitors_rows": [
        ["DESeq2", "负二项 GLM + 经验贝叶斯离散度/LFC 收缩", "每组 n ≥ 3", "...", "...", "..."]
      ],
      "final_verdict": "不和稀泥的场景化硬核选型判决（n=3–8 选谁、n ≥ 20 大队列选谁、单细胞伪批量选谁）"
    }
  },
  " boxes_guide_note": "注：sections[*].boxes 支持 kind 为 prerequisite | history | deep_dive | project_anatomy | reader_patch",
  "concept_checks": [
    {
      "check_id": "ch01_cc1",
      "question": "反事实诊断题：一位同学为了『先消除基因长度影响再做差异分析』，先把矩阵转成了 TPM 并四舍五入成整数喂给了 DESeq2，程序顺利跑完没报错还画出了火山图。请问他在统计上破坏了哪两个底层前提？他的假阳性会偏高还是偏低？",
      "answer_analysis": "详尽的一步步机理剖析，不给敷衍的一句话答案。"
    }
  ]
}
```

---

## 4. 四类 + 补丁 Box (`sections[*].boxes[*]`) 字段契约

| `kind` 值 | 徽标显示建议 | 必填扩展要求 |
| :--- | :--- | :--- |
| `"prerequisite"` | `Box X.Y · 基石补丁` | 面向零基础解释数学/物理/金融基础概念，严禁跳步。 |
| `"history"` | `Box X.Y · 历史现场` | `citations` 数组至少含 1 条真实历史文献（含年份与作者），还原真实对照实验或市场历史事件。 |
| `"deep_dive"` | `Box X.Y · 牛角尖深潜` | 聚焦“为什么不采用更简单的方案 X？”或跨学科同构数学原理。 |
| `"project_anatomy"` | `Box X.Y · 实战代码与参数解剖` | `code_snippet` 必填真实代码/管线片段；`code_annotations` 数组必填（每项 `{token, meaning, hand_calc_link}` 将代码参数连回手算步骤）。 |
| `"reader_patch"` | `Box X.Y · 读者追问补丁` | 由读者导出的 `questions_patch.md` 触发生成，精准回应读者具体牛角尖疑问。 |
