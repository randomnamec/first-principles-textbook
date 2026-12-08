#!/usr/bin/env python3
"""
Independent Mathematical Verification Script for Chapter 01 (`verify_ch01.py`)

Verifies:
  1. Stage 1 Naive Total-Count / Percentage compositional failure numbers
  2. Stage 2-4 5-gene x 3-sample DESeq2 Median-of-Ratios exact integer cube-root toy matrix
  3. Box 1.3 TPM cross-sample compositional failure counterexample
  4. Protocol II Phred Q30 and Benjamini-Hochberg FDR exact arithmetic
"""
import json
import math
import statistics


def verify_all() -> dict:
    # Raw toy count matrix: rows = G1..G5, cols = [Sample_A, Sample_B, Sample_C]
    raw = {
        "G1": [10, 10, 80],
        "G2": [20, 20, 160],
        "G3": [30, 30, 240],
        "G4": [10, 270, 80],
        "G5": [0, 5, 40],
    }

    # 1. Naive total-sum / percentage check
    tot_a = sum(v[0] for v in raw.values())  # 70
    tot_b = sum(v[1] for v in raw.values())  # 335
    tot_c = sum(v[2] for v in raw.values())  # 600
    assert (tot_a, tot_b, tot_c) == (70, 335, 600)

    pct_g1_a = raw["G1"][0] / tot_a  # 10/70 = 0.142857...
    pct_g1_b = raw["G1"][1] / tot_b  # 10/335 = 0.0298507...
    naive_fc_ba = pct_g1_b / pct_g1_a  # 70/335 = 0.208955...
    naive_log2fc = math.log2(naive_fc_ba)  # -2.2587...
    assert round(pct_g1_a * 100, 2) == 14.29
    assert round(pct_g1_b * 100, 2) == 2.99
    assert round(naive_fc_ba, 3) == 0.209
    assert round(naive_log2fc, 2) == -2.26

    # 2. Geometric mean pseudo-reference K_i^R for non-zero genes G1..G4
    geom_ref = {}
    for g, counts in raw.items():
        if 0 in counts:
            geom_ref[g] = 0.0
        else:
            prod = counts[0] * counts[1] * counts[2]
            geom_ref[g] = round(prod ** (1.0 / 3.0), 6)

    assert geom_ref == {"G1": 20.0, "G2": 40.0, "G3": 60.0, "G4": 60.0, "G5": 0.0}

    # 3. Ratios K_ij / K_i^R for non-zero genes G1..G4
    nonzero_genes = ["G1", "G2", "G3", "G4"]
    ratios_by_sample = [[], [], []]
    ratios_by_gene = {}
    for g in nonzero_genes:
        r_row = [raw[g][j] / geom_ref[g] for j in range(3)]
        ratios_by_gene[g] = r_row
        for j in range(3):
            ratios_by_sample[j].append(r_row[j])

    assert [round(x, 4) for x in ratios_by_gene["G1"]] == [0.5, 0.5, 4.0]
    assert [round(x, 4) for x in ratios_by_gene["G2"]] == [0.5, 0.5, 4.0]
    assert [round(x, 4) for x in ratios_by_gene["G3"]] == [0.5, 0.5, 4.0]
    assert [round(x, 4) for x in ratios_by_gene["G4"]] == [0.1667, 4.5, 1.3333]

    # 4. Median size factors s_A, s_B, s_C
    size_factors = [statistics.median(ratios_by_sample[j]) for j in range(3)]
    assert size_factors == [0.5, 0.5, 4.0]

    # 5. Normalized counts K_ij / s_j (including zero-containing G5!)
    norm_counts = {
        g: [round(raw[g][j] / size_factors[j], 2) for j in range(3)]
        for g in raw
    }
    assert norm_counts == {
        "G1": [20.0, 20.0, 20.0],
        "G2": [40.0, 40.0, 40.0],
        "G3": [60.0, 60.0, 60.0],
        "G4": [20.0, 540.0, 20.0],
        "G5": [0.0, 10.0, 10.0],
    }
    assert norm_counts["G4"][1] / norm_counts["G4"][0] == 27.0

    # 6. Box 1.3 TPM counterexample verification:
    # 3 genes with lengths [1kb, 2kb, 1kb]
    # Sample 1 counts: [100, 200, 100] -> RPK: [100, 100, 100], sum=300 -> TPM1 = [333333.3, 333333.3, 333333.3]
    # Sample 2 counts: [100, 200, 700] -> RPK: [100, 100, 700], sum=900 -> TPM2 = [111111.1, 111111.1, 777777.8]
    rpk1 = [100 / 1, 200 / 2, 100 / 1]
    rpk2 = [100 / 1, 200 / 2, 700 / 1]
    tpm1_g1 = rpk1[0] / sum(rpk1) * 1e6
    tpm2_g1 = rpk2[0] / sum(rpk2) * 1e6
    assert round(tpm1_g1 / tpm2_g1, 4) == 3.0  # False 3-fold drop in TPM despite identical molecule counts!

    # 7. Protocol II Phred Q30 & BH-FDR check:
    assert 10 ** (-30 / 10) == 0.001
    # BH-FDR for m = 20000 genes, rank k = 50, raw p = 0.0001: padj = 0.0001 * 20000 / 50 = 0.04
    assert round(0.0001 * 20000 / 50, 4) == 0.04

    return {
        "totals": [tot_a, tot_b, tot_c],
        "geom_ref": geom_ref,
        "size_factors": size_factors,
        "norm_counts": norm_counts,
    }


if __name__ == "__main__":
    res = verify_all()
    print(json.dumps(res, ensure_ascii=False))
