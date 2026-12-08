#!/usr/bin/env python3
"""
First-Principles American Electronic Textbook CLI (`fp_textbook_cli.py`)

Pure Python 3 standard-library workflow & 4-gate quality enforcement CLI:
  init-book        Initialize a multi-chapter textbook project directory.
  verify-math      Run a chapter's Python verification script and stamp SHA-256
                   signatures onto `hand_calc_ledger.math_verification`.
  lint-chapter     Enforce all 4 Quality Gates on a chapter JSON (math signature,
                   anti-AI clichés & zero jump-words, 5 Deep-Audit Protocols,
                   margin-note coverage, and SVG XML + unique ID checks).
  build-book       Lint all registered chapters, compile standalone 3-rail HTML,
                   and run `node --check` on embedded JavaScript.
  parse-questions  Parse a reader-exported `questions_patch_*.md` into JSON tasks
                   for incremental `reader_patch` Deep-Dive Box injection.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from html_compiler import ACCENT_PRESETS, LENS_META, compile_book_html  # noqa: E402

BANNED_AI_CLICHES = [
    "值得注意的是",
    "需要指出的是",
    "不可否认的是",
    "毋庸置疑",
    "总而言之",
    "综上所述",
    "一言以蔽之",
    "归根结底",
    "不仅如此",
    "与此同时，我们也要看到",
    "正如前文所述",
    "扮演着至关重要的角色",
    "发挥着不可或缺的作用",
    "具有深远的意义",
    "深刻改变了我们对",
    "开启了全新的篇章",
    "在当今快速发展的",
    "随着技术的不断进步",
    "是一把双刃剑",
    "各有千秋",
    "仁者见仁",
]

BANNED_CLICKBAIT_AND_METAPHORS = [
    "炸裂",
    "颠覆认知",
    "终极秘密",
    "好家伙",
    "暴击",
    "血亏",
    "躺赢",
    "降维打击",
    "暗藏玄机",
    "破案了",
    "敲黑板",
    "划重点",
    "交响乐团",
    "指挥家",
    "繁忙的工厂",
    "勤劳的搬运工",
    "生命的乐章",
    "神奇的魔法",
    "聪明地选择",
]

BANNED_JUMP_WORDS = [
    "显然",
    "显而易见",
    "易得",
    "易知",
    "不难发现",
    "不难推知",
    "容易证明",
    "同理可得",
    "经过简单的代数变换",
    "通过标准流程处理后",
    "套用常规公式即可",
]

RAW_LATEX_PATTERNS = [
    re.compile(r"\\(?:frac|sum|prod|sqrt|alpha|beta|gamma|sigma|lambda|mu|theta|log|ln|cdot|times)\b"),
    re.compile(r"\$\$[^$]+\$\$"),
]

BULLET_START_RE = re.compile(r"^\s*(?:[0-9]+\.|[-•*])\s+")


def compute_ledger_payload_sha256(ledger: dict) -> str:
    payload = {
        "stage2_toy_dataset": ledger.get("stage2_toy_dataset"),
        "stage3_steps": ledger.get("stage3_steps"),
        "stage4_result_table": ledger.get("stage4_result_table"),
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "")


def collect_prose_segments(ch: dict) -> list[tuple[str, str]]:
    """Collect (location_label, plain_text) pairs across all human-readable fields."""
    segs: list[tuple[str, str]] = []
    op = ch.get("opening_puzzle", {})
    if op.get("narrative"):
        segs.append(("opening_puzzle.narrative", strip_tags(op["narrative"])))
    for i, q in enumerate(op.get("core_questions", [])):
        segs.append((f"opening_puzzle.core_questions[{i}]", strip_tags(q)))

    for s_idx, sec in enumerate(ch.get("sections", [])):
        sid = sec.get("section_id", f"sec_{s_idx}")
        for p_idx, p in enumerate(sec.get("paragraphs", [])):
            pid = p.get("pid", f"{sid}_p{p_idx}")
            segs.append((f"{sid}.{pid}", strip_tags(p.get("html", ""))))
            for m_idx, mn in enumerate(p.get("margin_notes", [])):
                segs.append((f"{pid}.margin_notes[{m_idx}]", strip_tags(mn.get("plain_anchor", ""))))
        if sec.get("svg_figure", {}).get("caption"):
            segs.append((f"{sid}.svg_figure.caption", strip_tags(sec["svg_figure"]["caption"])))
        for b_idx, box in enumerate(sec.get("boxes", [])):
            bid = box.get("box_id", f"{sid}_box{b_idx}")
            for bp_i, bp in enumerate(box.get("paragraphs", [])):
                segs.append((f"{bid}.paragraphs[{bp_i}]", strip_tags(bp)))

    hc = ch.get("hand_calc_ledger", {})
    if hc:
        s1 = hc.get("stage1_naive_failure", {})
        segs.append(("hand_calc.stage1.narrative", strip_tags(s1.get("narrative", ""))))
        segs.append(("hand_calc.stage1.failure_verdict", strip_tags(s1.get("failure_verdict", ""))))
        for idx, st in enumerate(hc.get("stage3_steps", [])):
            segs.append((f"hand_calc.stage3_steps[{idx}].intuition", strip_tags(st.get("intuition", ""))))
        s5 = hc.get("stage5_formula_unmasking", {})
        segs.append(("hand_calc.stage5.derivation_story", strip_tags(s5.get("genealogy", {}).get("derivation_story", ""))))
        segs.append(("hand_calc.stage5.consensus", strip_tags(s5.get("consensus", {}).get("rationale", ""))))

    ap = ch.get("audit_protocols", {})
    if ap:
        rm = ap.get("reality_mechanism", {})
        for k in ("where_and_what", "physical_or_institutional_driver", "human_evidence_chain", "why_this_design", "data_footprint_and_artifacts"):
            segs.append((f"audit.reality_mechanism.{k}", strip_tags(rm.get(k, ""))))
        for idx, it in enumerate(ap.get("provenance_items", [])):
            segs.append((f"audit.provenance[{idx}].mechanism", strip_tags(it.get("mechanism_detail", ""))))
            segs.append((f"audit.provenance[{idx}].sensitivity", strip_tags(it.get("sensitivity_shift", ""))))
        oe = ap.get("operating_envelope", {})
        for k in ("when_valid", "hard_no_go", "silent_failure", "required_qc"):
            segs.append((f"audit.operating_envelope.{k}", strip_tags(oe.get(k, ""))))
        pf = ap.get("plot_forensics", {})
        for k in ("one_element_represents", "x_axis_math_and_unit", "y_axis_math_and_unit", "forensics_guide"):
            segs.append((f"audit.plot_forensics.{k}", strip_tags(pf.get(k, ""))))
        pv = ap.get("pipeline_and_verdict", {})
        for k in ("upstream_input", "downstream_consumer", "coupling_warning", "final_verdict"):
            segs.append((f"audit.pipeline_and_verdict.{k}", strip_tags(pv.get(k, ""))))

    for idx, cc in enumerate(ch.get("concept_checks", [])):
        segs.append((f"concept_checks[{idx}].question", strip_tags(cc.get("question", ""))))
        segs.append((f"concept_checks[{idx}].answer", strip_tags(cc.get("answer_analysis", ""))))
    return segs


def validate_svg_snippet(svg_str: str, loc: str, seen_ids: dict[str, str], errors: list[str]) -> None:
    s = (svg_str or "").strip()
    if not s.startswith("<svg"):
        errors.append(f"[{loc}] Missing or invalid inline <svg> markup.")
        return
    try:
        root = ET.fromstring(s)
    except ET.ParseError as exc:
        errors.append(f"[{loc}] Invalid SVG XML: {exc}")
        return
    if "viewBox" not in root.attrib:
        errors.append(f"[{loc}] <svg> must define a 'viewBox' attribute.")
    for elem in root.iter():
        eid = elem.attrib.get("id")
        if eid:
            if eid in seen_ids:
                errors.append(
                    f"[{loc}] Duplicate SVG element id='{eid}' (already used in {seen_ids[eid]}). "
                    f"Prefix all <marker>/<linearGradient> IDs uniquely per chapter & figure."
                )
            else:
                seen_ids[eid] = loc


def lint_chapter_dict(
    ch: dict,
    book_dir: Path | None = None,
    seen_svg_ids: dict[str, str] | None = None,
    min_chars: int = 3500,
) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    svg_ids = seen_svg_ids if seen_svg_ids is not None else {}

    req_top = [
        "chapter_id",
        "chapter_no",
        "title",
        "subtitle",
        "opening_puzzle",
        "primary_sources",
        "sections",
        "hand_calc_ledger",
        "audit_protocols",
        "concept_checks",
    ]
    for k in req_top:
        if not ch.get(k):
            errors.append(f"Missing or empty required chapter field: '{k}'")

    # Primary sources check
    sources = ch.get("primary_sources", [])
    if len(sources) < 2:
        errors.append("primary_sources must cite at least 2 verified primary papers/texts with identifiers.")
    for idx, src in enumerate(sources):
        if not src.get("citation") or not src.get("identifier"):
            errors.append(f"primary_sources[{idx}] must include both 'citation' and 'identifier' (PMID/DOI/arXiv/ISBN).")

    # Sections, prose density, anti-bullet, margin notes & SVGs
    sections = ch.get("sections", [])
    if len(sections) < 2:
        errors.append("Chapter must contain at least 2 structured sections.")

    margin_note_count = 0
    section_svg_count = 0
    for s_idx, sec in enumerate(sections):
        sid = sec.get("section_id", f"sec_{s_idx}")
        paras = sec.get("paragraphs", [])
        if len(paras) < 3:
            errors.append(f"Section '{sid}' has only {len(paras)} paragraphs; at least 3 causal prose paragraphs required.")
        for p_idx, p in enumerate(paras):
            pid = p.get("pid", f"{sid}_p{p_idx}")
            plain = strip_tags(p.get("html", "")).strip()
            if len(plain) < 70:
                warnings.append(f"Paragraph '{pid}' is very short ({len(plain)} chars); prefer thorough textbook prose.")
            if BULLET_START_RE.match(plain):
                errors.append(f"Paragraph '{pid}' starts like a bullet/numbered list item; write continuous causal prose instead.")
            for mn_idx, mn in enumerate(p.get("margin_notes", [])):
                margin_note_count += 1
                for req_mn in ("term", "etymology", "entity", "plain_anchor"):
                    if not str(mn.get(req_mn, "")).strip():
                        errors.append(f"Margin note {pid}[{mn_idx}] missing required field '{req_mn}'.")

        if sec.get("svg_figure"):
            section_svg_count += 1
            validate_svg_snippet(sec["svg_figure"].get("svg", ""), f"{sid}.svg_figure", svg_ids, errors)

        for b_idx, box in enumerate(sec.get("boxes", [])):
            bid = box.get("box_id", f"{sid}_box{b_idx}")
            kind = box.get("kind", "")
            if kind not in ("prerequisite", "history", "deep_dive", "project_anatomy", "reader_patch"):
                errors.append(f"Box '{bid}' has invalid kind='{kind}'.")
            if not box.get("paragraphs"):
                errors.append(f"Box '{bid}' must contain at least 1 explanatory paragraph.")
            if kind == "history" and not box.get("citations"):
                errors.append(f"History Box '{bid}' must include 'citations' with real historical source(s).")
            if kind == "project_anatomy" and (not box.get("code_snippet") or not box.get("code_annotations")):
                errors.append(f"Project Anatomy Box '{bid}' must provide both 'code_snippet' and 'code_annotations'.")

    if margin_note_count < 6:
        errors.append(f"Zero-jargon-debt violation: only {margin_note_count} margin_notes found (at least 6 required per chapter).")
    if section_svg_count < 1:
        errors.append("Chapter must include at least 1 inline mechanistic SVG diagram in its sections.")

    # Gate 1: Hand-calculation ledger & SHA-256 verification
    hc = ch.get("hand_calc_ledger", {})
    if hc:
        s1 = hc.get("stage1_naive_failure", {})
        for k in ("title", "narrative", "counterexample_calc", "failure_verdict"):
            if not str(s1.get(k, "")).strip():
                errors.append(f"hand_calc_ledger.stage1_naive_failure missing '{k}'.")
        s2 = hc.get("stage2_toy_dataset", {})
        if not s2.get("headers") or len(s2.get("rows", [])) < 3:
            errors.append("hand_calc_ledger.stage2_toy_dataset must have headers and >= 3 toy rows.")
        if len(hc.get("stage3_steps", [])) < 3:
            errors.append("hand_calc_ledger.stage3_steps must walk through at least 3 explicit arithmetic steps.")
        s4 = hc.get("stage4_result_table", {})
        yt_items = s4.get("your_turn_items", [])
        if not yt_items:
            errors.append("hand_calc_ledger.stage4_result_table must include >= 1 'your_turn_items' masked self-check cell.")
        flat_s4_cells = {str(c) for r in s4.get("rows", []) for c in r}
        for yt in yt_items:
            tok = yt.get("token", "")
            if tok not in flat_s4_cells:
                errors.append(f"Your-Turn token '{tok}' does not appear in stage4_result_table.rows.")
            if not str(yt.get("answer", "")).strip() or not str(yt.get("derivation", "")).strip():
                errors.append(f"Your-Turn item '{tok}' must include both 'answer' and 'derivation'.")

        s5 = hc.get("stage5_formula_unmasking", {})
        if not s5.get("formula_html") or not s5.get("symbol_map"):
            errors.append("hand_calc_ledger.stage5_formula_unmasking must include 'formula_html' and 'symbol_map'.")
        cons_lvl = s5.get("consensus", {}).get("level")
        if cons_lvl not in ("green", "yellow", "red"):
            errors.append("hand_calc_ledger.stage5_formula_unmasking.consensus.level must be 'green', 'yellow', or 'red'.")
        if not s5.get("genealogy", {}).get("origin_type") or not s5.get("genealogy", {}).get("paper_ref"):
            errors.append("hand_calc_ledger.stage5_formula_unmasking.genealogy must specify 'origin_type' and 'paper_ref'.")

        mv = hc.get("math_verification", {})
        expected_payload_hash = compute_ledger_payload_sha256(hc)
        if mv.get("payload_sha256") != expected_payload_hash:
            errors.append(
                "Gate 1 Math Signature FAIL: hand_calc_ledger.math_verification.payload_sha256 is missing or "
                "does not match current toy table/steps. Run `fp_textbook_cli.py verify-math` with a Python script."
            )
        if book_dir is not None:
            rel = mv.get("script_relpath", "")
            script_path = book_dir / rel if rel else Path("")
            if not rel or not script_path.is_file():
                errors.append(f"Gate 1 Math Script FAIL: verification script '{rel}' not found under {book_dir}.")
            elif mv.get("script_sha256") and mv.get("script_sha256") != compute_file_sha256(script_path):
                errors.append(f"Gate 1 Math Script FAIL: '{rel}' changed since last `verify-math` run.")

    # Gate 3: Five Deep-Audit Protocols (16-question completeness)
    ap = ch.get("audit_protocols", {})
    if ap:
        rm = ap.get("reality_mechanism", {})
        for k in ("where_and_what", "physical_or_institutional_driver", "human_evidence_chain", "why_this_design", "data_footprint_and_artifacts"):
            if len(str(rm.get(k, "")).strip()) < 30:
                errors.append(f"audit_protocols.reality_mechanism.{k} is missing or too shallow (< 30 chars).")

        prov = ap.get("provenance_items", [])
        if len(prov) < 3:
            errors.append("audit_protocols.provenance_items must dissect at least 3 reagents/thresholds/parameters.")
        for idx, it in enumerate(prov):
            if it.get("origin_category") not in ("mathematical_definition", "benchmark_empirical", "convention"):
                errors.append(f"provenance_items[{idx}] invalid origin_category='{it.get('origin_category')}'.")
            for k in ("item_name", "source_ref"):
                if len(str(it.get(k, "")).strip()) < 2:
                    errors.append(f"provenance_items[{idx}] missing '{k}'.")
            for k in ("mechanism_detail", "sensitivity_shift"):
                if len(str(it.get(k, "")).strip()) < 20:
                    errors.append(f"provenance_items[{idx}] missing or too brief '{k}' (< 20 chars).")

        oe = ap.get("operating_envelope", {})
        for k in ("when_valid", "hard_no_go", "silent_failure", "required_qc"):
            if len(str(oe.get(k, "")).strip()) < 30:
                errors.append(f"audit_protocols.operating_envelope.{k} is missing or too shallow (< 30 chars).")

        pf = ap.get("plot_forensics", {})
        if len(str(pf.get("plot_name", "")).strip()) < 2:
            errors.append("audit_protocols.plot_forensics.plot_name is missing.")
        for k in ("one_element_represents", "x_axis_math_and_unit", "y_axis_math_and_unit", "forensics_guide"):
            if len(str(pf.get(k, "")).strip()) < 15:
                errors.append(f"audit_protocols.plot_forensics.{k} is missing or too brief.")
        validate_svg_snippet(pf.get("healthy_svg", ""), f"{ch.get('chapter_id')}.plot_forensics.healthy_svg", svg_ids, errors)
        validate_svg_snippet(pf.get("artifact_svg", ""), f"{ch.get('chapter_id')}.plot_forensics.artifact_svg", svg_ids, errors)

        pv = ap.get("pipeline_and_verdict", {})
        for k in ("upstream_input", "downstream_consumer", "coupling_warning", "final_verdict"):
            if len(str(pv.get(k, "")).strip()) < 20:
                errors.append(f"audit_protocols.pipeline_and_verdict.{k} is missing or too brief.")
        if len(pv.get("competitors_rows", [])) < 2:
            errors.append("audit_protocols.pipeline_and_verdict.competitors_rows must compare at least 2 methods.")

    if len(ch.get("concept_checks", [])) < 2:
        errors.append("concept_checks must include at least 2 counterfactual diagnostic questions.")

    # Gate 2: Anti-AI prose, banned jump words, raw LaTeX & character count
    prose_segs = collect_prose_segments(ch)
    total_chars = sum(len(re.sub(r"\s+", "", txt)) for _, txt in prose_segs)
    if total_chars < min_chars:
        errors.append(
            f"Chapter prose depth too thin: {total_chars} non-whitespace chars (minimum {min_chars} required for genuine textbook depth)."
        )

    for loc, txt in prose_segs:
        for phrase in BANNED_AI_CLICHES:
            if phrase in txt:
                errors.append(f"Gate 2 Anti-AI Cliché hit at [{loc}]: banned phrase '{phrase}'.")
        for phrase in BANNED_CLICKBAIT_AND_METAPHORS:
            if phrase in txt:
                errors.append(f"Gate 2 Banned Clickbait/Anthropomorphic Metaphor at [{loc}]: '{phrase}'.")
        for phrase in BANNED_JUMP_WORDS:
            if phrase in txt:
                errors.append(f"Gate 2 Banned Derivation Jump-Word at [{loc}]: '{phrase}' (show the intermediate step explicitly).")
        for pat in RAW_LATEX_PATTERNS:
            m = pat.search(txt)
            if m:
                errors.append(
                    f"Gate 2 Raw LaTeX leak at [{loc}]: '{m.group(0)}'. Offline HTML must use Unicode/<sub>/<sup> or fp-eq markup."
                )

    return {
        "chapter_id": ch.get("chapter_id"),
        "status": "PASS" if not errors else "FAIL",
        "total_non_ws_chars": total_chars,
        "margin_note_count": margin_note_count,
        "section_svg_count": section_svg_count,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def check_inline_js_with_node(html_text: str) -> tuple[bool, str]:
    node_bin = shutil.which("node")
    if not node_bin:
        return True, "node not found on PATH; skipped JS syntax check"
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html_text, flags=re.DOTALL | re.IGNORECASE)
    for idx, js_code in enumerate(scripts):
        with tempfile.NamedTemporaryFile("w", suffix=f"_s{idx}.js", encoding="utf-8", delete=False) as tf:
            tf.write(js_code)
            tmp_path = Path(tf.name)
        try:
            proc = subprocess.run([node_bin, "--check", str(tmp_path)], capture_output=True, text=True)
            if proc.returncode != 0:
                return False, f"Inline <script> #{idx} failed `node --check`:\n{proc.stderr.strip()}"
        finally:
            tmp_path.unlink(missing_ok=True)
    return True, f"All {len(scripts)} inline <script> block(s) passed `node --check`."


def cmd_init_book(args: argparse.Namespace) -> int:
    book_dir = Path(args.book_dir).resolve()
    for sub in ("chapters", "math_scripts", "reports", "dist"):
        (book_dir / sub).mkdir(parents=True, exist_ok=True)

    lens = args.lens if args.lens in LENS_META else "bio-med"
    accent = args.accent if args.accent in ACCENT_PRESETS else "cobalt"
    book_json_path = book_dir / "book.json"
    book_payload = {
        "slug": args.slug,
        "title": args.title,
        "subtitle": args.subtitle,
        "edition": "First-Principles Edition · v1.0",
        "lens": lens,
        "accent": accent,
        "target_audience": "绝对零基础直达领域专家（术语零欠账 + 五步玩具数据手算 + 五大钻牛角尖审计）",
        "project_anchor": args.project_anchor or f"逆向目标：从第一性原理彻底贯通《{args.title}》的底层机制、手算推导与实战静默边界",
        "syllabus_nodes": [
            {
                "chapter_id": "ch01",
                "order": 1,
                "layer": "Chapter 01 · 核心基石与第一性原理",
                "title": "第 1 章（待填写标题）",
                "status": "published",
                "unlocks_question": "待填写本章解开的核心黑箱问题",
            }
        ],
        "chapter_files": ["chapters/ch01.json"],
    }
    book_json_path.write_text(json.dumps(book_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Initialized textbook workspace at {book_dir}")
    return 0


def cmd_verify_math(args: argparse.Namespace) -> int:
    ch_path = Path(args.chapter).resolve()
    script_path = Path(args.script).resolve()
    if not ch_path.is_file():
        print(f"[ERR] Chapter JSON not found: {ch_path}", file=sys.stderr)
        return 1
    if not script_path.is_file():
        print(f"[ERR] Verification Python script not found: {script_path}", file=sys.stderr)
        return 1

    proc = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"[ERR] Math verification script failed (exit {proc.returncode}):\n{proc.stderr}", file=sys.stderr)
        return 1

    # Reload chapter JSON AFTER running script (in case script directly populates/asserts ledger values)
    ch = json.loads(ch_path.read_text(encoding="utf-8"))
    hc = ch.get("hand_calc_ledger")
    if not hc:
        print("[ERR] Chapter JSON has no 'hand_calc_ledger' object.", file=sys.stderr)
        return 1

    book_dir = ch_path.parent.parent
    try:
        rel_script = str(script_path.relative_to(book_dir))
    except ValueError:
        rel_script = script_path.name

    hc["math_verification"] = {
        "script_relpath": rel_script,
        "script_sha256": compute_file_sha256(script_path),
        "payload_sha256": compute_ledger_payload_sha256(hc),
        "verified_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    ch_path.write_text(json.dumps(ch, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Math verified & SHA-256 stamped on {ch_path.name} ({hc['math_verification']['payload_sha256'][:16]})")
    return 0


def cmd_lint_chapter(args: argparse.Namespace) -> int:
    ch_path = Path(args.chapter).resolve()
    ch = json.loads(ch_path.read_text(encoding="utf-8"))
    book_dir = Path(args.book_dir).resolve() if args.book_dir else ch_path.parent.parent
    report = lint_chapter_dict(ch, book_dir=book_dir, min_chars=args.min_chars)
    if args.report:
        rep_path = Path(args.report).resolve()
        rep_path.parent.mkdir(parents=True, exist_ok=True)
        rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if report["status"] != "PASS":
        print(f"[FAIL] {ch_path.name}: {report['error_count']} error(s) found.", file=sys.stderr)
        for err in report["errors"]:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(
        f"[PASS] {ch_path.name}: {report['total_non_ws_chars']} chars, "
        f"{report['margin_note_count']} margin notes, 0 errors."
    )
    return 0


def cmd_build_book(args: argparse.Namespace) -> int:
    book_dir = Path(args.book_dir).resolve()
    book_path = book_dir / "book.json"
    if not book_path.is_file():
        print(f"[ERR] book.json not found in {book_dir}", file=sys.stderr)
        return 1

    book = json.loads(book_path.read_text(encoding="utf-8"))
    ch_rel_files = book.get("chapter_files", [])
    if not ch_rel_files:
        print("[ERR] book.json 'chapter_files' is empty.", file=sys.stderr)
        return 1

    chapters: list[dict] = []
    chapter_reports: list[dict] = []
    global_svg_ids: dict[str, str] = {}
    all_passed = True

    for rel in ch_rel_files:
        cp = book_dir / rel
        if not cp.is_file():
            print(f"[ERR] Missing chapter file: {cp}", file=sys.stderr)
            return 1
        ch = json.loads(cp.read_text(encoding="utf-8"))
        rep = lint_chapter_dict(ch, book_dir=book_dir, seen_svg_ids=global_svg_ids, min_chars=args.min_chars)
        chapter_reports.append(rep)
        if rep["status"] != "PASS":
            all_passed = False
            print(f"[FAIL] Chapter {rel} failed lint:", file=sys.stderr)
            for e in rep["errors"]:
                print(f"  - {e}", file=sys.stderr)
        chapters.append(ch)

    if not all_passed:
        return 1

    html_out = compile_book_html(book, chapters)
    js_ok, js_msg = check_inline_js_with_node(html_out)
    if not js_ok:
        print(f"[FAIL] {js_msg}", file=sys.stderr)
        return 1

    out_path = Path(args.output).resolve() if args.output else (book_dir / "dist" / f"{book.get('slug', 'book')}.html")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")

    build_report = {
        "status": "PASS",
        "book_slug": book.get("slug"),
        "output_html": str(out_path),
        "html_bytes": out_path.stat().st_size,
        "chapters_compiled": len(chapters),
        "js_check": js_msg,
        "chapter_reports": chapter_reports,
    }
    if args.report:
        rp = Path(args.report).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(build_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[PASS] Built standalone textbook HTML ({build_report['html_bytes']} bytes) -> {out_path}")
    return 0


def cmd_parse_questions(args: argparse.Namespace) -> int:
    md_path = Path(args.markdown).resolve()
    text = md_path.read_text(encoding="utf-8")
    blocks = re.split(r"^##\s+Question\s+\d+\s*$", text, flags=re.MULTILINE)
    parsed = []
    for blk in blocks[1:]:
        def _grab(label: str) -> str:
            m = re.search(rf"^-\s+{re.escape(label)}:\s*(.+)$", blk, flags=re.MULTILINE)
            return m.group(1).strip().strip("`") if m else ""

        parsed.append(
            {
                "chapter_id": _grab("Chapter ID"),
                "section_id": _grab("Section ID"),
                "block_id": _grab("Block ID"),
                "context_excerpt": _grab("Context Excerpt"),
                "reader_question": _grab("Reader Question"),
            }
        )
    payload = {"source_markdown": str(md_path), "question_count": len(parsed), "questions": parsed}
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Parsed {len(parsed)} reader question(s) -> {out_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="First-Principles American Electronic Textbook CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-book", help="Initialize a multi-chapter textbook directory")
    p_init.add_argument("--book-dir", required=True)
    p_init.add_argument("--slug", required=True)
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--subtitle", default="")
    p_init.add_argument("--lens", default="bio-med", choices=list(LENS_META.keys()))
    p_init.add_argument("--accent", default="cobalt", choices=list(ACCENT_PRESETS.keys()))
    p_init.add_argument("--project-anchor", default="")
    p_init.set_defaults(func=cmd_init_book)

    p_vm = sub.add_parser("verify-math", help="Run Python verification script and sign hand_calc_ledger")
    p_vm.add_argument("--chapter", required=True)
    p_vm.add_argument("--script", required=True)
    p_vm.set_defaults(func=cmd_verify_math)

    p_lint = sub.add_parser("lint-chapter", help="Run 4-gate quality check on a chapter JSON")
    p_lint.add_argument("--chapter", required=True)
    p_lint.add_argument("--book-dir", default="")
    p_lint.add_argument("--lens", default="bio-med")
    p_lint.add_argument("--min-chars", type=int, default=3500)
    p_lint.add_argument("--report", default="")
    p_lint.set_defaults(func=cmd_lint_chapter)

    p_build = sub.add_parser("build-book", help="Lint all chapters and compile standalone 3-rail HTML")
    p_build.add_argument("--book-dir", required=True)
    p_build.add_argument("--output", default="")
    p_build.add_argument("--min-chars", type=int, default=3500)
    p_build.add_argument("--report", default="")
    p_build.set_defaults(func=cmd_build_book)

    p_pq = sub.add_parser("parse-questions", help="Parse exported questions_patch.md into JSON tasks")
    p_pq.add_argument("--markdown", required=True)
    p_pq.add_argument("--output", required=True)
    p_pq.set_defaults(func=cmd_parse_questions)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
