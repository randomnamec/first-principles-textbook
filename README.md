# first-principles-textbook

将任意 AI 完成的黑箱项目（生信 `nf-core` 管线、基础与临床医学课题、金融投资与量化回测策略、数学与统计方法）逆向拆解并编译为 **从绝对零基础直达专家级刨根问底的美式第一性原理电子教材（100% 离线单文件 `.html`）** 的 AI Agent Skill。

排版与叙事融合美式经典教科书基因（生命科学 *Alberts* × 算法 *Pevzner* × 投资学 *Bodie-Kane-Marcus* × 数学 *Gilbert Strang* × Tufte 三轨旁注排版），零第三方 Python 依赖，跨平台即插即用。

---

## 核心特性

1. **「1 个通用五维钻牛角尖内核 × 4 套可插拔学科透镜」**
   - `bio-med`：生命科学、基础与临床医学、生物信息学（`nf-core` 全管线）
   - `fin-quant`：金融学、投资学、量化交易与风险工程
   - `math-stat`：纯粹与应用数学、数理统计、因果推断与优化理论
   - `general-stem`：物理、化学、计算机工程与跨学科系统
2. **美式三轨空间 + 四类专属专栏 Box**
   - **左轨**：项目逆向目标锚点 + 全书章节依赖树
   - **中轨**：问题先于定义的绵密因果长文（拒绝 PPT 列表体）+ `[基石补丁 Prerequisite]`、`[历史现场 History]`、`[牛角尖深潜 Deep-Dive]`、`[实战代码解剖 Project Anatomy]` 四类专栏（顶部支持 **`精读主线模式` / `全展开牛角尖模式`** 与 **暖白档案纸 / 夜读墨色** 一键切换）
   - **右轨**：与正文段落水平对齐的**术语零欠账词源卡**（英文词根命名由来 + 现实物理/市场/几何实体 + 一句话大白话锚点）
3. **Python 独立验算签名的「五步纸笔手算沙盘」**
   - `Stage 1` 天真直觉方案翻车现场 → `Stage 2` 内埋真实陷阱的极小干净整数玩具表 → `Stage 3` 一步一表动态高亮推算器（零跳步）→ `Stage 4` 遮罩留白纸笔自测格（`Your Turn` 实时核对）→ `Stage 5` 从算术表长出本地 CSS 数学公式（鼠标悬停公式符号同步高亮玩具表数值）+ 公式出身谱系 + `🟢/🟡/🔴` 学界共识度三色评级。
4. **五大强制钻牛角尖审计协议（16 连问硬核全覆盖）**
   - 底层现实/湿实验/订单簿数据生成机制五问；
   - 化学试剂 / 监管常数 / 代码魔法数字出身溯源与翻倍减半敏感性；
   - 四象限适用边界与 **静默翻车预警契约（程序不报错、图很漂亮，但结论 100% 算反的高危场景）**；
   - 图谱法医解剖室（1 个点代表什么实体 + 横纵轴算术推导 + **健康信号图 vs 病态伪影图双 SVG 对比**）；
   - 管线上下游数据耦合契约与同类竞争方法正面选型裁决表（拒绝“各有千秋”和稀泥）。
5. **四道程序化硬质检门 + 网页内建「牛角尖追问 → 教材增量生长」闭环**
   - `fp_textbook_cli.py` 强制校验手算台账 SHA-256 算术签名、封杀书面 AI 八股套话与 `显然/易得/同理可得` 跳步词、校验 SVG 唯一 ID 与内联 JS `node --check`。
   - 阅读器内置离线 `LocalStorage` 段落锚定追问本，一键导出 `questions_patch_*.md` 喂回 Agent，即可原地长出新的 `[读者追问补丁 Box]`。

---

## 目录结构

```text
first-principles-textbook/
├── SKILL.md                                  # Agent 技能触发规范与五阶段分章 SOP
├── scripts/
│   ├── fp_textbook_cli.py                    # 四道硬质检门 CLI (init-book / verify-math / lint-chapter / build-book / parse-questions)
│   └── html_compiler.py                      # 美式三轨单文件离线 HTML 编译引擎
├── references/
│   ├── chapter_schema.md                     # book.json 与单章 JSON 严格数据结构契约
│   ├── anti_ai_and_prose_rules.md            # 书面去 AI 味规范、禁用词表与反清单体规则
│   └── domain_lenses.md                      # 四大学科透镜专项审计清单与文献检索路由
├── examples/
│   ├── bio_med_rnaseq_deseq2/                # 生命科学/生信黄金样板：从试管 mRNA 建库偏差到 DESeq2 手算与火山图鉴伪
│   └── fin_quant_risk_cvar/                  # 量化金融黄金样板：从订单簿复权未来函数到 VaR 崩塌、CVaR 手算与净值图鉴伪
└── tests/
    └── test_fp_textbook_cli.py               # 全链路自动化单元测试
```

---

## 安装与跨电脑同步

克隆至全局 Agent Skills 目录即可自动识别生效（仅依赖 Python 3 标准库）：

```bash
git clone https://github.com/randomnamec/first-principles-textbook.git ~/.gemini/config/skills/first-principles-textbook
```

运行自带单元测试：

```bash
python3 -W error ~/.gemini/config/skills/first-principles-textbook/tests/test_fp_textbook_cli.py -v
```

完整 CLI 参数与多章逆向撰写工作流详见 [`SKILL.md`](./SKILL.md)。
