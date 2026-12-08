#!/usr/bin/env python3
"""
Independent Mathematical Verification Script for Fin-Quant Chapter 01 (`verify_ch01.py`)

Verifies:
  1. Volatility drag & Kelly compounding counterexample (+50% / -50% and 2x leverage ruin)
  2. Forward vs Backward dividend/split price adjustment arithmetic & filter look-ahead trap
  3. 10-trading-day PnL ledger: Strategy A vs Strategy B (80% VaR tail blindness vs 80% ES)
  4. 10-trading-day Position U, Position V, and 50/50 diversified portfolio P = 0.5U + 0.5V
     proving VaR subadditivity failure and ES coherence
  5. Basel III FRTB Gaussian calibration: 99% VaR (2.3263 sigma) vs 97.5% ES (2.3378 sigma)
  6. 1.4826 MAD-to-sigma constant and Andrew Lo (2002) AR(1) autocorrelated Sharpe inflation
"""
import json
import math
from statistics import NormalDist


def calc_discrete_var_es(pnl_list: list[float], alpha: float = 0.80) -> tuple[float, float]:
    """
    Compute discrete empirical Loss VaR_alpha and ES_alpha where Loss L = -PnL.
    For N=10, alpha=0.80 -> tail count k = N * (1 - alpha) = 2 worst days.
    VaR_80% is the k-th largest loss (threshold of worst 20% tail);
    ES_80% is the arithmetic average of the k largest losses.
    """
    n = len(pnl_list)
    k = int(round(n * (1.0 - alpha)))
    assert k >= 1 and abs(n * (1.0 - alpha) - k) < 1e-9
    losses_desc = sorted([-x for x in pnl_list], reverse=True)
    var_alpha = losses_desc[k - 1]
    es_alpha = sum(losses_desc[:k]) / k
    return var_alpha, es_alpha


def verify_all() -> dict:
    # 1. Volatility drag & leverage check
    # Asset rises +50% on odd period, falls -40% on even period -> arithmetic mean = +5.0%
    # Geometric 2-period multiplier: 1.50 * 0.60 = 0.90 (-10% net loss per 2 periods!)
    arith_mean = (0.50 - 0.40) / 2.0
    geom_two_step = 1.50 * 0.60
    assert round(arith_mean, 4) == 0.05
    assert round(geom_two_step, 4) == 0.90
    # At 2x leverage: +100% then -80% -> 2.0 * 0.20 = 0.40 (-60% wealth wiped out!)
    assert round((1 + 2 * 0.50) * (1 - 2 * 0.40), 4) == 0.40

    # 2. Split / Dividend forward-adjustment look-ahead check
    # Stock trades at 12.00 RMB in Year 1; after three 1-for-1 (10送10) splits over 5 years (factor 8x),
    # forward-adjusted historical Year-1 price becomes 12.00 / 8 = 1.50 RMB (falsely tripped by "price < 5 RMB" filter!)
    assert 12.00 / (2 ** 3) == 1.50

    # 3. 10-day Toy Ledger (units: 10,000 RMB = 万元 on 100万 capital)
    strat_a = [-6.0, -4.0, -1.0, 1.0, 2.0, 2.0, 3.0, 4.0, 4.0, 5.0]
    strat_b = [-30.0, -2.0, 3.0, 4.0, 5.0, 5.0, 6.0, 6.0, 6.0, 7.0]
    pos_u = [-16.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0]
    pos_v = [2.0, -16.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0]
    port_uv = [0.5 * u + 0.5 * v for u, v in zip(pos_u, pos_v)]

    assert sum(strat_a) == 10.0
    assert sum(strat_b) == 10.0
    assert sum(pos_u) == 2.0
    assert sum(pos_v) == 2.0
    assert port_uv == [-7.0, -7.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0]
    assert sum(port_uv) == 2.0

    var_a, es_a = calc_discrete_var_es(strat_a, 0.80)
    var_b, es_b = calc_discrete_var_es(strat_b, 0.80)
    var_u, es_u = calc_discrete_var_es(pos_u, 0.80)
    var_v, es_v = calc_discrete_var_es(pos_v, 0.80)
    var_uv, es_uv = calc_discrete_var_es(port_uv, 0.80)

    assert (var_a, es_a) == (4.0, 5.0)
    assert (var_b, es_b) == (2.0, 16.0)
    assert (var_u, es_u) == (-2.0, 7.0)
    assert (var_v, es_v) == (-2.0, 7.0)
    assert (var_uv, es_uv) == (7.0, 7.0)

    # Subadditivity failure check for VaR vs satisfaction for ES:
    assert var_uv > 0.5 * var_u + 0.5 * var_v  # 7.0 > -2.0 (VaR penalizes diversification!)
    assert es_uv <= 0.5 * es_u + 0.5 * es_v    # 7.0 <= 7.0 (ES coherent!)

    # 4. Basel III FRTB Gaussian calibration: 99% VaR vs 97.5% ES
    nd = NormalDist(0.0, 1.0)
    z_99 = nd.inv_cdf(0.99)       # 2.32634787...
    z_975 = nd.inv_cdf(0.975)     # 1.95996398...
    es_975_gauss = nd.pdf(z_975) / (1.0 - 0.975)  # phi(1.96) / 0.025 = 2.33780279...
    assert round(z_99, 3) == 2.326
    assert round(es_975_gauss, 3) == 2.338

    # 5. MAD normal consistency factor: 1 / Phi^{-1}(0.75) = 1.4826
    mad_scale = 1.0 / nd.inv_cdf(0.75)
    assert round(mad_scale, 4) == 1.4826

    # 6. Autocorrelation inflation of sqrt(252) Sharpe (Lo 2002):
    # For daily AR(1) correlation rho = 0.20, asymptotic variance inflation factor ≈ (1 + rho)/(1 - rho) = 1.2/0.8 = 1.50
    # So naive sqrt(252) overstates Sharpe by sqrt(1.50) ≈ 1.2247 (22.5% phantom Sharpe inflation!)
    rho = 0.20
    var_inf = (1 + rho) / (1 - rho)
    assert round(math.sqrt(var_inf), 3) == 1.225

    return {
        "strat_a": {"var80": var_a, "es80": es_a},
        "strat_b": {"var80": var_b, "es80": es_b},
        "subadditivity": {
            "var_u": var_u,
            "var_uv": var_uv,
            "es_u": es_u,
            "es_uv": es_uv,
        },
        "basel_gaussian": {"var99_sigma": round(z_99, 3), "es975_sigma": round(es_975_gauss, 3)},
    }


if __name__ == "__main__":
    print(json.dumps(verify_all(), ensure_ascii=False))
