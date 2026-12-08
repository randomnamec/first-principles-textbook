#!/usr/bin/env python3
"""Unit tests for `first-principles-textbook` CLI and 4-Gate Linter."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_SCRIPTS = Path("/Users/sam/.gemini/config/skills/first-principles-textbook/scripts")
sys.path.insert(0, str(SKILL_SCRIPTS))

import fp_textbook_cli as cli  # noqa: E402

CLI_PATH = SKILL_SCRIPTS / "fp_textbook_cli.py"


def make_valid_sample_chapter() -> dict:
    long_p = (
        "在定量研究与实验测量中，任何进入计算机内存的数字矩阵都不是客观世界的无损投影，而是物理传感器、化学反应效率或市场撮合规则层层抽样留下的局部痕迹。"
        "如果我们忽略了测量仪器本身引入的比例缩放效应，直接把两个样本的原始读数拿来做减法或除法，就会把测序深度差异或资金规模差异误判为真实的效应变化。"
    )
    return {
        "chapter_id": "ch01",
        "chapter_no": 1,
        "title": "测试第1章：从抽样偏差到稳健比率归一化",
        "subtitle": "跨学科第一性原理测试样章",
        "reading_minutes": 30,
        "opening_puzzle": {
            "hook_title": "开篇悖论：没变的特征为什么算出了五倍下跌？",
            "narrative": long_p * 3,
            "core_questions": ["为什么总和归一化会被单个极端高值特征绑架？", "几何均值如何建立无偏参考标尺？"],
        },
        "primary_sources": [
            {"citation": "Anders S, Huber W (2010) Genome Biology 11:R106", "identifier": "PMID:20979621", "role": "中位数比率法"},
            {"citation": "Love MI, Huber W, Anders S (2014) Genome Biology 15:550", "identifier": "PMID:25516281", "role": "DESeq2 收缩模型"},
        ],
        "sections": [
            {
                "section_id": "ch01_s1",
                "number": "1.1",
                "title": "测量抽样与闭合成分陷阱",
                "epigraph_question": "总读数固定时，单个特征暴增如何挤压其余特征的相对份额？",
                "paragraphs": [
                    {
                        "pid": "ch01_s1_p1",
                        "html": long_p * 3,
                        "margin_notes": [
                            {"term": "Compositional Data（成分数据）", "etymology": "拉丁 componere 组合份额", "entity": "总和受限于固定配额的相对比例向量", "plain_anchor": "一块固定大小的饼，老大吃掉九成，老二即使没少吃也会显得占比骤降。"},
                            {"term": "Library Size（文库大小）", "etymology": "library 馆藏集合 + size 规模", "entity": "单个样本成功捕获并测出序列的总片段计数", "plain_anchor": "这一管样品在测序仪上总共分到了多少张选票。"},
                            {"term": "Geometric Mean（几何均值）", "etymology": "希腊语 geometria 土地度量比例中项", "entity": "n 个正数连乘后再开 n 次方根", "plain_anchor": "在对数刻度尺上求算术平均后再还原回原始尺度。"},
                        ],
                    },
                    {"pid": "ch01_s1_p2", "html": long_p * 3, "margin_notes": []},
                    {"pid": "ch01_s1_p3", "html": long_p * 3, "margin_notes": []},
                ],
                "svg_figure": {
                    "fig_id": "fig_1",
                    "title": "图 1.1 抽样漏斗",
                    "caption": "左图展示真实分子池，右图展示固定容量测序芯片抽样后的比例挤压。",
                    "svg": '<svg viewBox="0 0 600 200" xmlns="http://www.w3.org/2000/svg"><defs><marker id="m-ch01-1"></marker></defs><rect width="600" height="200" fill="#FAF8F3"/></svg>',
                },
                "boxes": [
                    {
                        "box_id": "b_pre",
                        "kind": "prerequisite",
                        "label": "Box 1.1 基石补丁",
                        "title": "对数与几何均值",
                        "default_open": True,
                        "paragraphs": [long_p * 2],
                    },
                    {
                        "box_id": "b_hist",
                        "kind": "history",
                        "label": "Box 1.2 历史现场",
                        "title": "Aitchison 1986 成分数据分析起源",
                        "default_open": False,
                        "paragraphs": [long_p * 2],
                        "citations": ["Aitchison J (1986). The Statistical Analysis of Compositional Data. Chapman & Hall."],
                    },
                    {
                        "box_id": "b_proj",
                        "kind": "project_anatomy",
                        "label": "Box 1.3 代码解剖",
                        "title": "estimateSizeFactors 参数逐个对应",
                        "default_open": False,
                        "paragraphs": [long_p],
                        "code_snippet": "dds <- estimateSizeFactors(dds, type = 'ratio')",
                        "code_annotations": [{"token": "type = 'ratio'", "meaning": "启用中位数比率估计器", "hand_calc_link": "对应手算台账 Step 1-3"}],
                    },
                ],
            },
            {
                "section_id": "ch01_s2",
                "number": "1.2",
                "title": "中位数比率如何抵御极端污染",
                "epigraph_question": "为什么用中位数替代平均值就能守住 50% 崩溃点？",
                "paragraphs": [
                    {
                        "pid": "ch01_s2_p1",
                        "html": long_p * 3,
                        "margin_notes": [
                            {"term": "Breakdown Point（崩溃点）", "etymology": "工程极限失效比例", "entity": "使统计估计量变得任意荒谬所需的最小污染样本占比", "plain_anchor": "算平均工资时混进一个首富就失真（崩溃点趋近0），算中位数混进49%富豪也拉不动。"},
                            {"term": "Size Factor（尺寸因子）", "etymology": "size 规模 + factor 乘数", "entity": "样本 j 相对伪参考基准的深度缩放系数", "plain_anchor": "把不同深度的量杯换算回统一标准刻度尺的汇率。"},
                            {"term": "Dispersion（离散度）", "etymology": "拉丁 dispergere 散布程度", "entity": "负二项分布中超出泊松抽样噪声的额外生物方差系数", "plain_anchor": "除了抓阄随机波动之外，个体与个体之间真实的底色差异幅度。"},
                        ],
                    },
                    {"pid": "ch01_s2_p2", "html": long_p * 3, "margin_notes": []},
                    {"pid": "ch01_s2_p3", "html": long_p * 3, "margin_notes": []},
                ],
                "boxes": [],
            },
        ],
        "hand_calc_ledger": {
            "ledger_id": "ledger_1",
            "title": "玩具手算测试",
            "stage1_naive_failure": {
                "title": "天真百分比翻车",
                "narrative": long_p,
                "counterexample_calc": "100 / 400 = 25% vs 100 / 2000 = 5%",
                "failure_verdict": "单个高值绑架了总和分母。",
            },
            "stage2_toy_dataset": {
                "caption": "表 1.1 玩具计数表",
                "headers": ["Gene", "A", "B"],
                "rows": [["G1", "10", "10"], ["G2", "20", "20"], ["G3", "10", "90"]],
                "traps_explained": ["G3 在 B 中暴增 9 倍"],
            },
            "stage3_steps": [
                {"step_no": 1, "step_title": "算 G1 几何均值", "target_cell": "G1_ref", "highlight_row_indices": [0], "formula_plain": "sqrt(A*B)", "arithmetic_substitution": "sqrt(10*10)=10", "exact_result": "10.00", "intuition": long_p},
                {"step_no": 2, "step_title": "算比率序列", "target_cell": "ratio_B", "highlight_row_indices": [0, 1, 2], "formula_plain": "B / ref", "arithmetic_substitution": "[1.0, 1.0, 3.0]", "exact_result": "median = 1.00", "intuition": long_p},
                {"step_no": 3, "step_title": "除尺寸因子", "target_cell": "norm_B", "highlight_row_indices": [2], "formula_plain": "raw / s_B", "arithmetic_substitution": "90 / 1.00 = 90.00", "exact_result": "90.00", "intuition": long_p},
            ],
            "stage4_result_table": {
                "caption": "表 1.2 结果台账",
                "headers": ["Gene", "Norm_A", "Norm_B"],
                "rows": [["G1", "10.00", "10.00"], ["G3", "10.00", "{{YOUR_TURN_1}}"]],
                "your_turn_items": [
                    {"token": "{{YOUR_TURN_1}}", "cell_label": "G3 Norm_B", "prompt": "90 / 1.00 = ?", "answer": "90.00", "derivation": "90 除以中位数比率 1.00 等于 90.00。"}
                ],
            },
            "stage5_formula_unmasking": {
                "intro": "公式映射说明",
                "formula_html": '<div class="fp-eq"><span class="eq-sym" data-sym="sj">s<sub>j</sub></span></div>',
                "symbol_map": [{"sym_key": "sj", "symbol_html": "s<sub>j</sub>", "meaning": "尺寸因子", "toy_value": "1.00"}],
                "genealogy": {"origin_type": "稳健统计构造", "paper_ref": "Anders & Huber 2010", "derivation_story": long_p},
                "consensus": {"level": "yellow", "badge_text": "🟡 主流默认但有前提", "rationale": long_p, "dissenting_refs": ["Lovén et al. 2012 Cell"]},
            },
        },
        "audit_protocols": {
            "reality_mechanism": {
                "title": "生成机制五问",
                "where_and_what": long_p,
                "physical_or_institutional_driver": long_p,
                "human_evidence_chain": long_p,
                "why_this_design": long_p,
                "data_footprint_and_artifacts": long_p,
            },
            "provenance_items": [
                {"item_name": "Q30", "item_kind": "threshold", "exact_value_or_role": "Q >= 30", "origin_category": "mathematical_definition", "origin_badge": "数学定义", "source_ref": "Ewing & Green 1998", "mechanism_detail": long_p, "sensitivity_shift": long_p},
                {"item_name": "padj < 0.05", "item_kind": "threshold", "exact_value_or_role": "0.05", "origin_category": "convention", "origin_badge": "历史约定", "source_ref": "Benjamini & Hochberg 1995", "mechanism_detail": long_p, "sensitivity_shift": long_p},
                {"item_name": "Oligo-dT", "item_kind": "reagent", "exact_value_or_role": "捕获 polyA", "origin_category": "benchmark_empirical", "origin_badge": "化学亲和", "source_ref": " Aviv & Leder 1972", "mechanism_detail": long_p, "sensitivity_shift": long_p},
            ],
            "operating_envelope": {
                "when_valid": long_p,
                "hard_no_go": long_p,
                "silent_failure": long_p,
                "required_qc": long_p,
            },
            "plot_forensics": {
                "plot_name": "MA 图与火山图",
                "one_element_represents": "图上 1 个点严格代表矩阵里的 1 个基因跨样本统计汇总。",
                "x_axis_math_and_unit": "横轴为以 2 为底的对数倍数变化，单位为比特倍数。",
                "y_axis_math_and_unit": "纵轴为 BH 校正后 FDR 的负十进制对数。",
                "healthy_svg": '<svg viewBox="0 0 300 200" xmlns="http://www.w3.org/2000/svg"><defs><marker id="m-ok"></marker></defs><rect width="300" height="200" fill="#FAF8F3"/></svg>',
                "artifact_svg": '<svg viewBox="0 0 300 200" xmlns="http://www.w3.org/2000/svg"><defs><marker id="m-bad"></marker></defs><rect width="300" height="200" fill="#FAF8F3"/></svg>',
                "forensics_guide": long_p,
            },
            "pipeline_and_verdict": {
                "upstream_input": "接收 tximport 汇总的原始基因级整数估计计数。",
                "downstream_consumer": "收缩后的 LFC 交给 GSEA，VST 矩阵交给 PCA 聚类。",
                "coupling_warning": "绝不可把 VST 矩阵倒灌回负二项检验。",
                "competitors_headers": ["方法", "模型", "适用场景"],
                "competitors_rows": [["DESeq2", "NB GLM", "小样本稳健"], ["limma-voom", "线性模型权重", "大队列极快"]],
                "final_verdict": long_p,
            },
        },
        "concept_checks": [
            {"check_id": "cc1", "question": "若喂入 TPM 会怎样？", "answer_analysis": long_p},
            {"check_id": "cc2", "question": "若 80% 基因全上调会怎样？", "answer_analysis": long_p},
        ],
    }


class TestFirstPrinciplesTextbookCLI(unittest.TestCase):
    def test_end_to_end_gates_and_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            bdir = Path(tmp) / "demo_book"
            subprocess.run(
                [sys.executable, str(CLI_PATH), "init-book", "--book-dir", str(bdir), "--slug", "demo", "--title", "Demo Book", "--lens", "fin-quant"],
                check=True,
            )
            ch_path = bdir / "chapters" / "ch01.json"
            script_path = bdir / "math_scripts" / "verify_ch01.py"
            script_path.write_text("assert 90 / 1.0 == 90.0\n", encoding="utf-8")

            ch = make_valid_sample_chapter()
            ch_path.write_text(json.dumps(ch, ensure_ascii=False, indent=2), encoding="utf-8")

            # 1. Must FAIL before verify-math stamps SHA-256
            rep_unsigned = cli.lint_chapter_dict(ch, book_dir=bdir)
            self.assertEqual(rep_unsigned["status"], "FAIL")
            self.assertTrue(any("Math Signature FAIL" in e for e in rep_unsigned["errors"]))

            # 2. Run verify-math -> must PASS lint-chapter and build-book (including node --check)
            subprocess.run([sys.executable, str(CLI_PATH), "verify-math", "--chapter", str(ch_path), "--script", str(script_path)], check=True)
            subprocess.run([sys.executable, str(CLI_PATH), "lint-chapter", "--chapter", str(ch_path)], check=True)
            out_html = bdir / "dist" / "demo.html"
            subprocess.run([sys.executable, str(CLI_PATH), "build-book", "--book-dir", str(bdir), "--output", str(out_html)], check=True)
            self.assertTrue(out_html.is_file())
            self.assertIn("金融学 · 投资学 · 量化与风险工程透镜", out_html.read_text(encoding="utf-8"))

            # 3. Test Anti-AI cliché, jump word, raw LaTeX, and duplicate SVG ID rejection
            signed_ch = json.loads(ch_path.read_text(encoding="utf-8"))
            bad_ch = copy.deepcopy(signed_ch)
            bad_ch["sections"][0]["paragraphs"][1]["html"] += " 值得注意的是，这里就像交响乐团一样，显然可得 \\frac{1}{2}。"
            bad_ch["audit_protocols"]["plot_forensics"]["artifact_svg"] = bad_ch["audit_protocols"]["plot_forensics"]["healthy_svg"]
            rep_bad = cli.lint_chapter_dict(bad_ch, book_dir=bdir)
            self.assertEqual(rep_bad["status"], "FAIL")
            joined = "\n".join(rep_bad["errors"])
            self.assertIn("值得注意的是", joined)
            self.assertIn("交响乐团", joined)
            self.assertIn("显然", joined)
            self.assertIn("\\frac", joined)
            self.assertIn("Duplicate SVG element id='m-ok'", joined)

            # 4. Test parse-questions closed loop
            q_md = bdir / "questions_patch_demo.md"
            q_md.write_text(
                "# 读者牛角尖追问补丁单\n\n## Question 1\n- Chapter ID: `ch01`\n- Section ID: `ch01_s1`\n"
                "- Block ID: `ch01_s1_p1`\n- Context Excerpt: 几何均值\n- Reader Question: 如果全是零怎么办？\n",
                encoding="utf-8",
            )
            q_json = bdir / "reports" / "q.json"
            subprocess.run([sys.executable, str(CLI_PATH), "parse-questions", "--markdown", str(q_md), "--output", str(q_json)], check=True)
            parsed = json.loads(q_json.read_text(encoding="utf-8"))
            self.assertEqual(parsed["question_count"], 1)
            self.assertEqual(parsed["questions"][0]["reader_question"], "如果全是零怎么办？")


if __name__ == "__main__":
    unittest.main()
