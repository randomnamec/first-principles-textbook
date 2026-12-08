#!/usr/bin/env python3
"""
Three-Rail American First-Principles Electronic Textbook HTML Compiler (`html_compiler.py`)

Renders a validated `book.json` + `chapters/chXX.json` bundle into a 100% standalone,
offline-ready HTML5 electronic textbook featuring:
  - Left rail: Reverse-engineered project anchor, chapter syllabus tree & active section nav
  - Center rail: Long-form causal prose, high-semantics inline SVGs, 4+1 functional boxes,
    interactive 5-stage hand-calculation sandbox (with stepper + Your-Turn masked cells +
    local CSS mathematical equations with symbol hover mapping), and the 5 Deep-Audit Protocols
  - Right rail: Horizontally aligned margin glossary cards (etymology + physical/market/math
    entity + plain anchor) and paragraph-pinned LocalStorage question notebook (`questions_patch.md`)
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ACCENT_PRESETS: dict[str, tuple[str, str, str]] = {
    # preset: (light_primary, dark_primary, soft_tint_rgba)
    "cobalt": ("#1D4ED8", "#60A5FA", "rgba(29, 78, 216, 0.08)"),
    "red": ("#B91C1C", "#F87171", "rgba(185, 28, 28, 0.08)"),
    "teal": ("#0F766E", "#2DD4BF", "rgba(15, 118, 110, 0.08)"),
    "green": ("#15803D", "#4ADE80", "rgba(21, 128, 61, 0.08)"),
    "violet": ("#6D28D9", "#A78BFA", "rgba(109, 40, 217, 0.08)"),
    "carmine": ("#BE185D", "#F472B6", "rgba(190, 24, 93, 0.08)"),
    "rust": ("#C2410C", "#FB923C", "rgba(194, 65, 12, 0.08)"),
    "ochre": ("#92400E", "#FBBF24", "rgba(146, 64, 14, 0.08)"),
    "indigo": ("#3730A3", "#818CF8", "rgba(55, 48, 163, 0.08)"),
}

LENS_META: dict[str, tuple[str, str]] = {
    "bio-med": ("🧬", "生命科学 · 基础与临床医学 · 生物信息透镜"),
    "fin-quant": ("📈", "金融学 · 投资学 · 量化与风险工程透镜"),
    "math-stat": ("📐", "纯粹与应用数学 · 数理统计 · 算法理论透镜"),
    "general-stem": ("⚙️", "物理 · 化学 · 计算机与通用工程透镜"),
}

BOX_KIND_META: dict[str, tuple[str, str]] = {
    "prerequisite": ("box-prereq", "基石补丁 · PREREQUISITE PATCH"),
    "history": ("box-history", "历史现场 · DISCOVERY & EXPERIMENTAL HISTORY"),
    "deep_dive": ("box-deep", "牛角尖深潜 · COUNTERFACTUAL & DEEP DIVE"),
    "project_anatomy": ("box-project", "实战与代码解剖 · PROJECT & PARAMETER ANATOMY"),
    "reader_patch": ("box-patch", "读者追问补丁 · READER QUESTION PATCH"),
}

ALLOWED_INLINE_TAGS_RE = re.compile(
    r"</?(?:strong|em|code|sub|sup|mark|br|span(?:\s+class=\"[a-zA-Z0-9_\-\s]+\")?(?:\s+data-sym=\"[a-zA-Z0-9_\-]+\")?)>"
)


def esc(val: object) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def sanitize_rich_inline(raw: str) -> str:
    """Allow only safe inline typographic tags while escaping everything else."""
    if not raw:
        return ""
    tokens: list[str] = []
    last = 0
    for m in ALLOWED_INLINE_TAGS_RE.finditer(raw):
        tokens.append(esc(raw[last : m.start()]))
        tokens.append(m.group(0))
        last = m.end()
    tokens.append(esc(raw[last:]))
    return "".join(tokens)


def prepare_svg(raw_svg: str, fallback_title: str) -> str:
    s = (raw_svg or "").strip()
    if not s.startswith("<svg"):
        return f'<div class="svg-missing">SVG 缺失：{esc(fallback_title)}</div>'
    if 'role="img"' not in s[:200]:
        s = s.replace("<svg", '<svg role="img"', 1)
    if "<title>" not in s[:450]:
        gt = s.find(">")
        if gt != -1:
            s = s[: gt + 1] + f"<title>{esc(fallback_title)}</title>" + s[gt + 1 :]
    return s


def _render_box(ch_id: str, sec_id: str, box: dict) -> str:
    box_id = esc(box.get("box_id", "box"))
    kind = box.get("kind", "deep_dive")
    css_cls, kind_tag = BOX_KIND_META.get(kind, BOX_KIND_META["deep_dive"])
    default_open = bool(box.get("default_open", kind == "prerequisite"))
    open_attr = " open" if default_open else ""
    data_collapsible = "prereq" if kind == "prerequisite" else "deep"

    paras_html = "\n".join(
        f'<p class="box-para">{sanitize_rich_inline(p)}</p>'
        for p in box.get("paragraphs", [])
    )

    code_html = ""
    if box.get("code_snippet"):
        ann_rows = ""
        for ann in box.get("code_annotations", []):
            ann_rows += (
                f"<tr>"
                f"<td><code>{esc(ann.get('token', ''))}</code></td>"
                f"<td>{sanitize_rich_inline(ann.get('meaning', ''))}</td>"
                f"<td>{sanitize_rich_inline(ann.get('hand_calc_link', ''))}</td>"
                f"</tr>"
            )
        ann_table = (
            f'<div class="table-scroll"><table class="fp-table code-ann-table">'
            f"<thead><tr><th>代码符号 / 参数</th><th>精确机制与物理/统计含义</th><th>对应手算台账步骤</th></tr></thead>"
            f"<tbody>{ann_rows}</tbody></table></div>"
            if ann_rows
            else ""
        )
        code_html = (
            f'<pre class="fp-code"><code>{esc(box.get("code_snippet", ""))}</code></pre>'
            f"{ann_table}"
        )

    cites_html = ""
    if box.get("citations"):
        items = "".join(f"<li>{esc(c)}</li>" for c in box["citations"])
        cites_html = f'<div class="box-citations"><strong>一手文献溯源：</strong><ul>{items}</ul></div>'

    pin_btn = (
        f'<button type="button" class="pin-q-btn" '
        f'data-ch="{esc(ch_id)}" data-sec="{esc(sec_id)}" data-block="{box_id}" '
        f'data-excerpt="{esc(box.get("label", "") + " " + box.get("title", ""))}" '
        f'title="针对此专栏记录牛角尖追问">📌 追问</button>'
    )

    return f"""
    <details class="fp-box {css_cls}" id="{box_id}" data-box-tier="{data_collapsible}"{open_attr}>
      <summary class="fp-box-summary">
        <div class="fp-box-head-left">
          <span class="fp-box-kicker">{esc(box.get("label", kind_tag))}</span>
          <span class="fp-box-title">{esc(box.get("title", ""))}</span>
        </div>
        <span class="fp-box-toggle-hint">展开 / 收起</span>
      </summary>
      <div class="fp-box-body">
        <div class="fp-box-toolbar">{pin_btn}</div>
        {paras_html}
        {code_html}
        {cites_html}
      </div>
    </details>
    """


def _render_hand_calc(ch_id: str, ledger: dict) -> str:
    lid = esc(ledger.get("ledger_id", f"ledger_{ch_id}"))
    s1 = ledger.get("stage1_naive_failure", {})
    s2 = ledger.get("stage2_toy_dataset", {})
    s3_steps = ledger.get("stage3_steps", [])
    s4 = ledger.get("stage4_result_table", {})
    s5 = ledger.get("stage5_formula_unmasking", {})
    mv = ledger.get("math_verification", {})

    sig_short = esc((mv.get("payload_sha256") or "UNVERIFIED")[:16])
    script_rel = esc(mv.get("script_relpath", ""))

    # Stage 2 toy dataset table
    s2_headers = "".join(f"<th>{esc(h)}</th>" for h in s2.get("headers", []))
    s2_rows_list = []
    for r_idx, row in enumerate(s2.get("rows", [])):
        tds = "".join(f"<td>{esc(cell)}</td>" for cell in row)
        s2_rows_list.append(f'<tr data-toy-row="{r_idx}">{tds}</tr>')
    s2_rows_html = "".join(s2_rows_list)
    traps_html = "".join(f"<li>{sanitize_rich_inline(t)}</li>" for t in s2.get("traps_explained", []))

    # Stage 3 stepper JSON embedded safely via data attribute / script registry
    step_pills = "".join(
        f'<button type="button" class="step-pill{" active" if idx == 0 else ""}" '
        f'data-ledger="{lid}" data-step-idx="{idx}">第 {esc(st.get("step_no", idx + 1))} 步</button>'
        for idx, st in enumerate(s3_steps)
    )
    step_cards = []
    for idx, st in enumerate(s3_steps):
        hi_rows = ",".join(str(i) for i in st.get("highlight_row_indices", []))
        hidden_cls = "" if idx == 0 else " hidden-step"
        step_cards.append(
            f'<div class="step-detail-card{hidden_cls}" data-ledger-card="{lid}" '
            f'data-step-idx="{idx}" data-hi-rows="{esc(hi_rows)}">'
            f'<div class="step-card-header">'
            f'<span class="step-badge">STEP {esc(st.get("step_no", idx + 1))}</span>'
            f'<strong>{esc(st.get("step_title", ""))}</strong>'
            f'<span class="step-target-tag">目标格：{esc(st.get("target_cell", ""))}</span>'
            f"</div>"
            f'<div class="step-calc-grid">'
            f'<div><span class="calc-label">大白话算术规则</span><div class="calc-val">{sanitize_rich_inline(st.get("formula_plain", ""))}</div></div>'
            f'<div><span class="calc-label">代入玩具表具体数字（零跳步）</span><div class="calc-val mono-calc">{esc(st.get("arithmetic_substitution", ""))}</div></div>'
            f'<div><span class="calc-label">精确算术结果</span><div class="calc-val calc-res">{esc(st.get("exact_result", ""))}</div></div>'
            f"</div>"
            f'<p class="step-intuition"><strong>为什么这一步非这样算不可：</strong>{sanitize_rich_inline(st.get("intuition", ""))}</p>'
            f"</div>"
        )
    step_cards_html = "\n".join(step_cards)

    # Stage 4 result table with Your Turn masked cells
    yt_map = {item["token"]: item for item in s4.get("your_turn_items", []) if "token" in item}
    s4_headers = "".join(f"<th>{esc(h)}</th>" for h in s4.get("headers", []))
    s4_rows_html = ""
    for row in s4.get("rows", []):
        tds = ""
        for cell in row:
            cell_str = str(cell)
            if cell_str in yt_map:
                yt = yt_map[cell_str]
                tok_id = re.sub(r"[^a-zA-Z0-9_]", "_", f"{lid}_{cell_str}")
                tds += (
                    f'<td class="your-turn-td">'
                    f'<button type="button" class="yt-trigger-btn" data-yt-target="{esc(tok_id)}">'
                    f'✍️ 轮到你手算（点击验算）</button>'
                    f'<span class="yt-revealed-val hidden" id="val_{esc(tok_id)}">{esc(yt.get("answer", ""))}</span>'
                    f"</td>"
                )
            else:
                tds += f"<td>{esc(cell_str)}</td>"
        s4_rows_html += f"<tr>{tds}</tr>"

    yt_drawers = ""
    for tok, yt in yt_map.items():
        tok_id = re.sub(r"[^a-zA-Z0-9_]", "_", f"{lid}_{tok}")
        yt_drawers += f"""
        <div class="yt-card" id="card_{esc(tok_id)}">
          <div class="yt-card-title">✍️ 纸笔自测格：{esc(yt.get("cell_label", ""))}</div>
          <p class="yt-prompt">{sanitize_rich_inline(yt.get("prompt", ""))}</p>
          <div class="yt-input-row">
            <input type="text" class="yt-input" id="in_{esc(tok_id)}" placeholder="输入你手算的数字..." data-ans="{esc(yt.get("answer", ""))}" />
            <button type="button" class="yt-check-btn" data-yt-id="{esc(tok_id)}">核对答案并展开算式</button>
            <span class="yt-feedback" id="fb_{esc(tok_id)}"></span>
          </div>
          <div class="yt-derivation hidden" id="der_{esc(tok_id)}">
            <strong>标准零跳步手算过程（答案 = <code>{esc(yt.get("answer", ""))}</code>）：</strong>
            <p>{sanitize_rich_inline(yt.get("derivation", ""))}</p>
          </div>
        </div>
        """

    # Stage 5 formula unmasking + genealogy + consensus
    sym_rows = ""
    for sm in s5.get("symbol_map", []):
        sk = esc(sm.get("sym_key", ""))
        sym_rows += (
            f'<tr class="sym-map-row" data-sym-row="{sk}">'
            f'<td class="sym-col">{sanitize_rich_inline(sm.get("symbol_html", ""))}</td>'
            f'<td>{sanitize_rich_inline(sm.get("meaning", ""))}</td>'
            f'<td class="mono-calc">{esc(sm.get("toy_value", ""))}</td>'
            f"</tr>"
        )

    gen = s5.get("genealogy", {})
    cons = s5.get("consensus", {})
    cons_level = cons.get("level", "yellow")
    cons_cls = {"green": "cons-green", "yellow": "cons-yellow", "red": "cons-red"}.get(cons_level, "cons-yellow")
    dissent_html = ""
    if cons.get("dissenting_refs"):
        d_items = "".join(f"<li>{esc(r)}</li>" for r in cons["dissenting_refs"])
        dissent_html = f'<div class="dissent-list"><strong>边界批评与反例文献：</strong><ul>{d_items}</ul></div>'

    return f"""
    <section class="hand-calc-workbench" id="{lid}">
      <div class="hc-masthead">
        <div>
          <span class="hc-eyebrow">FIVE-STAGE PAPER-AND-PENCIL SANDBOX · 五步玩具数据手算沙盘</span>
          <h3 class="hc-title">{esc(ledger.get("title", ""))}</h3>
        </div>
        <div class="hc-verified-pill" title="算术结果已由独立 Python 脚本 {script_rel} 验算并签名">
          ✓ Python 算术验算签名 <code>{sig_short}</code>
        </div>
      </div>

      <div class="hc-stage hc-stage-naive">
        <div class="hc-stage-tag">STAGE 1 · 天真直觉方案翻车现场</div>
        <h4>{esc(s1.get("title", ""))}</h4>
        <p>{sanitize_rich_inline(s1.get("narrative", ""))}</p>
        <div class="naive-calc-box">{sanitize_rich_inline(s1.get("counterexample_calc", ""))}</div>
        <p class="naive-verdict"><strong>翻车病根诊断：</strong>{sanitize_rich_inline(s1.get("failure_verdict", ""))}</p>
      </div>

      <div class="hc-stage">
        <div class="hc-stage-tag">STAGE 2 · 极小干净玩具数据集（内埋真实世界陷阱）</div>
        <div class="table-caption">{esc(s2.get("caption", ""))}</div>
        <div class="table-scroll">
          <table class="fp-table toy-source-table" data-toy-table="{lid}">
            <thead><tr>{s2_headers}</tr></thead>
            <tbody>{s2_rows_html}</tbody>
          </table>
        </div>
        <ul class="trap-list">{traps_html}</ul>
      </div>

      <div class="hc-stage">
        <div class="hc-stage-tag">STAGE 3 · 一步一表交互式推算台（点击步进，同步高亮上方数据源行）</div>
        <div class="stepper-controls">
          <button type="button" class="stepper-nav-btn" data-ledger-prev="{lid}">← 上一步</button>
          <div class="step-pill-bar">{step_pills}</div>
          <button type="button" class="stepper-nav-btn" data-ledger-next="{lid}">下一步推算 →</button>
          <button type="button" class="stepper-all-btn" data-ledger-all="{lid}">展开全部步骤</button>
        </div>
        <div class="step-cards-container">
          {step_cards_html}
        </div>
      </div>

      <div class="hc-stage">
        <div class="hc-stage-tag">STAGE 4 · 完整手算台账与留白自测格（YOUR TURN）</div>
        <div class="table-caption">{esc(s4.get("caption", ""))}</div>
        <div class="table-scroll">
          <table class="fp-table">
            <thead><tr>{s4_headers}</tr></thead>
            <tbody>{s4_rows_html}</tbody>
          </table>
        </div>
        {yt_drawers}
      </div>

      <div class="hc-stage hc-stage-formula">
        <div class="hc-stage-tag">STAGE 5 · 从算术表“长出”标准数学公式 + 出身户口与学界共识评级</div>
        <p>{sanitize_rich_inline(s5.get("intro", ""))}<span class="hover-tip">（💡 鼠标悬停或点击公式中的彩色符号，下方表格同步高亮它对应的玩具数字）</span></p>
        <div class="formula-display-card" data-formula-scope="{lid}">
          {s5.get("formula_html", "")}
        </div>
        <div class="table-scroll">
          <table class="fp-table sym-table" data-sym-table="{lid}">
            <thead><tr><th>公式符号</th><th>大白话物理 / 统计 / 金融含义</th><th>对应上方玩具手算表具体数值</th></tr></thead>
            <tbody>{sym_rows}</tbody>
          </table>
        </div>

        <div class="genealogy-consensus-grid">
          <div class="genealogy-card">
            <div class="gc-label">📜 公式谱系与出身鉴定（Formula Genealogy）</div>
            <p><strong>出身类型：</strong>{esc(gen.get("origin_type", ""))}</p>
            <p><strong>原始文献：</strong><code>{esc(gen.get("paper_ref", ""))}</code></p>
            <p><strong>构造来龙去脉：</strong>{sanitize_rich_inline(gen.get("derivation_story", ""))}</p>
          </div>
          <div class="consensus-card {cons_cls}">
            <div class="gc-label">⚖️ 学界与工业界共识度评级</div>
            <div class="consensus-badge">{esc(cons.get("badge_text", ""))}</div>
            <p>{sanitize_rich_inline(cons.get("rationale", ""))}</p>
            {dissent_html}
          </div>
        </div>
      </div>
    </section>
    """


def _render_audit_protocols(ch_id: str, ap: dict) -> str:
    rm = ap.get("reality_mechanism", {})
    prov_items = ap.get("provenance_items", [])
    oe = ap.get("operating_envelope", {})
    pf = ap.get("plot_forensics", {})
    pv = ap.get("pipeline_and_verdict", {})

    prov_rows = ""
    for item in prov_items:
        prov_rows += (
            f"<tr>"
            f"<td><strong>{esc(item.get('item_name', ''))}</strong><br><span class=\"mini-tag\">{esc(item.get('exact_value_or_role', ''))}</span></td>"
            f"<td><span class=\"origin-pill\">{esc(item.get('origin_badge', item.get('origin_category', '')))}</span><br><small>{esc(item.get('source_ref', ''))}</small></td>"
            f"<td>{sanitize_rich_inline(item.get('mechanism_detail', ''))}</td>"
            f"<td>{sanitize_rich_inline(item.get('sensitivity_shift', ''))}</td>"
            f"</tr>"
        )

    comp_headers = "".join(f"<th>{esc(h)}</th>" for h in pv.get("competitors_headers", []))
    comp_rows = ""
    for row in pv.get("competitors_rows", []):
        comp_rows += "<tr>" + "".join(f"<td>{sanitize_rich_inline(str(c))}</td>" for c in row) + "</tr>"

    return f"""
    <section class="audit-dashboard" id="audit_{esc(ch_id)}">
      <div class="audit-banner">
        <span class="hc-eyebrow">FIVE DEEP-AUDIT PROTOCOLS · 钻牛角尖五大强制审计档案</span>
        <h3>从现实生成机制、试剂/阈值溯源、静默翻车边界到图谱法医解剖与方法裁决</h3>
      </div>

      <!-- Protocol 1 -->
      <div class="audit-panel" id="audit_{esc(ch_id)}_mech">
        <div class="audit-panel-head">
          <span class="audit-num">审计协议 I</span>
          <h4>{esc(rm.get("title", "底层现实与数据生成机制五问解剖"))}</h4>
        </div>
        <div class="mech-five-grid">
          <div class="mech-card">
            <span class="mech-q">1. 物理空间与真实实体（Where &amp; What）</span>
            <p>{sanitize_rich_inline(rm.get("where_and_what", ""))}</p>
          </div>
          <div class="mech-card">
            <span class="mech-q">2. 真实物理化学 / 制度 / 几何驱动力（How It Happens）</span>
            <p>{sanitize_rich_inline(rm.get("physical_or_institutional_driver", ""))}</p>
          </div>
          <div class="mech-card">
            <span class="mech-q">3. 人类实验 / 历史实证证据链（How We Know）</span>
            <p>{sanitize_rich_inline(rm.get("human_evidence_chain", ""))}</p>
          </div>
          <div class="mech-card">
            <span class="mech-q">4. 演化或工程设计必然性（Why This Design）</span>
            <p>{sanitize_rich_inline(rm.get("why_this_design", ""))}</p>
          </div>
          <div class="mech-card mech-card-wide">
            <span class="mech-q">5. 数据矩阵投影与伪影指纹（Data Footprint &amp; Artifacts）</span>
            <p>{sanitize_rich_inline(rm.get("data_footprint_and_artifacts", ""))}</p>
          </div>
        </div>
      </div>

      <!-- Protocol 2 -->
      <div class="audit-panel" id="audit_{esc(ch_id)}_prov">
        <div class="audit-panel-head">
          <span class="audit-num">审计协议 II</span>
          <h4>关键试剂 / 常数 / 代码“魔法数字”出身溯源与敏感性推演</h4>
        </div>
        <div class="table-scroll">
          <table class="fp-table">
            <thead>
              <tr>
                <th>试剂 / 参数 / 阈值</th>
                <th>出身鉴定与原始出处</th>
                <th>分子机理 / 算术依据</th>
                <th>翻倍或减半的敏感性后果</th>
              </tr>
            </thead>
            <tbody>{prov_rows}</tbody>
          </table>
        </div>
      </div>

      <!-- Protocol 3 -->
      <div class="audit-panel" id="audit_{esc(ch_id)}_env">
        <div class="audit-panel-head">
          <span class="audit-num">审计协议 III</span>
          <h4>四象限适用边界与“静默翻车”预警契约（Operating Envelope）</h4>
        </div>
        <div class="envelope-grid">
          <div class="env-card env-valid">
            <div class="env-title">✅ ① 准入前提（何时可以使用）</div>
            <p>{sanitize_rich_inline(oe.get("when_valid", ""))}</p>
          </div>
          <div class="env-card env-nogo">
            <div class="env-title">🚫 ② 绝对禁区（何时严禁使用）</div>
            <p>{sanitize_rich_inline(oe.get("hard_no_go", ""))}</p>
          </div>
          <div class="env-card env-silent">
            <div class="env-title">⚠️ ③ 静默翻车区（程序不报错、图很漂亮，但结论 100% 错误！）</div>
            <p>{sanitize_rich_inline(oe.get("silent_failure", ""))}</p>
          </div>
          <div class="env-card env-qc">
            <div class="env-title">🔒 ④ 前置质控锁（满足什么核验才可采信）</div>
            <p>{sanitize_rich_inline(oe.get("required_qc", ""))}</p>
          </div>
        </div>
      </div>

      <!-- Protocol 4 -->
      <div class="audit-panel" id="audit_{esc(ch_id)}_plot">
        <div class="audit-panel-head">
          <span class="audit-num">审计协议 IV</span>
          <h4>图谱法医解剖室：{esc(pf.get("plot_name", ""))}</h4>
        </div>
        <div class="plot-meta-grid">
          <div class="plot-meta-item">
            <span class="calc-label">图上 1 个几何元素代表什么实体？</span>
            <p>{sanitize_rich_inline(pf.get("one_element_represents", ""))}</p>
          </div>
          <div class="plot-meta-item">
            <span class="calc-label">横坐标（X 轴）算术定义与尺度含义</span>
            <p>{sanitize_rich_inline(pf.get("x_axis_math_and_unit", ""))}</p>
          </div>
          <div class="plot-meta-item">
            <span class="calc-label">纵坐标（Y 轴）算术定义与尺度含义</span>
            <p>{sanitize_rich_inline(pf.get("y_axis_math_and_unit", ""))}</p>
          </div>
        </div>
        <div class="dual-svg-grid">
          <figure class="svg-card svg-healthy">
            <div class="svg-tag tag-ok">✓ 真实健康信号图谱特征</div>
            {prepare_svg(pf.get("healthy_svg", ""), pf.get("plot_name", "") + " 健康图谱")}
          </figure>
          <figure class="svg-card svg-artifact">
            <div class="svg-tag tag-bad">✗ 典型病态/伪影翻车图谱特征</div>
            {prepare_svg(pf.get("artifact_svg", ""), pf.get("plot_name", "") + " 病态伪影图谱")}
          </figure>
        </div>
        <div class="forensics-guide-box">
          <strong>🔍 肉眼鉴伪法医指南：</strong>{sanitize_rich_inline(pf.get("forensics_guide", ""))}
        </div>
      </div>

      <!-- Protocol 5 -->
      <div class="audit-panel" id="audit_{esc(ch_id)}_verdict">
        <div class="audit-panel-head">
          <span class="audit-num">审计协议 V</span>
          <h4>管线上下游耦合契约与同类方法正面选型裁决</h4>
        </div>
        <div class="coupling-strip">
          <div class="coup-node"><strong>上游输入契约：</strong>{sanitize_rich_inline(pv.get("upstream_input", ""))}</div>
          <div class="coup-arrow">➔</div>
          <div class="coup-node"><strong>下游消费契约：</strong>{sanitize_rich_inline(pv.get("downstream_consumer", ""))}</div>
        </div>
        <p class="coupling-warn"><strong>⚡ 错配警告：</strong>{sanitize_rich_inline(pv.get("coupling_warning", ""))}</p>
        <div class="table-scroll">
          <table class="fp-table">
            <thead><tr>{comp_headers}</tr></thead>
            <tbody>{comp_rows}</tbody>
          </table>
        </div>
        <div class="verdict-callout">
          <strong>🔨 最终场景选型判决（拒绝和稀泥）：</strong>{sanitize_rich_inline(pv.get("final_verdict", ""))}
        </div>
      </div>
    </section>
    """


def _render_chapter(ch: dict, idx: int) -> str:
    ch_id = ch.get("chapter_id", f"ch{idx + 1:02d}")
    op = ch.get("opening_puzzle", {})
    core_qs = "".join(f"<li>{esc(q)}</li>" for q in op.get("core_questions", []))

    sections_html = []
    for sec in ch.get("sections", []):
        sec_id = sec.get("section_id", f"{ch_id}_s")
        para_rows = []
        for p in sec.get("paragraphs", []):
            pid = esc(p.get("pid", f"{sec_id}_p"))
            plain_preview = re.sub(r"<[^>]+>", "", p.get("html", ""))[:72]
            notes_cards = ""
            for mn in p.get("margin_notes", []):
                notes_cards += (
                    f'<aside class="margin-note-card">'
                    f'<div class="mn-term">{esc(mn.get("term", ""))}</div>'
                    f'<div class="mn-row"><span class="mn-k">词源</span>{esc(mn.get("etymology", ""))}</div>'
                    f'<div class="mn-row"><span class="mn-k">实体</span>{esc(mn.get("entity", ""))}</div>'
                    f'<div class="mn-anchor">{esc(mn.get("plain_anchor", ""))}</div>'
                    f"</aside>"
                )
            para_rows.append(
                f'<div class="three-rail-row" id="{pid}">'
                f'  <div class="prose-cell">'
                f'    <p class="fp-para">{sanitize_rich_inline(p.get("html", ""))}'
                f'      <button type="button" class="pin-q-btn inline-pin" '
                f'        data-ch="{esc(ch_id)}" data-sec="{esc(sec_id)}" data-block="{pid}" '
                f'        data-excerpt="{esc(plain_preview)}" title="在此段旁记下你的牛角尖追问">📌 追问</button>'
                f"    </p>"
                f"  </div>"
                f'  <div class="margin-cell">{notes_cards}</div>'
                f"</div>"
            )

        fig_html = ""
        if sec.get("svg_figure"):
            fg = sec["svg_figure"]
            fig_html = (
                f'<figure class="chapter-svg-figure" id="{esc(fg.get("fig_id", ""))}">'
                f'  <div class="fig-svg-wrap">{prepare_svg(fg.get("svg", ""), fg.get("title", ""))}</div>'
                f'  <figcaption class="fig-caption"><strong>{esc(fg.get("title", ""))}</strong> — {sanitize_rich_inline(fg.get("caption", ""))}</figcaption>'
                f"</figure>"
            )

        boxes_html = "\n".join(_render_box(ch_id, sec_id, b) for b in sec.get("boxes", []))

        sections_html.append(
            f'<section class="fp-section" id="{esc(sec_id)}">'
            f'  <div class="sec-header">'
            f'    <span class="sec-num">SECTION {esc(sec.get("number", ""))}</span>'
            f'    <h2 class="sec-title">{esc(sec.get("title", ""))}</h2>'
            f'    <p class="sec-epigraph">🎯 本节攻坚问题：{esc(sec.get("epigraph_question", ""))}</p>'
            f"  </div>"
            f'  {"".join(para_rows)}'
            f"  {fig_html}"
            f"  {boxes_html}"
            f"</section>"
        )

    hc_html = _render_hand_calc(ch_id, ch["hand_calc_ledger"]) if ch.get("hand_calc_ledger") else ""
    ap_html = _render_audit_protocols(ch_id, ch["audit_protocols"]) if ch.get("audit_protocols") else ""

    checks_html = ""
    if ch.get("concept_checks"):
        cc_items = ""
        for i, cc in enumerate(ch["concept_checks"], 1):
            cc_items += (
                f'<details class="cc-card" id="{esc(cc.get("check_id", f"{ch_id}_cc{i}"))}">'
                f'  <summary class="cc-summary"><strong>反事实诊断思考题 {i}：</strong>{sanitize_rich_inline(cc.get("question", ""))}</summary>'
                f'  <div class="cc-answer">{sanitize_rich_inline(cc.get("answer_analysis", ""))}</div>'
                f"</details>"
            )
        checks_html = (
            f'<section class="concept-checks-sec" id="checks_{esc(ch_id)}">'
            f"  <h3>🧠 章末反事实概念辨析（检验是否真正看穿边界）</h3>"
            f"  {cc_items}"
            f"</section>"
        )

    refs_html = ""
    if ch.get("primary_sources"):
        r_items = "".join(
            f'<li><strong>{esc(r.get("citation", ""))}</strong> '
            f'<span class="ref-id">[{esc(r.get("identifier", ""))}]</span> — '
            f'<em>{esc(r.get("role", ""))}</em></li>'
            for r in ch["primary_sources"]
        )
        refs_html = (
            f'<section class="refs-sec" id="refs_{esc(ch_id)}">'
            f"  <h3>📚 一手权威文献与历史出处档案</h3>"
            f"  <ol class=\"refs-list\">{r_items}</ol>"
            f"</section>"
        )

    active_cls = " active-chapter" if idx == 0 else " hidden-chapter"
    return f"""
    <article class="fp-chapter{active_cls}" id="chapter_{esc(ch_id)}" data-chapter-id="{esc(ch_id)}">
      <header class="chapter-hero">
        <div class="ch-meta-bar">
          <span class="ch-no-pill">CHAPTER {esc(ch.get("chapter_no", idx + 1))}</span>
          <span class="ch-time-pill">⏱ 深度精读约 {esc(ch.get("reading_minutes", 35))} 分钟</span>
          <span class="ch-ref-pill">📖 {len(ch.get("primary_sources", []))} 篇一手文献锚定</span>
        </div>
        <h1 class="ch-main-title">{esc(ch.get("title", ""))}</h1>
        <p class="ch-subtitle">{esc(ch.get("subtitle", ""))}</p>

        <div class="opening-puzzle-card">
          <div class="op-kicker">OPENING PUZZLE · 历史与实战悬念引入</div>
          <h3 class="op-title">{esc(op.get("hook_title", ""))}</h3>
          <p class="op-narrative">{sanitize_rich_inline(op.get("narrative", ""))}</p>
          <div class="op-questions">
            <strong>读完本章，你将彻底算清并回答以下牛角尖问题：</strong>
            <ul>{core_qs}</ul>
          </div>
        </div>
      </header>

      {"".join(sections_html)}
      {hc_html}
      {ap_html}
      {checks_html}
      {refs_html}
    </article>
    """


def compile_book_html(book: dict, chapters: list[dict]) -> str:
    slug = book.get("slug", "first_principles_book")
    lens_key = book.get("lens", "bio-med")
    lens_icon, lens_label = LENS_META.get(lens_key, LENS_META["general-stem"])
    accent_key = (book.get("accent") or "cobalt").lower()
    light_acc, dark_acc, tint_acc = ACCENT_PRESETS.get(accent_key, ACCENT_PRESETS["cobalt"])

    loaded_by_id = {c.get("chapter_id"): c for c in chapters}
    nav_items_html = ""
    for node in book.get("syllabus_nodes", []):
        cid = node.get("chapter_id", "")
        is_pub = cid in loaded_by_id
        ch_obj = loaded_by_id.get(cid)
        sec_links = ""
        if ch_obj:
            for s in ch_obj.get("sections", []):
                sec_links += (
                    f'<li><a href="#{esc(s.get("section_id", ""))}" '
                    f'class="nav-sec-link" data-jump-ch="{esc(cid)}">'
                    f'{esc(s.get("number", ""))} {esc(s.get("title", ""))}</a></li>'
                )
            if ch_obj.get("hand_calc_ledger"):
                lid = ch_obj["hand_calc_ledger"].get("ledger_id", "")
                sec_links += f'<li><a href="#{esc(lid)}" class="nav-sec-link nav-special" data-jump-ch="{esc(cid)}">🧮 五步纸笔手算沙盘</a></li>'
            if ch_obj.get("audit_protocols"):
                sec_links += f'<li><a href="#audit_{esc(cid)}" class="nav-sec-link nav-special" data-jump-ch="{esc(cid)}">🔬 五大钻牛角尖审计</a></li>'
        status_cls = "nav-ch-published" if is_pub else "nav-ch-planned"
        btn_attr = f'data-switch-ch="{esc(cid)}"' if is_pub else 'disabled title="待逐章撰写的规划章节"'
        badge = "已编译" if is_pub else "规划中"
        nav_items_html += f"""
        <div class="nav-ch-block {status_cls}">
          <button type="button" class="nav-ch-btn" {btn_attr}>
            <span class="nav-ch-layer">{esc(node.get("layer", f"Ch.{node.get('order', '')}"))} · {badge}</span>
            <span class="nav-ch-title">{esc(node.get("title", ""))}</span>
          </button>
          {f'<ul class="nav-sec-list">{sec_links}</ul>' if sec_links else f'<p class="nav-unlock-hint">{esc(node.get("unlocks_question", ""))}</p>'}
        </div>
        """

    chapters_rendered = "\n".join(_render_chapter(ch, idx) for idx, ch in enumerate(chapters))
    storage_key_json = json.dumps(f"fp_textbook_q_{slug}")
    slug_json = json.dumps(slug)
    book_title_json = json.dumps(book.get("title", ""))

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(book.get("title", ""))} — 美式第一性原理电子教材</title>
  <style>
    :root {{
      --bg-paper: #FAF8F3;
      --bg-surface: #FFFFFF;
      --bg-subtle: #F2EFE8;
      --ink-primary: #18181B;
      --ink-secondary: #3F3F46;
      --ink-muted: #6B7280;
      --border-line: #E2DDD3;
      --border-strong: #C8C1B4;
      --accent: {light_acc};
      --accent-tint: {tint_acc};
      --ok-ink: #166534;
      --ok-bg: #F0FDF4;
      --warn-ink: #9A3412;
      --warn-bg: #FFF7ED;
      --bad-ink: #991B1B;
      --bad-bg: #FEF2F2;
      --code-bg: #181A20;
      --code-ink: #F1F5F9;
      --font-sans: "PingFang SC", "Hiragino Sans GB", -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans CJK SC", sans-serif;
      --font-serif: "Charter", "Source Serif 4", "Songti SC", "STSong", Georgia, serif;
      --font-mono: "JetBrains Mono", "SFMono-Regular", Menlo, Consolas, monospace;
    }}
    html[data-theme="dark"] {{
      --bg-paper: #121418;
      --bg-surface: #1A1D24;
      --bg-subtle: #222630;
      --ink-primary: #ECEFF4;
      --ink-secondary: #CBD5E1;
      --ink-muted: #94A3B8;
      --border-line: #2E3442;
      --border-strong: #475569;
      --accent: {dark_acc};
      --accent-tint: rgba(96, 165, 250, 0.14);
      --ok-ink: #86EFAC;
      --ok-bg: rgba(22, 101, 52, 0.24);
      --warn-ink: #FDBA74;
      --warn-bg: rgba(154, 52, 18, 0.24);
      --bad-ink: #FCA5A5;
      --bad-bg: rgba(153, 27, 27, 0.26);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg-paper);
      color: var(--ink-primary);
      font-family: var(--font-sans);
      line-height: 1.78;
      font-size: 16.5px;
      -webkit-font-smoothing: antialiased;
    }}
    /* Sticky Top Masthead */
    .top-bar {{
      position: sticky;
      top: 0;
      z-index: 50;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 24px;
      background: var(--bg-surface);
      border-bottom: 2px solid var(--ink-primary);
    }}
    .brand-group {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .edition-tag {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      padding: 3px 8px;
      background: var(--ink-primary);
      color: var(--bg-surface);
    }}
    .lens-pill {{
      font-size: 12.5px;
      font-weight: 600;
      padding: 3px 10px;
      border: 1px solid var(--border-strong);
      background: var(--bg-subtle);
      color: var(--ink-secondary);
    }}
    .top-actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .ctrl-btn {{
      cursor: pointer;
      font-family: var(--font-sans);
      font-size: 13px;
      font-weight: 600;
      padding: 6px 12px;
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
      color: var(--ink-primary);
      transition: background 0.15s, border-color 0.15s;
    }}
    .ctrl-btn:hover {{ border-color: var(--accent); background: var(--accent-tint); }}
    .ctrl-btn.primary-ctrl {{
      background: var(--accent);
      color: #FFFFFF;
      border-color: var(--accent);
    }}
    html[data-theme="dark"] .ctrl-btn.primary-ctrl {{ color: #0F172A; }}

    /* Three-Rail Layout */
    .book-shell {{
      max-width: 1540px;
      margin: 0 auto;
      display: grid;
      grid-template-columns: 270px minmax(0, 1fr);
      gap: 32px;
      padding: 28px 24px 96px;
    }}
    .left-rail {{
      position: sticky;
      top: 68px;
      align-self: start;
      max-height: calc(100vh - 88px);
      overflow-y: auto;
      padding-right: 10px;
      border-right: 1px solid var(--border-line);
    }}
    .anchor-mission-box {{
      padding: 12px 14px;
      background: var(--bg-subtle);
      border-left: 3px solid var(--accent);
      font-size: 13px;
      line-height: 1.55;
      margin-bottom: 18px;
    }}
    .anchor-mission-box strong {{ display: block; font-size: 11.5px; letter-spacing: 0.05em; color: var(--accent); margin-bottom: 4px; }}
    .nav-heading {{
      font-family: var(--font-mono);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ink-muted);
      margin: 0 0 10px;
    }}
    .nav-ch-block {{ margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px dashed var(--border-line); }}
    .nav-ch-btn {{
      width: 100%;
      text-align: left;
      background: none;
      border: none;
      padding: 4px 0;
      cursor: pointer;
      color: var(--ink-primary);
    }}
    .nav-ch-btn:disabled {{ cursor: not-allowed; opacity: 0.58; }}
    .nav-ch-layer {{ display: block; font-family: var(--font-mono); font-size: 11px; color: var(--accent); font-weight: 700; }}
    .nav-ch-title {{ display: block; font-size: 13.5px; font-weight: 700; line-height: 1.4; margin-top: 2px; }}
    .nav-sec-list {{ list-style: none; padding-left: 10px; margin: 6px 0 0; border-left: 2px solid var(--border-line); }}
    .nav-sec-list li {{ margin: 4px 0; }}
    .nav-sec-link {{
      text-decoration: none;
      font-size: 12.5px;
      color: var(--ink-secondary);
      display: block;
      line-height: 1.4;
    }}
    .nav-sec-link:hover {{ color: var(--accent); }}
    .nav-special {{ font-weight: 600; color: var(--accent); }}
    .nav-unlock-hint {{ font-size: 12px; color: var(--ink-muted); margin: 4px 0 0; line-height: 1.4; }}

    /* Chapter Visibility */
    .hidden-chapter {{ display: none; }}
    .chapter-hero {{
      max-width: 1040px;
      padding-bottom: 24px;
      margin-bottom: 32px;
      border-bottom: 2px solid var(--ink-primary);
    }}
    .ch-meta-bar {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }}
    .ch-no-pill, .ch-time-pill, .ch-ref-pill {{
      font-family: var(--font-mono);
      font-size: 12px;
      padding: 3px 9px;
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
    }}
    .ch-no-pill {{ background: var(--accent); color: #FFF; border-color: var(--accent); font-weight: 700; }}
    html[data-theme="dark"] .ch-no-pill {{ color: #0F172A; }}
    .ch-main-title {{
      font-family: var(--font-serif);
      font-size: 32px;
      line-height: 1.28;
      margin: 0 0 10px;
      letter-spacing: -0.01em;
    }}
    .ch-subtitle {{ font-size: 17.5px; color: var(--ink-secondary); margin: 0 0 22px; }}

    .opening-puzzle-card {{
      background: var(--bg-surface);
      border: 1px solid var(--border-strong);
      border-left: 5px solid var(--accent);
      padding: 20px 24px;
    }}
    .op-kicker {{ font-family: var(--font-mono); font-size: 11.5px; font-weight: 700; color: var(--accent); letter-spacing: 0.06em; }}
    .op-title {{ margin: 6px 0 10px; font-size: 19px; }}
    .op-narrative {{ margin: 0 0 14px; color: var(--ink-secondary); }}
    .op-questions {{ background: var(--bg-subtle); padding: 12px 16px; font-size: 14.5px; }}
    .op-questions ul {{ margin: 6px 0 0; padding-left: 20px; }}

    /* Center + Right Margin Note Grid */
    .fp-section {{ margin-bottom: 48px; }}
    .sec-header {{ max-width: 760px; margin-bottom: 18px; }}
    .sec-num {{ font-family: var(--font-mono); font-size: 12px; font-weight: 700; color: var(--accent); letter-spacing: 0.07em; }}
    .sec-title {{ font-family: var(--font-serif); font-size: 24px; margin: 4px 0 6px; line-height: 1.32; }}
    .sec-epigraph {{ margin: 0; font-size: 14.5px; color: var(--ink-muted); font-weight: 500; }}

    .three-rail-row {{
      display: grid;
      grid-template-columns: minmax(0, 740px) 285px;
      gap: 28px;
      align-items: start;
      margin-bottom: 16px;
    }}
    .fp-para {{
      margin: 0;
      text-align: justify;
      color: var(--ink-primary);
    }}
    .pin-q-btn {{
      cursor: pointer;
      font-size: 11.5px;
      padding: 2px 7px;
      margin-left: 6px;
      border: 1px solid var(--border-strong);
      background: var(--bg-subtle);
      color: var(--ink-muted);
      border-radius: 2px;
      vertical-align: middle;
      opacity: 0.65;
      transition: opacity 0.15s, color 0.15s, border-color 0.15s;
    }}
    .pin-q-btn:hover {{ opacity: 1; color: var(--accent); border-color: var(--accent); }}

    .margin-cell {{ display: flex; flex-direction: column; gap: 10px; }}
    .margin-note-card {{
      background: var(--bg-surface);
      border: 1px solid var(--border-line);
      border-top: 3px solid var(--accent);
      padding: 10px 12px;
      font-size: 12.5px;
      line-height: 1.5;
    }}
    .mn-term {{ font-weight: 700; font-size: 13px; color: var(--ink-primary); margin-bottom: 4px; }}
    .mn-row {{ color: var(--ink-secondary); margin-bottom: 3px; }}
    .mn-k {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      padding: 0 4px;
      margin-right: 5px;
      background: var(--bg-subtle);
      border: 1px solid var(--border-line);
    }}
    .mn-anchor {{
      margin-top: 5px;
      padding-top: 5px;
      border-top: 1px dashed var(--border-line);
      color: var(--ink-primary);
      font-weight: 500;
    }}

    /* Figures */
    .chapter-svg-figure {{
      max-width: 1040px;
      margin: 22px 0 26px;
      background: var(--bg-surface);
      border: 1px solid var(--border-strong);
      padding: 16px 18px;
    }}
    .fig-svg-wrap svg {{ width: 100%; height: auto; display: block; }}
    .fig-caption {{
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px solid var(--border-line);
      font-size: 13.5px;
      color: var(--ink-secondary);
      line-height: 1.6;
    }}

    /* Four + One American Textbook Boxes */
    .fp-box {{
      max-width: 1040px;
      margin: 20px 0;
      background: var(--bg-surface);
      border: 1px solid var(--border-strong);
    }}
    .box-prereq {{ border-left: 5px solid #0F766E; }}
    .box-history {{ border-left: 5px solid #B45309; }}
    .box-deep {{ border-left: 5px solid #1D4ED8; }}
    .box-project {{ border-left: 5px solid #6D28D9; }}
    .box-patch {{ border-left: 5px solid #BE185D; }}
    .fp-box-summary {{
      cursor: pointer;
      list-style: none;
      padding: 13px 18px;
      background: var(--bg-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .fp-box-summary::-webkit-details-marker {{ display: none; }}
    .fp-box-kicker {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      margin-right: 10px;
      padding: 2px 7px;
      background: var(--bg-surface);
      border: 1px solid var(--border-strong);
    }}
    .fp-box-title {{ font-weight: 700; font-size: 15.5px; }}
    .fp-box-toggle-hint {{ font-size: 12px; color: var(--ink-muted); white-space: nowrap; }}
    .fp-box-body {{ padding: 16px 20px 18px; }}
    .fp-box-toolbar {{ display: flex; justify-content: flex-end; margin-bottom: 6px; }}
    .box-para {{ margin: 0 0 12px; font-size: 15px; }}
    .fp-code {{
      background: var(--code-bg);
      color: var(--code-ink);
      padding: 14px 16px;
      overflow-x: auto;
      font-family: var(--font-mono);
      font-size: 13px;
      line-height: 1.6;
      margin: 12px 0;
    }}
    .box-citations {{ font-size: 13px; color: var(--ink-secondary); background: var(--bg-subtle); padding: 10px 14px; margin-top: 10px; }}
    .box-citations ul {{ margin: 4px 0 0; padding-left: 18px; }}

    /* Hand-Calculation 5-Stage Sandbox */
    .hand-calc-workbench {{
      max-width: 1040px;
      margin: 40px 0;
      border: 2px solid var(--ink-primary);
      background: var(--bg-surface);
    }}
    .hc-masthead {{
      padding: 18px 22px;
      background: var(--bg-subtle);
      border-bottom: 2px solid var(--ink-primary);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    .hc-eyebrow {{ font-family: var(--font-mono); font-size: 11px; font-weight: 700; letter-spacing: 0.08em; color: var(--accent); display: block; }}
    .hc-title {{ margin: 4px 0 0; font-family: var(--font-serif); font-size: 22px; }}
    .hc-verified-pill {{
      font-family: var(--font-mono);
      font-size: 12px;
      padding: 5px 10px;
      background: var(--ok-bg);
      color: var(--ok-ink);
      border: 1px solid var(--ok-ink);
      font-weight: 600;
    }}
    .hc-stage {{ padding: 20px 22px; border-bottom: 1px solid var(--border-line); }}
    .hc-stage:last-child {{ border-bottom: none; }}
    .hc-stage-tag {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 700;
      padding: 2px 8px;
      background: var(--ink-primary);
      color: var(--bg-surface);
      margin-bottom: 10px;
    }}
    .hc-stage-naive {{ background: var(--warn-bg); }}
    .naive-calc-box {{
      font-family: var(--font-mono);
      font-size: 13.5px;
      padding: 12px 14px;
      background: var(--bg-surface);
      border-left: 4px solid var(--warn-ink);
      margin: 10px 0;
    }}
    .naive-verdict {{ color: var(--warn-ink); margin: 8px 0 0; }}

    .table-caption {{ font-weight: 700; font-size: 14px; margin-bottom: 8px; }}
    .table-scroll {{ overflow-x: auto; }}
    .fp-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
      margin-bottom: 10px;
    }}
    .fp-table th, .fp-table td {{
      border: 1px solid var(--border-strong);
      padding: 8px 11px;
      text-align: left;
      vertical-align: top;
    }}
    .fp-table th {{ background: var(--bg-subtle); font-weight: 700; }}
    .fp-table tr.hi-source-row td {{
      background: var(--accent-tint);
      border-color: var(--accent);
      font-weight: 600;
    }}
    .trap-list {{ margin: 8px 0 0; padding-left: 20px; font-size: 13.5px; color: var(--ink-secondary); }}

    .stepper-controls {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }}
    .step-pill-bar {{ display: flex; gap: 5px; flex-wrap: wrap; }}
    .step-pill, .stepper-nav-btn, .stepper-all-btn {{
      cursor: pointer;
      font-size: 12.5px;
      font-weight: 600;
      padding: 5px 10px;
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
      color: var(--ink-primary);
    }}
    .step-pill.active {{ background: var(--accent); color: #FFF; border-color: var(--accent); }}
    html[data-theme="dark"] .step-pill.active {{ color: #0F172A; }}
    .hidden-step {{ display: none; }}
    .step-detail-card {{
      border: 1px solid var(--accent);
      background: var(--bg-subtle);
      padding: 16px 18px;
      margin-bottom: 10px;
    }}
    .step-card-header {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }}
    .step-badge {{ font-family: var(--font-mono); font-size: 11px; font-weight: 700; padding: 2px 7px; background: var(--accent); color: #FFF; }}
    html[data-theme="dark"] .step-badge {{ color: #0F172A; }}
    .step-target-tag {{ margin-left: auto; font-family: var(--font-mono); font-size: 12px; color: var(--ink-secondary); }}
    .step-calc-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 12px;
      margin-bottom: 10px;
    }}
    .calc-label {{ display: block; font-size: 11.5px; font-weight: 700; color: var(--ink-muted); margin-bottom: 3px; }}
    .calc-val {{ background: var(--bg-surface); padding: 8px 10px; border: 1px solid var(--border-line); font-size: 13.5px; }}
    .mono-calc {{ font-family: var(--font-mono); }}
    .calc-res {{ font-family: var(--font-mono); font-weight: 700; color: var(--accent); font-size: 15px; }}
    .step-intuition {{ margin: 8px 0 0; font-size: 14px; }}

    /* Your Turn Masked Cells */
    .yt-trigger-btn {{
      cursor: pointer;
      font-size: 12px;
      font-weight: 700;
      padding: 4px 8px;
      background: var(--accent-tint);
      color: var(--accent);
      border: 1px dashed var(--accent);
    }}
    .yt-revealed-val {{ font-family: var(--font-mono); font-weight: 700; color: var(--ok-ink); }}
    .hidden {{ display: none !important; }}
    .yt-card {{
      margin-top: 12px;
      padding: 14px 16px;
      border: 1px dashed var(--accent);
      background: var(--bg-subtle);
    }}
    .yt-card-title {{ font-weight: 700; font-size: 14px; margin-bottom: 4px; }}
    .yt-prompt {{ margin: 0 0 8px; font-size: 13.5px; }}
    .yt-input-row {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
    .yt-input {{
      padding: 6px 10px;
      font-family: var(--font-mono);
      font-size: 13.5px;
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
      color: var(--ink-primary);
      width: 180px;
    }}
    .yt-check-btn {{
      cursor: pointer;
      padding: 6px 12px;
      font-size: 13px;
      font-weight: 600;
      background: var(--accent);
      color: #FFF;
      border: none;
    }}
    html[data-theme="dark"] .yt-check-btn {{ color: #0F172A; }}
    .yt-feedback {{ font-size: 13px; font-weight: 700; }}
    .yt-derivation {{ margin-top: 10px; padding: 10px 12px; background: var(--bg-surface); border-left: 3px solid var(--ok-ink); font-size: 13.5px; }}

    /* Local CSS Mathematical Equations */
    .formula-display-card {{
      padding: 20px 24px;
      margin: 12px 0 16px;
      background: var(--bg-subtle);
      border: 1px solid var(--border-strong);
      text-align: center;
      overflow-x: auto;
    }}
    .fp-eq {{
      display: inline-flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      font-family: var(--font-serif);
      font-size: 21px;
    }}
    .eq-frac {{
      display: inline-flex;
      flex-direction: column;
      align-items: center;
      vertical-align: middle;
      margin: 0 4px;
    }}
    .eq-num {{ border-bottom: 1.8px solid var(--ink-primary); padding: 0 6px 2px; line-height: 1.25; }}
    .eq-den {{ padding: 2px 6px 0; line-height: 1.25; }}
    .eq-sym {{
      cursor: pointer;
      padding: 1px 5px;
      border-radius: 3px;
      border-bottom: 2px dotted var(--accent);
      transition: background 0.15s;
    }}
    .eq-sym:hover, .eq-sym.sym-active {{
      background: var(--accent);
      color: #FFF;
    }}
    html[data-theme="dark"] .eq-sym:hover, html[data-theme="dark"] .eq-sym.sym-active {{ color: #0F172A; }}
    .sym-map-row.sym-active td {{ background: var(--accent-tint); border-color: var(--accent); font-weight: 600; }}
    .hover-tip {{ font-size: 13px; color: var(--ink-muted); }}

    .genealogy-consensus-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 16px;
      margin-top: 16px;
    }}
    .genealogy-card, .consensus-card {{
      padding: 16px 18px;
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
      font-size: 14px;
    }}
    .gc-label {{ font-family: var(--font-mono); font-size: 11.5px; font-weight: 700; margin-bottom: 8px; color: var(--ink-muted); }}
    .consensus-badge {{ font-weight: 700; font-size: 14.5px; padding: 6px 10px; margin-bottom: 10px; border: 1px solid currentColor; }}
    .cons-green .consensus-badge {{ color: var(--ok-ink); background: var(--ok-bg); }}
    .cons-yellow .consensus-badge {{ color: var(--warn-ink); background: var(--warn-bg); }}
    .cons-red .consensus-badge {{ color: var(--bad-ink); background: var(--bad-bg); }}
    .dissent-list ul {{ margin: 6px 0 0; padding-left: 18px; font-size: 13px; }}

    /* Five Deep-Audit Protocols */
    .audit-dashboard {{ max-width: 1040px; margin: 44px 0; }}
    .audit-banner {{
      padding: 18px 22px;
      background: var(--ink-primary);
      color: var(--bg-surface);
    }}
    .audit-banner .hc-eyebrow {{ color: #FBBF24; }}
    .audit-banner h3 {{ margin: 4px 0 0; font-size: 20px; }}
    .audit-panel {{
      border: 1px solid var(--border-strong);
      border-top: none;
      background: var(--bg-surface);
      padding: 20px 22px;
    }}
    .audit-panel-head {{ display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }}
    .audit-num {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 700;
      padding: 3px 8px;
      background: var(--accent);
      color: #FFF;
    }}
    html[data-theme="dark"] .audit-num {{ color: #0F172A; }}
    .audit-panel-head h4 {{ margin: 0; font-size: 17.5px; }}

    .mech-five-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}
    .mech-card {{ padding: 12px 14px; background: var(--bg-subtle); border: 1px solid var(--border-line); font-size: 14px; }}
    .mech-card-wide {{ grid-column: 1 / -1; border-left: 4px solid var(--accent); }}
    .mech-q {{ display: block; font-weight: 700; font-size: 13px; color: var(--accent); margin-bottom: 6px; }}
    .mech-card p {{ margin: 0; }}

    .mini-tag {{ display: inline-block; font-family: var(--font-mono); font-size: 11.5px; color: var(--ink-muted); }}
    .origin-pill {{
      display: inline-block;
      font-size: 11.5px;
      font-weight: 700;
      padding: 2px 7px;
      background: var(--accent-tint);
      color: var(--accent);
      border: 1px solid var(--accent);
      margin-bottom: 4px;
    }}

    .envelope-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}
    .env-card {{ padding: 14px 16px; border: 1px solid var(--border-strong); font-size: 14px; }}
    .env-card p {{ margin: 6px 0 0; }}
    .env-title {{ font-weight: 700; font-size: 14.5px; }}
    .env-valid {{ background: var(--ok-bg); border-color: var(--ok-ink); }}
    .env-nogo {{ background: var(--bg-subtle); }}
    .env-silent {{ background: var(--bad-bg); border: 2px solid var(--bad-ink); grid-column: 1 / -1; }}
    .env-silent .env-title {{ color: var(--bad-ink); }}
    .env-qc {{ background: var(--warn-bg); border-color: var(--warn-ink); grid-column: 1 / -1; }}

    .plot-meta-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .plot-meta-item {{ padding: 12px 14px; background: var(--bg-subtle); border: 1px solid var(--border-line); font-size: 13.5px; }}
    .plot-meta-item p {{ margin: 4px 0 0; }}
    .dual-svg-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-bottom: 14px;
    }}
    .svg-card {{ margin: 0; padding: 12px; border: 1px solid var(--border-strong); background: var(--bg-paper); }}
    .svg-card svg {{ width: 100%; height: auto; display: block; }}
    .svg-tag {{ font-family: var(--font-mono); font-size: 12px; font-weight: 700; margin-bottom: 8px; padding: 3px 8px; display: inline-block; }}
    .tag-ok {{ background: var(--ok-bg); color: var(--ok-ink); border: 1px solid var(--ok-ink); }}
    .tag-bad {{ background: var(--bad-bg); color: var(--bad-ink); border: 1px solid var(--bad-ink); }}
    .forensics-guide-box {{ padding: 12px 16px; background: var(--bg-subtle); border-left: 4px solid var(--accent); font-size: 14px; }}

    .coupling-strip {{ display: flex; align-items: stretch; gap: 10px; margin-bottom: 10px; flex-wrap: wrap; }}
    .coup-node {{ flex: 1; min-width: 240px; padding: 12px 14px; background: var(--bg-subtle); border: 1px solid var(--border-line); font-size: 13.5px; }}
    .coup-arrow {{ display: flex; align-items: center; font-weight: 700; color: var(--accent); font-size: 20px; }}
    .coupling-warn {{ font-size: 13.5px; color: var(--warn-ink); margin: 0 0 14px; }}
    .verdict-callout {{ padding: 14px 16px; background: var(--accent-tint); border-left: 4px solid var(--accent); font-size: 14.5px; }}

    /* Concept checks & References */
    .concept-checks-sec, .refs-sec {{ max-width: 1040px; margin: 36px 0; }}
    .cc-card {{ border: 1px solid var(--border-strong); background: var(--bg-surface); margin-bottom: 10px; }}
    .cc-summary {{ cursor: pointer; padding: 12px 16px; background: var(--bg-subtle); font-size: 14.5px; }}
    .cc-answer {{ padding: 14px 18px; font-size: 14.5px; border-top: 1px solid var(--border-line); }}
    .refs-list {{ font-size: 13.5px; color: var(--ink-secondary); padding-left: 20px; }}
    .refs-list li {{ margin-bottom: 8px; }}
    .ref-id {{ font-family: var(--font-mono); font-size: 12px; color: var(--accent); }}

    /* Question Notebook Modal / Drawer */
    .q-drawer-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.45);
      z-index: 90;
      display: flex;
      justify-content: flex-end;
    }}
    .q-drawer {{
      width: min(520px, 94vw);
      height: 100%;
      background: var(--bg-surface);
      border-left: 2px solid var(--ink-primary);
      padding: 20px 22px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      overflow-y: auto;
    }}
    .q-drawer-head {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-line); padding-bottom: 10px; }}
    .q-form-box {{ background: var(--bg-subtle); padding: 12px 14px; border: 1px solid var(--border-strong); }}
    .q-textarea {{
      width: 100%;
      min-height: 78px;
      margin-top: 6px;
      padding: 8px 10px;
      font-family: var(--font-sans);
      font-size: 13.5px;
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
      color: var(--ink-primary);
    }}
    .q-item-card {{ border: 1px solid var(--border-line); padding: 10px 12px; margin-bottom: 8px; background: var(--bg-paper); font-size: 13.5px; }}
    .q-item-meta {{ font-family: var(--font-mono); font-size: 11px; color: var(--accent); margin-bottom: 4px; display: flex; justify-content: space-between; }}

    @media (max-width: 1180px) {{
      .three-rail-row {{ grid-template-columns: 1fr; gap: 10px; }}
      .margin-cell {{ flex-direction: row; flex-wrap: wrap; }}
      .margin-note-card {{ flex: 1 1 260px; }}
    }}
    @media (max-width: 900px) {{
      .book-shell {{ grid-template-columns: 1fr; }}
      .left-rail {{ position: static; max-height: none; border-right: none; border-bottom: 1px solid var(--border-line); padding-bottom: 16px; }}
      .mech-five-grid, .envelope-grid, .plot-meta-grid, .dual-svg-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header class="top-bar">
    <div class="brand-group">
      <span class="edition-tag">{esc(book.get("edition", "FIRST-PRINCIPLES TEXTBOOK"))}</span>
      <span class="lens-pill">{lens_icon} {esc(lens_label)}</span>
    </div>
    <div class="top-actions">
      <button type="button" class="ctrl-btn" id="btnToggleMode" data-mode="core">🔍 切换：全展开牛角尖模式</button>
      <button type="button" class="ctrl-btn" id="btnToggleTheme">🌙 夜读墨色</button>
      <button type="button" class="ctrl-btn primary-ctrl" id="btnOpenDrawer">📌 牛角尖追问本 (<span id="qCountBadge">0</span>)</button>
    </div>
  </header>

  <div class="book-shell">
    <aside class="left-rail">
      <div class="anchor-mission-box">
        <strong>REVERSE-ENGINEERED GOAL</strong>
        {esc(book.get("project_anchor", ""))}
      </div>
      <h2 class="nav-heading">Syllabus &amp; Dependency Tree</h2>
      {nav_items_html}
    </aside>

    <main class="reading-canvas">
      {chapters_rendered}
    </main>
  </div>

  <!-- Question Notebook Drawer -->
  <div class="q-drawer-backdrop hidden" id="qDrawerBackdrop">
    <div class="q-drawer" role="dialog" aria-label="牛角尖追问本">
      <div class="q-drawer-head">
        <strong>📌 随书牛角尖追问清单（离线自动保存）</strong>
        <button type="button" class="ctrl-btn" id="btnCloseDrawer">关闭 ✕</button>
      </div>
      <p style="margin:0;font-size:13px;color:var(--ink-secondary);">
        读到任何让你觉得“凭什么这样设计？”或想看额外手算的地方，点段落旁 <code>📌 追问</code> 记录。导出 <code>questions_patch.md</code> 发给 AI，即可原地长出新的深潜专栏 Box。
      </p>
      <div class="q-form-box" id="qComposerBox">
        <div style="font-family:var(--font-mono);font-size:11.5px;color:var(--accent);" id="qTargetLabel">当前锚点：全书通用追问</div>
        <textarea class="q-textarea" id="qInputArea" placeholder="写下你钻牛角尖的具体疑问（例如：如果样本只有 2 个重复，这里的几何均值比率还稳健吗？）..."></textarea>
        <div style="margin-top:8px;display:flex;gap:8px;">
          <button type="button" class="ctrl-btn primary-ctrl" id="btnSaveQuestion">保存这条追问</button>
          <button type="button" class="ctrl-btn" id="btnDownloadMd">⬇ 导出 questions_patch.md</button>
        </div>
      </div>
      <div id="qSavedList"></div>
    </div>
  </div>

  <script>
    (function () {{
      var STORAGE_KEY = {storage_key_json};
      var BOOK_SLUG = {slug_json};
      var BOOK_TITLE = {book_title_json};

      // 1. Theme toggle
      var btnTheme = document.getElementById("btnToggleTheme");
      btnTheme.addEventListener("click", function () {{
        var root = document.documentElement;
        var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
        root.setAttribute("data-theme", next);
        btnTheme.textContent = next === "dark" ? "☀️ 暖白档案纸" : "🌙 夜读墨色";
      }});

      // 2. Reading mode toggle (Core Narrative vs Full Deep-Dive)
      var btnMode = document.getElementById("btnToggleMode");
      btnMode.addEventListener("click", function () {{
        var isCore = btnMode.getAttribute("data-mode") === "core";
        var boxes = document.querySelectorAll("details.fp-box");
        boxes.forEach(function (b) {{
          if (isCore) {{
            b.open = true;
          }} else {{
            b.open = b.getAttribute("data-box-tier") === "prereq";
          }}
        }});
        if (isCore) {{
          btnMode.setAttribute("data-mode", "full");
          btnMode.textContent = "📖 切换：精读主线模式";
        }} else {{
          btnMode.setAttribute("data-mode", "core");
          btnMode.textContent = "🔍 切换：全展开牛角尖模式";
        }}
      }});

      // 3. Multi-chapter switching
      function activateChapter(chId) {{
        var articles = document.querySelectorAll("article.fp-chapter");
        articles.forEach(function (art) {{
          if (art.getAttribute("data-chapter-id") === chId) {{
            art.classList.remove("hidden-chapter");
            art.classList.add("active-chapter");
          }} else {{
            art.classList.add("hidden-chapter");
            art.classList.remove("active-chapter");
          }}
        }});
      }}
      document.querySelectorAll("[data-switch-ch]").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          activateChapter(btn.getAttribute("data-switch-ch"));
          window.scrollTo({{ top: 0, behavior: "smooth" }});
        }});
      }});
      document.querySelectorAll("[data-jump-ch]").forEach(function (link) {{
        link.addEventListener("click", function () {{
          activateChapter(link.getAttribute("data-jump-ch"));
        }});
      }});

      // 4. Interactive 5-Stage Hand-Calculation Stepper
      function highlightToyRows(ledgerId, rowIndicesStr) {{
        var tbl = document.querySelector('[data-toy-table="' + ledgerId + '"]');
        if (!tbl) return;
        var activeSet = {{}};
        (rowIndicesStr || "").split(",").forEach(function (s) {{
          if (s.trim() !== "") activeSet[s.trim()] = true;
        }});
        tbl.querySelectorAll("tbody tr").forEach(function (tr) {{
          var idx = tr.getAttribute("data-toy-row");
          if (activeSet[idx]) tr.classList.add("hi-source-row");
          else tr.classList.remove("hi-source-row");
        }});
      }}

      function setLedgerStep(ledgerId, stepIdx) {{
        var cards = document.querySelectorAll('[data-ledger-card="' + ledgerId + '"]');
        if (!cards.length) return;
        var bounded = Math.max(0, Math.min(stepIdx, cards.length - 1));
        cards.forEach(function (c, i) {{
          if (i === bounded) {{
            c.classList.remove("hidden-step");
            highlightToyRows(ledgerId, c.getAttribute("data-hi-rows"));
          }} else {{
            c.classList.add("hidden-step");
          }}
        }});
        document.querySelectorAll('.step-pill[data-ledger="' + ledgerId + '"]').forEach(function (p, i) {{
          if (i === bounded) p.classList.add("active");
          else p.classList.remove("active");
        }});
      }}

      document.querySelectorAll(".step-pill").forEach(function (pill) {{
        pill.addEventListener("click", function () {{
          setLedgerStep(pill.getAttribute("data-ledger"), parseInt(pill.getAttribute("data-step-idx"), 10));
        }});
      }});
      document.querySelectorAll("[data-ledger-prev]").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var lid = btn.getAttribute("data-ledger-prev");
          var cur = document.querySelector('.step-pill.active[data-ledger="' + lid + '"]');
          var idx = cur ? parseInt(cur.getAttribute("data-step-idx"), 10) : 0;
          setLedgerStep(lid, idx - 1);
        }});
      }});
      document.querySelectorAll("[data-ledger-next]").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var lid = btn.getAttribute("data-ledger-next");
          var cur = document.querySelector('.step-pill.active[data-ledger="' + lid + '"]');
          var idx = cur ? parseInt(cur.getAttribute("data-step-idx"), 10) : 0;
          setLedgerStep(lid, idx + 1);
        }});
      }});
      document.querySelectorAll("[data-ledger-all]").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var lid = btn.getAttribute("data-ledger-all");
          document.querySelectorAll('[data-ledger-card="' + lid + '"]').forEach(function (c) {{
            c.classList.remove("hidden-step");
          }});
        }});
      }});
      // Initialize step 0 highlights on load
      document.querySelectorAll(".hand-calc-workbench").forEach(function (wb) {{
        setLedgerStep(wb.id, 0);
      }});

      // 5. Your-Turn Masked Cell Self-Check
      document.querySelectorAll(".yt-trigger-btn").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var tid = btn.getAttribute("data-yt-target");
          var card = document.getElementById("card_" + tid);
          var inp = document.getElementById("in_" + tid);
          if (card) card.scrollIntoView({{ behavior: "smooth", block: "center" }});
          if (inp) inp.focus();
        }});
      }});
      document.querySelectorAll(".yt-check-btn").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var tid = btn.getAttribute("data-yt-id");
          var inp = document.getElementById("in_" + tid);
          var fb = document.getElementById("fb_" + tid);
          var der = document.getElementById("der_" + tid);
          var valSpan = document.getElementById("val_" + tid);
          var trigBtn = document.querySelector('[data-yt-target="' + tid + '"]');
          if (!inp || !fb || !der) return;
          var expectedRaw = (inp.getAttribute("data-ans") || "").trim();
          var userRaw = (inp.value || "").trim();
          var expNum = parseFloat(expectedRaw.replace(/[^0-9.\\-]/g, ""));
          var usrNum = parseFloat(userRaw.replace(/[^0-9.\\-]/g, ""));
          var isMatch = false;
          if (!isNaN(expNum) && !isNaN(usrNum)) {{
            isMatch = Math.abs(expNum - usrNum) <= Math.max(0.06, Math.abs(expNum) * 0.015);
          }} else if (userRaw !== "") {{
            isMatch = userRaw.toLowerCase() === expectedRaw.toLowerCase();
          }}
          if (userRaw === "") {{
            fb.textContent = "已直接展开标准手算过程（建议下次先在草稿纸试算）：";
            fb.style.color = "var(--warn-ink)";
          }} else if (isMatch) {{
            fb.textContent = "✓ 手算完全正确！你已彻底算穿这一步！";
            fb.style.color = "var(--ok-ink)";
          }} else {{
            fb.textContent = "✗ 与精确值 (" + expectedRaw + ") 有偏差，请对照下方分子分母算式：";
            fb.style.color = "var(--bad-ink)";
          }}
          der.classList.remove("hidden");
          if (valSpan) valSpan.classList.remove("hidden");
          if (trigBtn) trigBtn.classList.add("hidden");
        }});
      }});

      // 6. Formula Symbol Hover & Click Mapping
      document.querySelectorAll(".eq-sym[data-sym]").forEach(function (symEl) {{
        var symKey = symEl.getAttribute("data-sym");
        function setHighlight(on) {{
          document.querySelectorAll('.eq-sym[data-sym="' + symKey + '"]').forEach(function (el) {{
            if (on) el.classList.add("sym-active");
            else el.classList.remove("sym-active");
          }});
          document.querySelectorAll('[data-sym-row="' + symKey + '"]').forEach(function (row) {{
            if (on) row.classList.add("sym-active");
            else row.classList.remove("sym-active");
          }});
        }}
        symEl.addEventListener("mouseenter", function () {{ setHighlight(true); }});
        symEl.addEventListener("mouseleave", function () {{ setHighlight(false); }});
        symEl.addEventListener("click", function () {{
          var targetRow = document.querySelector('[data-sym-row="' + symKey + '"]');
          if (targetRow) targetRow.scrollIntoView({{ behavior: "smooth", block: "nearest" }});
        }});
      }});

      // 7. LocalStorage Question Notebook & Markdown Patch Exporter
      var currentAnchor = {{ ch: "ch01", sec: "general", block: "book", excerpt: "全书通用追问" }};
      var backdrop = document.getElementById("qDrawerBackdrop");
      var qCountBadge = document.getElementById("qCountBadge");
      var qTargetLabel = document.getElementById("qTargetLabel");
      var qInputArea = document.getElementById("qInputArea");
      var qSavedList = document.getElementById("qSavedList");

      function loadQuestions() {{
        try {{
          var raw = localStorage.getItem(STORAGE_KEY);
          return raw ? JSON.parse(raw) : [];
        }} catch (e) {{
          return [];
        }}
      }}
      function saveQuestions(list) {{
        try {{
          localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
        }} catch (e) {{}}
        renderQuestions();
      }}
      function renderQuestions() {{
        var list = loadQuestions();
        qCountBadge.textContent = String(list.length);
        if (!list.length) {{
          qSavedList.innerHTML = '<p style="font-size:13px;color:var(--ink-muted);">暂无已记录的追问。在正文中点击任意段落旁的 <code>📌 追问</code> 即可锚定记录。</p>';
          return;
        }}
        var htmlParts = [];
        list.forEach(function (item, idx) {{
          htmlParts.push(
            '<div class="q-item-card">' +
            '<div class="q-item-meta"><span>[' + item.ch + ' / ' + item.block + ']</span>' +
            '<button type="button" data-del-q="' + idx + '" style="border:none;background:none;color:var(--bad-ink);cursor:pointer;font-size:11.5px;">删除</button></div>' +
            '<div style="font-size:12px;color:var(--ink-muted);margin-bottom:4px;">原文锚点：“' + item.excerpt.replace(/</g, "&lt;") + '”</div>' +
            '<div style="font-weight:600;">❓ ' + item.question.replace(/</g, "&lt;") + '</div>' +
            '</div>'
          );
        }});
        qSavedList.innerHTML = htmlParts.join("");
        qSavedList.querySelectorAll("[data-del-q]").forEach(function (delBtn) {{
          delBtn.addEventListener("click", function () {{
            var i = parseInt(delBtn.getAttribute("data-del-q"), 10);
            var cur = loadQuestions();
            cur.splice(i, 1);
            saveQuestions(cur);
          }});
        }});
      }}

      function openDrawerWithAnchor(anchor) {{
        currentAnchor = anchor;
        qTargetLabel.textContent = "当前锚点：[" + anchor.ch + " · " + anchor.block + "] " + anchor.excerpt;
        backdrop.classList.remove("hidden");
        qInputArea.focus();
      }}

      document.getElementById("btnOpenDrawer").addEventListener("click", function () {{
        openDrawerWithAnchor({{ ch: "ch01", sec: "general", block: "book", excerpt: "全书通用追问" }});
      }});
      document.getElementById("btnCloseDrawer").addEventListener("click", function () {{
        backdrop.classList.add("hidden");
      }});
      document.querySelectorAll(".pin-q-btn").forEach(function (btn) {{
        btn.addEventListener("click", function (ev) {{
          ev.stopPropagation();
          openDrawerWithAnchor({{
            ch: btn.getAttribute("data-ch") || "ch01",
            sec: btn.getAttribute("data-sec") || "",
            block: btn.getAttribute("data-block") || "",
            excerpt: btn.getAttribute("data-excerpt") || ""
          }});
        }});
      }});

      document.getElementById("btnSaveQuestion").addEventListener("click", function () {{
        var qText = (qInputArea.value || "").trim();
        if (!qText) return;
        var list = loadQuestions();
        list.push({{
          ch: currentAnchor.ch,
          sec: currentAnchor.sec,
          block: currentAnchor.block,
          excerpt: currentAnchor.excerpt,
          question: qText,
          created_at: new Date().toISOString()
        }});
        qInputArea.value = "";
        saveQuestions(list);
      }});

      document.getElementById("btnDownloadMd").addEventListener("click", function () {{
        var list = loadQuestions();
        var lines = [
          "# 读者牛角尖追问补丁单 (Questions Patch)",
          "",
          "- Book Slug: `" + BOOK_SLUG + "`",
          "- Book Title: " + BOOK_TITLE,
          ""
        ];
        list.forEach(function (it, i) {{
          lines.push("## Question " + (i + 1));
          lines.push("- Chapter ID: `" + it.ch + "`");
          lines.push("- Section ID: `" + it.sec + "`");
          lines.push("- Block ID: `" + it.block + "`");
          lines.push("- Context Excerpt: " + it.excerpt);
          lines.push("- Reader Question: " + it.question);
          lines.push("");
        }});
        var blob = new Blob([lines.join("\\n")], {{ type: "text/markdown;charset=utf-8" }});
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "questions_patch_" + BOOK_SLUG + ".md";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
      }});

      renderQuestions();
    }})();
  </script>
</body>
</html>
"""
