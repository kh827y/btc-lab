"""Tables of CONF-01A: the analytical tables as JSON and all tables as markdown.

    python -m lab.conf01a_tables --analytic docs/lab/results/conf01a/analytic.json
    python -m lab.conf01a_tables --render docs/lab/results/conf01a --out docs/lab/results/conf01a/tables.md
    python -m lab.conf01a_tables --compact docs/lab/results/conf01a/report.json

`--analytic` evaluates the formulas of `lab.conf01a` on fixed grids; it uses no random number
and no data. `--render` writes the markdown tables from `analytic.json`, `tuning.json` and
`report.json`. `--compact` rewrites a result file without indentation (the same content in a
third of the bytes; the reporting file has some 4 500 cells). Every analytical number holds under the assumptions stated with its table and
is not an estimate for a market.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

from . import conf01a as C

FORMAT = "btc-lab/conf01a-analytic/1"
ROWS = (365, 730, 1065, 1461, 2500, 3652, 4717)
HORIZONS = C.EXTRA_HORIZONS[:1] + C.HORIZONS + C.EXTRA_HORIZONS[1:]
SHARPES = (0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0)
KS = (1, 10, 100, 1000, 10 ** 4, 10 ** 5, 10 ** 6)
RESERVE_YEARS = 1065 / C.DAYS
EXPLORE_YEARS = 3652 / C.DAYS
ANNUAL_VOL = C.DAILY_VOL * math.sqrt(C.DAYS)


def code_sha256():
    from . import policy as P
    from .canonical import sha256_hex
    here = Path(__file__).resolve().parent
    return sha256_hex("".join(f"{n}:{P._file_hash(here / n)}\n" for n in ("conf01a.py", "conf01a_tables.py")).encode())


def _t_mde(years, alpha, df, target=C.POWER):
    return C.ncp_needed(alpha, target, df) / math.sqrt(years)


# -- analytical tables --------------------------------------------------------------------------------
def information():
    out = []
    for n in ROWS:
        y = n / C.DAYS
        out.append({"rows": n, "years": y, "windows": {str(h): n // h for h in HORIZONS if h > 1},
                    "z_per_unit_sharpe": math.sqrt(y), "drift_se_per_year": C.drift_se(y),
                    "lab_batches": C.lab_batches(n)})
    return out


def ess_overlap():
    return [{"horizon": h, "rho": rho, "inflation": C.tau_overlap(h, rho), "share": 1.0 / C.tau_overlap(h, rho),
             "naive_size": C.naive_size(C.tau_overlap(h, rho))}
            for h in HORIZONS for rho in (0.0, 0.5, 0.9, 0.98, 0.995, 1.0)]


def capture():
    out = []
    for h in HORIZONS:
        for rho in (0.0, 0.5, 0.9, 0.98, 0.995):
            out.append({"horizon": h, "rho": rho, "capture_sign": C.capture(h, rho),
                        "capture_linear": C.capture(h, rho, "linear"),
                        "half_life_bars": math.log(0.5) / math.log(rho) if rho > 0 else 0.0,
                        "gap_per_unit_beta": C.signal_gap(1.0, h, rho)})
    return out


def regime_design_effect():
    out = []
    for stress in (0.0025, 0.01):
        for length in (100, 400, 700, 1400):
            for rho in (0.5, 0.9, 0.98, 0.995):
                for h in HORIZONS:
                    de = C.regime_design_effect(h, rho, length, stress)
                    out.append({"stress": stress, "regime_length": length, "rho": rho, "horizon": h,
                                "design_effect": de, "ess_share": 1.0 / de, "naive_size": C.naive_size(de)})
    return out


def power_sharpe():
    out = []
    for n in ROWS:
        y = n / C.DAYS
        q = C.lab_batches(n)
        for s in SHARPES:
            ncp = C.sharpe_ncp(s, y)
            out.append({"rows": n, "years": y, "sharpe": s, "ncp": ncp, "ideal_z": C.power(ncp),
                        "batch_t": C.power(ncp, df=q - 1), "six_batches": C.power(ncp, df=5),
                        "design_effect_2": C.power(ncp / math.sqrt(2.0), df=q - 1),
                        "design_effect_3": C.power(ncp / math.sqrt(3.0), df=q - 1)})
    return out


def mde_sharpe():
    out = []
    for n in ROWS:
        y = n / C.DAYS
        q = C.lab_batches(n)
        row = {"rows": n, "years": y, "ideal_z_80": C.sharpe_mde(y), "ideal_z_50": C.sharpe_mde(y, target=0.5),
               "batch_t_80": _t_mde(y, C.ALPHA, q - 1), "six_batches_80": _t_mde(y, C.ALPHA, 5),
               "twelve_batches_80": _t_mde(y, C.ALPHA, 11),
               "design_effect_2_80": C.sharpe_mde(y, design_effect=2.0),
               "design_effect_3_80": C.sharpe_mde(y, design_effect=3.0)}
        s = row["ideal_z_80"]
        row["economic_at_ideal_z_80"] = economics(s)
        out.append(row)
    return out


def economics(sharpe, on_frac=0.5, vol=C.DAILY_VOL):
    """A timing Sharpe as investment quantities, for a state rule that is on `on_frac` of the time."""
    gaps = {str(h): C.state_gap(sharpe, h, on_frac, vol) for h in C.HORIZONS}
    g28 = gaps["28"]
    return {"sharpe": sharpe, "on_frac": on_frac, "daily_vol": vol,
            "break_even_drift_per_year": C.break_even_drift(g28, 28, on_frac),
            "on_minus_off_gap": gaps,
            "skill_per_decision": {h: C.skill(g, on_frac) for h, g in gaps.items()},
            "entry_improvement_no_drift": {h: C.entry_improvement(g, int(h), on_frac) for h, g in gaps.items()},
            "entry_improvement_drift_20pct": {h: C.entry_improvement(g, int(h), on_frac, 0.20)
                                              for h, g in gaps.items()},
            "annual_gap_between_states": C.state_gap(sharpe, 365, on_frac, vol)}


def effect_units():
    out = []
    for s in SHARPES:
        for on_frac in (0.5, 0.2):
            for vol in (0.02, 0.03, 0.04):
                out.append(economics(s, on_frac, vol))
    return out


def duration():
    out = []
    for s in SHARPES:
        for alpha in (0.10, 0.05, 0.025, 0.01):
            row = {"sharpe": s, "alpha": alpha}
            for de in (1.0, 2.0, 3.0):
                row[f"years_80_de{de:g}"] = C.years_needed(s, alpha, 0.80, design_effect=de)
                row[f"years_50_de{de:g}"] = C.years_needed(s, alpha, 0.50, design_effect=de)
            out.append(row)
    return out


def horizon_model():
    """Power and economic size of the sign rule on an AR(1) signal that moves the next bar's return."""
    out = []
    for rho in (0.5, 0.9, 0.98, 0.995):
        for h in HORIZONS:
            cap = C.capture(h, rho)
            for n in (1065, 2500, 3652, 4717):
                bars = n - h - 2
                mde_beta = C.ncp_needed() / (cap * math.sqrt(bars))
                gap = C.signal_gap(mde_beta, h, rho)
                row = {"rho": rho, "horizon": h, "rows": n, "capture": cap, "mde_beta": mde_beta,
                       "mde_ideal_sharpe": mde_beta * math.sqrt(C.DAYS),
                       "mde_rule_sharpe": mde_beta * cap * math.sqrt(C.DAYS), "mde_gap": gap,
                       "mde_break_even_drift": C.break_even_drift(gap, h),
                       "mde_entry_improvement_drift_20pct": C.entry_improvement(gap, h, drift=0.20), "power": {}}
                for beta in (0.02, 0.03, 0.06, 0.12):
                    row["power"][str(beta)] = C.power(beta * cap * math.sqrt(bars))
                out.append(row)
    return out


def risk_targets():
    out = {"variance_state": [], "decline_event": []}
    for n in (180, 365, 730, 1825, 3652):
        for ratio in (1.25, 1.5, 2.0):
            for kurt in (3.0, 9.0):
                ncp = C.variance_ratio_ncp(ratio, n, 0.5, kurt)
                out["variance_state"].append({"rows": n, "vol_ratio": ratio, "kurtosis": kurt, "ncp": ncp,
                                              "power": C.power(ncp),
                                              "return_power_sharpe_0.5": C.power(C.sharpe_ncp(0.5, n / C.DAYS)),
                                              "return_power_sharpe_1.0": C.power(C.sharpe_ncp(1.0, n / C.DAYS))})
    for n in (1065, 3652, 4717):
        for h in (28, 90):
            for depth in (0.10, 0.20, 0.30):
                base = C.drawdown_probability(depth, h)
                for on_frac in (0.2, 0.5):
                    out["decline_event"].append({"rows": n, "horizon": h, "windows": n // h, "depth": depth,
                                                 "base_probability": base, "on_frac": on_frac,
                                                 "mde_probability_increase": C.proportion_mde(n // h, on_frac, base)})
    return out


def episodes():
    out = []
    for k in (2, 3, 4, 5, 8, 12, 20, 40, 80):
        row = {"episodes": k, "best_binary_p": 0.5 ** k, "perfect_record_significant": 0.5 ** k <= C.ALPHA}
        for h in (28, 90):
            mde = C.episode_mde(k, h) if k >= 3 else float("nan")
            row[f"mde_excess_return_h{h}"] = mde
            row[f"mde_in_sd_h{h}"] = mde / (C.DAILY_VOL * math.sqrt(h))
        out.append(row)
    return out


def missing():
    return [{"missing_share": m, "horizon": h, "retained_independent_gaps": C.retained_decisions(m, h),
             "retained_gaps_of_5": C.retained_decisions(m, h, 5.0)}
            for m in (0.001, 0.005, 0.01, 0.02, 0.05) for h in HORIZONS]


def regime_ceiling():
    out = []
    for g in (2, 3, 4, 6, 10):
        for tau in (0.0, 0.25, 0.5, 1.0):
            for years in (5.0, 10.0, 12.9, 25.0, 100.0, float("inf")):
                se = C.regime_se(years, g, tau) if math.isfinite(years) else tau / math.sqrt(g)
                out.append({"regimes": g, "tau": tau, "years": years, "se": se,
                            "mde_sharpe_z": C.ncp_needed() * se,
                            "mde_sharpe_t_regimes": C.ncp_needed(df=g - 1) * se})
    return out


def multiplicity():
    out = []
    for K in KS:
        for r in (0.0, 0.5, 0.8):
            crit = C.max_critical(K, 0.10, r)
            per = float(stats.norm.sf(crit))
            row = {"K": K, "r": r, "critical_z": crit, "m_eff": C.m_eff(K, r) if K > 1 else 1.0,
                   "expected_best_null_z": C.expected_max(K, r), "per_test_alpha": per}
            for name, y in (("reserve", RESERVE_YEARS), ("explore", EXPLORE_YEARS)):
                row[f"best_null_apparent_sharpe_{name}"] = C.expected_max(K, r) / math.sqrt(y)
                row[f"mde_sharpe_{name}"] = C.sharpe_mde(y, crit=crit)
            # A variance estimated from q batches has t tails; the same per-test level costs more.
            for q in (40, 12):
                row[f"mde_sharpe_explore_t{q}"] = _t_mde(EXPLORE_YEARS, per, q - 1)
                row[f"critical_t{q}"] = float(stats.t.isf(per, q - 1))
            out.append(row)
    return out


def discovery():
    out = []
    for mode in ("fixed", "count", "decay"):
        for prior in C.PRIORS:
            for s in (0.5, 1.0):
                for K in KS[2:]:
                    pi = C.prevalence(K, prior, mode)
                    d = C.discovery(K, pi, s, EXPLORE_YEARS)
                    u = C.discovery(K, pi, s, EXPLORE_YEARS, alpha=0.05)
                    out.append({"prevalence_mode": mode, "prior_at_100": prior, **d,
                                "unadjusted": {k: u[k] for k in ("power", "expected_true", "expected_false", "ppv",
                                                                 "exaggeration")}})
    return out


def replication():
    out = []
    for prior in C.PRIORS:
        for s in (0.5, 1.0, 1.5):
            for K in (1, 100, 1000, 10 ** 4):
                for persistence, bias in ((1.0, 0.0), (0.5, 0.0), (0.0, 0.0), (1.0, 0.5), (1.0, 1.0)):
                    r = C.replication(prior, s, EXPLORE_YEARS, RESERVE_YEARS, K, persistence=persistence, bias_z=bias)
                    out.append({"persistence": persistence, "bias_z": bias, **r})
    return out


def ladder():
    """Evidence ladder under explicit inputs: analytic rates and rates measured elsewhere in the repository."""
    out = []
    for prior in C.PRIORS:
        for s in (0.5, 1.0, 1.5):
            for K in (100, 1000):
                crit = C.max_critical(K, 0.10)
                stages = [("E2: family-adjusted 10% on 10 y of exploration",
                           C.power(C.sharpe_ncp(s, EXPLORE_YEARS), crit=crit), float(stats.norm.sf(crit))),
                          ("R1: one reserve check at 5% on 2.9 y", C.power(C.sharpe_ncp(s, RESERVE_YEARS)), 0.05),
                          ("P1: prospective test at 5% after 2 y", C.power(C.sharpe_ncp(s, 2.0)), 0.05),
                          ("P2: prospective test at 5% after 5 y", C.power(C.sharpe_ncp(s, 5.0)), 0.05)]
                steps = C.ladder(prior, stages[:3]) + C.ladder(prior, stages[:2] + stages[3:])[-1:]
                reach, p = [], 1.0
                for st in stages[:3]:
                    p *= st[1]
                    reach.append(p)
                reach.append(reach[1] * stages[3][1])
                out.append({"inputs": "analytic", "prior": prior, "sharpe": s, "family": K,
                            "steps": [{**st, "p_true_candidate_reaches": q} for st, q in zip(steps, reach)]})
        # Rates measured on the B1 statistic elsewhere in the repository (not an accepted method):
        # INFERENCE_VALIDITY 5.4 (a true member of a 102-family promoted at 0.10: 20.7% at
        # signal-to-noise 0.06; null searches promote something in 11.1%, i.e. about 0.11/102
        # per null member) and BENCHMARK Table 4 / EVIDENCE_PROTECTION 6 (reserve of 700 bars:
        # a true winner replicated in 25% to 63%, a false one in 4-7%).
        for label, e2, r1t, r1f in (("weaker planted effects", 0.207, 0.25, 0.055),
                                    ("stronger planted effects", 0.835, 0.55, 0.055)):
            steps = C.ladder(prior, [("E2 (measured, B1)", e2, 0.111 / 102.0), ("R1 (measured, B1)", r1t, r1f)])
            out.append({"inputs": f"repository-measured, {label}", "prior": prior, "steps": steps})
    return out


def uncounted():
    return [{"declared": d, "multiple": m, "nominal_fwer": 0.10, "actual_fwer": C.uncounted_fwer(0.10, d, m)}
            for d in (100, 1000) for m in (1, 2, 5, 10, 100)]


def shrinkage():
    return [{"tau": tau, "years": y, "factor": C.shrinkage(tau, y),
             "best_of_1000_apparent": C.expected_max(1000) / math.sqrt(y),
             "best_of_1000_posterior_mean": C.shrinkage(tau, y) * C.expected_max(1000) / math.sqrt(y)}
            for tau in (0.1, 0.2, 0.3, 0.5) for y in (RESERVE_YEARS, EXPLORE_YEARS, 12.9, 25.0)]


def split():
    out = []
    for total, label in ((4717 / C.DAYS, "2014 start"), (2526 / C.DAYS, "2020 start"), (1055 / C.DAYS, "2024 start")):
        for K in (1, 100, 1000, 10 ** 4):
            for s in (0.5, 1.0, 1.5):
                best, p_best = C.best_split(s, total, K)
                row = {"history": label, "years_total": total, "K": K, "sharpe": s, "best_reserve_share": best,
                       "best_p_found_and_replicated": p_best, "shares": []}
                for share in (0.0, 0.10, 1065 / 4717, 0.35, 0.50):
                    v = C.split(s, total, share, K)
                    row["shares"].append({k: v[k] for k in ("reserve_share", "power", "reserve_power_true",
                                                            "p_true_found_and_replicated", "ppv", "ppv_after")})
                out.append(row)
    return out


def domains():
    out = []
    for name, start in C.DOMAINS:
        explore, reserve = C.domain_rows(start)
        total = explore + reserve
        own = int(round(0.7 * total))
        row = {"domain": name, "start": start.isoformat(), "explore_rows": explore, "reserve_rows": reserve,
               "total_rows": total}
        for label, n in (("proposed_explore", explore), ("proposed_reserve", reserve), ("no_reserve", total),
                         ("own_70_30_explore", own), ("own_70_30_reserve", total - own)):
            y = n / C.DAYS
            row[label] = None if n == 0 else {
                "rows": n, "years": y, "mde_sharpe_single": C.sharpe_mde(y),
                "mde_sharpe_family_1000": C.sharpe_mde(y, crit=C.max_critical(1000)),
                "power_sharpe_1": C.power(C.sharpe_ncp(1.0, y)), "windows_28": n // 28, "windows_90": n // 90,
                "triage_single": C.triage(y)["class"], "triage_family_1000": C.triage(y, K=1000)["class"]}
        out.append(row)
    return out


def budgets():
    out = []
    for b in (1, 2, 5, 10, 30, 100):
        row = {"plain_5pct": C.budget(b), "fwer_10pct": C.budget(b, fwer=0.10)}
        for s in (1.0, 1.5):
            ncp = C.sharpe_ncp(s, RESERVE_YEARS)
            row[f"reserve_power_sharpe_{s}"] = {"plain_5pct": C.power(ncp), "fwer_10pct": C.power(ncp, 0.10 / b)}
        row["per_concept_two_looks_false_rate"] = 1.0 - 0.95 ** 2
        out.append(row)
    return out


def pooled():
    out = []
    for years, label in ((RESERVE_YEARS, "reserve 2.9 y"), (1.0, "prospective 1 y"), (2.0, "prospective 2 y"),
                         (3.0, "prospective 3 y")):
        for s in (0.5, 1.0):
            for theta in (0.1, 0.3, 0.5, 0.8):
                for m in (5, 10, 20, 50):
                    for rbar in (0.0, 0.1, 0.3):
                        v = C.pooled_versus_single(theta, s, years, m, rbar)
                        cnt = C.count_test(theta, s, years, m)
                        out.append({"data": label, "years": years, "sharpe": s, **v,
                                    "gain_condition": theta * math.sqrt(m / (1 + (m - 1) * rbar)),
                                    "count_test_power": cnt["power"], "count_test_size": cnt["size"]})
    return out


def prospective():
    out = []
    for years in (0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0):
        row = {"years": years, "windows_28": int(years * C.DAYS) // 28, "mde_sharpe_80": C.sharpe_mde(years),
               "mde_break_even_drift_80": C.sharpe_mde(years) * ANNUAL_VOL, "single": {}, "pooled_10_theta_0.5": {}}
        for s in (0.5, 1.0, 1.5, 2.0):
            row["single"][str(s)] = C.power(C.sharpe_ncp(s, years))
            row["pooled_10_theta_0.5"][str(s)] = C.power(C.pooled_ncp(0.5, s, years, 10, 0.1))
        out.append(row)
    return out


def sequential_theory():
    out = {"repeated_unadjusted": [{"looks": k, "size": C.repeated_size(k)} for k in (1, 2, 4, 5, 10, 20, 60)],
           "designs": [], "mixture_boundary": []}
    for looks in (5, 20):
        t = np.arange(1, looks + 1) / looks
        for kind in ("obf", "pocock"):
            b = C.gs_bounds(t, C.ALPHA, kind)
            row = {"looks": looks, "kind": kind, "first_bound": float(b[0]), "middle_bound": float(b[looks // 2 - 1]),
                   "last_bound": float(b[-1]), "operating": []}
            for s in (0.5, 1.0, 1.5, 2.0):
                ncp = C.sharpe_ncp(s, 5.0)
                op = C.gs_operating(b, t, ncp)
                row["operating"].append({"sharpe": s, "ncp_at_5_years": ncp, "fixed_power": C.power(ncp),
                                         "power": op["power"], "expected_years": 5.0 * op["expected_information"]})
            out["designs"].append(row)
    for tau2 in (0.02, 0.08, 0.3):
        for t in (4, 13, 26, 65, 130):
            out["mixture_boundary"].append({"tau2": tau2, "increments": t, "z_bound": C.mixture_bound(t, C.ALPHA, tau2),
                                            "fixed_z": C.zq(C.ALPHA)})
    return out


def triage_examples():
    cases = [
        ("one prespecified timing rule, exogenous daily signal, 10 y of exploration", dict(years=EXPLORE_YEARS)),
        ("the same rule checked once on a 2.9 y reserve", dict(years=RESERVE_YEARS)),
        ("the same rule, one year of prospective data", dict(years=1.0)),
        ("a member of a declared family of 1 000 independent hypotheses", dict(years=EXPLORE_YEARS, K=1000)),
        ("a member of a declared family of 1 000 with pairwise correlation 0.8",
         dict(years=EXPLORE_YEARS, K=1000, r=0.8)),
        ("a member of a search of 1 000 000", dict(years=EXPLORE_YEARS, K=10 ** 6)),
        ("slow state rule under hidden drift regimes (design effect 3)", dict(years=EXPLORE_YEARS, design_effect=3.0)),
        ("claim about the next regime; 4 regimes, Sharpe assumed to vary by 0.5 between regimes",
         dict(years=12.9, regimes=4, regime_tau=0.5)),
        ("the same with the Sharpe assumed to vary by 1.0 between regimes",
         dict(years=12.9, regimes=4, regime_tau=1.0)),
        ("domain that starts in 2020 (4 y of exploration)", dict(years=1461 / C.DAYS)),
        ("domain that starts in 2024, all 2.9 y used for one test", dict(years=1055 / C.DAYS)),
        ("deep-drawdown rule with 4 episodes in the whole history", dict(years=12.9, episodes=4)),
        ("exogenous state rule with about 46 entries in 12.9 y, design effect 2",
         dict(years=12.9, episodes=46, design_effect=2.0)),
    ]
    return [{"question": q, "inputs": kw, **C.triage(**kw)} for q, kw in cases]


TABLES = {"information": information, "ess_overlap": ess_overlap, "capture": capture,
          "regime_design_effect": regime_design_effect, "power_sharpe": power_sharpe, "mde_sharpe": mde_sharpe,
          "effect_units": effect_units, "duration": duration, "horizon_model": horizon_model,
          "risk_targets": risk_targets, "episodes": episodes, "missing": missing, "regime_ceiling": regime_ceiling,
          "multiplicity": multiplicity, "discovery": discovery, "replication": replication, "ladder": ladder,
          "uncounted": uncounted, "shrinkage": shrinkage, "split": split, "domains": domains, "budgets": budgets,
          "pooled": pooled, "prospective": prospective, "sequential_theory": sequential_theory,
          "triage_examples": triage_examples}


def _clean(x):
    """JSON without NaN or Infinity: they become null and the strings 'inf' / '-inf'."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        x = float(x)
        return None if math.isnan(x) else ("inf" if x == math.inf else "-inf" if x == -math.inf else x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def analytic():
    out = {"format": FORMAT, "code_sha256": code_sha256(),
           "assumptions": {"daily_vol": C.DAILY_VOL, "days_per_year": C.DAYS, "alpha_one_sided": C.ALPHA,
                           "power_target": C.POWER, "priors": list(C.PRIORS), "explore_years": EXPLORE_YEARS,
                           "reserve_years": RESERVE_YEARS, "boundary": C.BOUNDARY.isoformat(),
                           "activation_assumed": C.ACTIVATION.isoformat(),
                           "statement": "Gaussian statistics with unit variance unless a row says otherwise; "
                                        "independent returns unless a design effect is stated"},
           "triage_rules": C.TRIAGE}
    for name, fn in TABLES.items():
        out[name] = fn()
    return _clean(out)


# -- markdown ------------------------------------------------------------------------------------------
def pct(x, digits=1):
    return "—" if x is None else f"{100.0 * x:.{digits}f}%"


def num(x, digits=2):
    if x is None:
        return "—"
    if isinstance(x, str):
        return "∞" if x == "inf" else x
    return f"{x:.{digits}f}"


def big(x):
    if x is None:
        return "—"
    if isinstance(x, int):
        return f"{x:,}".replace(",", " ")
    return f"{x:,.0f}".replace(",", " ") if abs(x) >= 100 else (f"{x:.1f}" if abs(x) >= 10 else f"{x:.2f}")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def ci(r, digits=1):
    """A rate record with its 95% Wilson interval."""
    if not r or r.get("rate") is None:
        return "—"
    return f"{100 * r['rate']:.{digits}f}% [{100 * r['lo']:.{digits}f}, {100 * r['hi']:.{digits}f}]"


def _find(cells, **kw):
    out = [c for c in cells if all(c.get(k) == v or (isinstance(v, float) and isinstance(c.get(k), float)
                                                     and abs(c[k] - v) < 1e-9) for k, v in kw.items())]
    return out


def _one(cells, **kw):
    got = _find(cells, **kw)
    return got[0] if got else None


def probit_mde(points, target=C.POWER):
    """Effect at which a measured power curve reaches `target`, by a line through probit(power).

    `points` is a list of (effect, rate). Rates of 0 or 1 are not used. Returns (effect or
    None, True when the answer lies beyond the largest effect of the grid).
    """
    xs = [(b, float(stats.norm.ppf(p))) for b, p in points if p is not None and 0.0 < p < 1.0]
    if len(xs) < 2:
        return None, False
    b, z = np.array(xs).T
    slope, intercept = np.polyfit(b, z, 1)
    if slope <= 0:
        return None, False
    mde = (float(stats.norm.ppf(target)) - intercept) / slope
    return float(mde), bool(mde > max(p[0] for p in points))


def render_analytic(a):
    doc = []
    add = doc.append
    add("## A. Analytical tables\n\nFormulas of `lab.conf01a` on fixed grids (`analytic.json`). Each holds under the "
        "assumptions stated with it. One-sided 5% tests, 80% power, daily volatility 3% unless stated.\n")

    add("### A1. Rows, windows and information by sample length\n\nAssumption: none for the counts; the last three "
        "columns assume independent returns.\n")
    add(table(["Rows", "Years", "Windows 7 / 14 / 28 / 56 / 90 / 180", "Expected z per unit of timing Sharpe",
               "Std. error of annual drift", "Batches (lab rule)"],
              [[r["rows"], num(r["years"], 1), " / ".join(str(r["windows"][str(h)]) for h in (7, 14, 28, 56, 90, 180)),
                num(r["z_per_unit_sharpe"]), pct(r["drift_se_per_year"]), r["lab_batches"]] for r in a["information"]]))

    add("### A2. Effective observations per row: overlapping outcomes against a persistent signal\n\nShare of rows "
        "that count as independent when an h-bar outcome is observed every bar and related to a signal of "
        "persistence ρ (Bartlett). Assumes independent returns and an exogenous AR(1) signal. In brackets: the "
        "actual size of a nominal 5% test that treats the rows as independent.\n")
    rhos = (0.0, 0.5, 0.9, 0.98, 0.995, 1.0)
    add(table(["Horizon"] + [f"ρ = {r:g}" for r in rhos],
              [[h] + [f"{_one(a['ess_overlap'], horizon=h, rho=r)['share']:.3f} "
                      f"({pct(_one(a['ess_overlap'], horizon=h, rho=r)['naive_size'], 0)})" for r in rhos]
               for h in HORIZONS]))

    add("### A3. Share of the ideal timing Sharpe captured by a sign rule held for h bars\n\nAssumes a Gaussian AR(1) "
        "signal that moves only the next bar's return. The ideal rule holds the signal itself for one bar.\n")
    rhos = (0.0, 0.5, 0.9, 0.98, 0.995)
    add(table(["Horizon"] + [f"ρ = {r:g}" for r in rhos],
              [[h] + [num(_one(a["capture"], horizon=h, rho=r)["capture_sign"]) for r in rhos] for h in HORIZONS]))

    add("### A4. Variance inflation under hidden drift regimes\n\nDesign effect of the per-bar timing statistic of a "
        "sign rule when expected returns move by ±0.3% a day (stress 0.01) in hidden regimes unrelated to the "
        "signal. Effective observations = rows / design effect. In brackets: actual size of a nominal 5% test "
        "that ignores it. Assumes a symmetric two-state regime and an exogenous AR(1) signal.\n")
    for length in (400, 1400):
        add(f"Regime length {length} bars:\n")
        rhos = (0.5, 0.9, 0.98, 0.995)
        add(table(["Horizon"] + [f"ρ = {r:g}" for r in rhos],
                  [[h] + [f"{c['design_effect']:.2f} ({pct(c['naive_size'], 0)})"
                          for c in (_one(a["regime_design_effect"], stress=0.01, regime_length=length, rho=r, horizon=h)
                                    for r in rhos)] for h in HORIZONS]))

    add("### A5. Power of one prespecified one-sided 5% test\n\nIdealised: independent Gaussian terms, efficient "
        "statistic, expected z = Sharpe × √years. `t` uses the lab's batch count; `DE 2` and `DE 3` divide the "
        "information by a design effect of 2 and 3.\n")
    for col, label in (("ideal_z", "Idealised z-test"), ("batch_t", "Batch t-test, lab batch count"),
                       ("six_batches", "t-test on six batches"), ("design_effect_3", "Design effect 3, batch t-test")):
        add(f"{label}:\n")
        add(table(["Rows (years)"] + [f"Sharpe {x:g}" for x in SHARPES],
                  [[f"{n} ({n / C.DAYS:.1f})"] + [pct(_one(a["power_sharpe"], rows=n, sharpe=x)[col], 0) for x in SHARPES]
                   for n in ROWS]))

    add("### A6. Minimum detectable timing Sharpe (80% power, one-sided 5%)\n")
    add(table(["Rows (years)", "Idealised", "Idealised, 50% power", "Batch t", "12 batches", "6 batches", "DE 2", "DE 3",
               "Break-even drift at the idealised MDE"],
              [[f"{r['rows']} ({r['years']:.1f})", num(r["ideal_z_80"]), num(r["ideal_z_50"]), num(r["batch_t_80"]),
                num(r["twelve_batches_80"]), num(r["six_batches_80"]), num(r["design_effect_2_80"]),
                num(r["design_effect_3_80"]), pct(r["economic_at_ideal_z_80"]["break_even_drift_per_year"], 0) + " a year"]
               for r in a["mde_sharpe"]]))

    add("### A7. What a timing Sharpe means for an investor\n\nState rule that is on half of the time, state outlasting "
        "the holding period, daily volatility 3%. Gap: expected h-bar log return when on minus when off. "
        "Break-even drift: the annual drift above which waiting when off loses to buying at once despite real "
        "skill. Entry improvement: expected log-price gain of a purchase deferred by h bars when off, at zero "
        "drift and at 20% a year.\n")
    rows = []
    for x in SHARPES:
        e = next(r for r in a["effect_units"] if r["sharpe"] == x and r["on_frac"] == 0.5 and r["daily_vol"] == 0.03)
        rows.append([f"{x:g}", pct(e["break_even_drift_per_year"], 0), pct(e["annual_gap_between_states"], 0)]
                    + [pct(e["on_minus_off_gap"][str(h)]) for h in C.HORIZONS]
                    + [f"{pct(e['entry_improvement_no_drift']['28'])} / {pct(e['entry_improvement_drift_20pct']['28'])}"])
    add(table(["Timing Sharpe", "Break-even drift a year", "Annualised gap between states"]
              + [f"Gap, h = {h}" for h in C.HORIZONS] + ["Entry improvement at h = 28: no drift / 20% drift"], rows))

    add("### A8. Years of data for 80% power\n")
    add(table(["Timing Sharpe", "α = 10%", "α = 5%", "α = 2.5%", "α = 1%", "α = 5%, DE 2", "α = 5%, DE 3",
               "α = 5%, 50% power"],
              [[f"{x:g}"] + [big(_one(a["duration"], sharpe=x, alpha=al)["years_80_de1"]) for al in (0.10, 0.05, 0.025, 0.01)]
               + [big(_one(a["duration"], sharpe=x, alpha=0.05)[k]) for k in ("years_80_de2", "years_80_de3", "years_50_de1")]
               for x in SHARPES]))

    add("### A9. Minimum detectable effect by horizon, sign rule on a persistent signal\n\nModel of A3 with 3 652 rows "
        "(ten years). The detectable *rule* Sharpe is the same at every horizon (A6); what changes is how large "
        "the underlying signal must be and what the effect is worth per decision. Gap: on-minus-off expected "
        "h-bar return at the minimum detectable effect.\n")
    for rho in (0.5, 0.9, 0.98):
        add(f"Signal persistence ρ = {rho:g}:\n")
        add(table(["Horizon", "Capture", "MDE ideal Sharpe", "MDE gap per decision", "MDE break-even drift a year",
                   "Entry improvement at 20% drift", "Power at signal-to-noise 0.02 / 0.03 / 0.06"],
                  [[h, num(c["capture"]), num(c["mde_ideal_sharpe"]), pct(c["mde_gap"]), pct(c["mde_break_even_drift"], 0),
                    pct(c["mde_entry_improvement_drift_20pct"]),
                    " / ".join(pct(c["power"][b], 0) for b in ("0.02", "0.03", "0.06"))]
                   for h in HORIZONS for c in [_one(a["horizon_model"], rho=rho, horizon=h, rows=3652)]]))

    add("### A10. Risk targets against return targets\n\nPower to detect that volatility differs between two exogenous "
        "states (ratio of volatilities), against the power to detect a return effect in the same number of "
        "days. Kurtosis 3 is Gaussian, 9 is Student-t(5). Assumes independent returns within a state.\n")
    add(table(["Days", "Vol ratio 1.25 (kurtosis 3 / 9)", "Vol ratio 1.5", "Vol ratio 2.0", "Return effect, Sharpe 0.5",
               "Return effect, Sharpe 1.0"],
              [[n] + [" / ".join(pct(_one(a["risk_targets"]["variance_state"], rows=n, vol_ratio=r, kurtosis=k)["power"], 0)
                                 for k in (3.0, 9.0)) for r in (1.25, 1.5, 2.0)]
               + [pct(_one(a["risk_targets"]["variance_state"], rows=n, vol_ratio=1.5, kurtosis=3.0)[k], 0)
                  for k in ("return_power_sharpe_0.5", "return_power_sharpe_1.0")] for n in (180, 365, 730, 1825, 3652)]))
    add("Smallest detectable increase in the probability of a decline inside an h-bar window, flagged against "
        "unflagged non-overlapping windows (base rate from a driftless Gaussian walk):\n")
    add(table(["Rows", "Horizon", "Windows", "Decline", "Base probability", "MDE, 20% flagged", "MDE, 50% flagged"],
              [[c["rows"], c["horizon"], c["windows"], pct(c["depth"], 0), pct(c["base_probability"], 0),
                "+" + pct(c["mde_probability_increase"], 0) if c["mde_probability_increase"] is not None else "not detectable",
                "+" + pct(d["mde_probability_increase"], 0) if d["mde_probability_increase"] is not None else "not detectable"]
               for c in a["risk_targets"]["decline_event"] if c["on_frac"] == 0.2
               for d in [_one(a["risk_targets"]["decline_event"], rows=c["rows"], horizon=c["horizon"], depth=c["depth"],
                              on_frac=0.5)]]))

    add("### A11. Rare events\n\nIndependent episodes, each one h-bar outcome. Best p: the smallest one-sided p-value a "
        "perfect record of a binary outcome can reach against a 50% base rate. MDE: smallest mean excess h-bar "
        "return a t-test detects with 80% power.\n")
    add(table(["Episodes", "Best p of a perfect record", "MDE excess return, h = 28", "MDE, h = 90", "in h-bar std. deviations"],
              [[r["episodes"], f"{r['best_binary_p']:.4f}" + ("" if r["perfect_record_significant"] else " (cannot reach 5%)"),
                pct(r["mde_excess_return_h28"], 0), pct(r["mde_excess_return_h90"], 0), num(r["mde_in_sd_h90"])]
               for r in a["episodes"]]))

    add("### A12. Decisions that survive missing bars\n\nShare of h-bar decisions whose holding period contains no "
        "missing bar, when a share of bars is missing: independent single gaps / gaps in runs of five.\n")
    add(table(["Missing bars"] + [f"h = {h}" for h in HORIZONS],
              [[pct(m, 1)] + [f"{pct(c['retained_independent_gaps'], 0)} / {pct(c['retained_gaps_of_5'], 0)}"
                              for h in HORIZONS for c in [_one(a["missing"], missing_share=m, horizon=h)]]
               for m in (0.001, 0.005, 0.01, 0.02, 0.05)]))

    add("### A13. The ceiling set by the number of regimes\n\nMinimum detectable *mean* timing Sharpe across "
        "exchangeable regimes when the true Sharpe differs between regimes with standard deviation τ (t-test on "
        "regime means, 80% power). The last column is the limit of infinitely many rows.\n")
    add(table(["Regimes", "τ", "5 y", "10 y", "12.9 y", "25 y", "100 y", "∞"],
              [[g, f"{tau:g}"] + [num(_one(a["regime_ceiling"], regimes=g, tau=tau, years=y)["mde_sharpe_t_regimes"])
                                  for y in (5.0, 10.0, 12.9, 25.0, 100.0, "inf")]
               for g in (2, 4, 6, 10) for tau in (0.0, 0.25, 0.5, 1.0)]))

    add("### A14. What a search costs\n\nMax-statistic over K one-sided tests at family-wise 10%. Independent Gaussian "
        "statistics unless a correlation is given. Best null: expected apparent Sharpe of the best of K "
        "hypotheses when none is true. MDE on ten years of exploration; `t40` and `t12` use the tails of a "
        "variance estimated from 40 or 12 batches.\n")
    add(table(["K", "Critical z", "Effective tests at r = 0.5 / 0.8", "Best null Sharpe, 10 y", "Best null Sharpe, 2.9 y",
               "MDE Sharpe, 10 y", "MDE, t40", "MDE, t12"],
              [[big(K), num(c["critical_z"]),
                " / ".join(big(_one(a["multiplicity"], K=K, r=r)["m_eff"]) for r in (0.5, 0.8)),
                num(c["best_null_apparent_sharpe_explore"]), num(c["best_null_apparent_sharpe_reserve"]),
                num(c["mde_sharpe_explore"]), num(c["mde_sharpe_explore_t40"]), num(c["mde_sharpe_explore_t12"])]
               for K in KS for c in [_one(a["multiplicity"], K=K, r=0.0)]]))

    add("### A15. Discovery on ten years of exploration\n\nExpected true and false discoveries and the share of true "
        "ones among the selected (PPV). `fixed`: the share of true hypotheses stays at the prior however many "
        "are generated. `count`: all true hypotheses are among the first 100. Family-wise 10% / unadjusted 5% "
        "per test. Exaggeration: expected in-sample estimate of a selected true effect over its true size.\n")
    for mode in ("fixed", "count"):
        for s in (0.5, 1.0):
            add(f"Prevalence `{mode}`, true timing Sharpe {s:g}:\n")
            rows = []
            for prior in C.PRIORS:
                for K in KS[2:]:
                    c = _one(a["discovery"], prevalence_mode=mode, prior_at_100=prior, sharpe=s, K=K)
                    u = c["unadjusted"]
                    rows.append([pct(prior, 0), big(K), pct(c["power"], 2), f"{c['expected_true']:.2f} / {c['expected_false']:.2f}",
                                 pct(c["ppv"], 0), num(c["exaggeration"]),
                                 f"{big(u['expected_true'])} / {big(u['expected_false'])}", pct(u["ppv"], 1)])
            add(table(["Prior at K = 100", "K", "Power per true hypothesis", "True / false, FWER 10%", "PPV", "Exaggeration",
                       "True / false, unadjusted 5%", "PPV unadjusted"], rows))

    add("### A16. Replication on the reserve\n\nDiscovery by max-statistic at 10% on ten years, then one check at "
        "one-sided 5% on 2.9 years. `Believed`: the reserve power one would compute from the in-sample "
        "estimate. `P(replicate)`: over all promoted candidates. Persistence: share of the effect that survives. "
        "Shared defect: a common shift of the reserve statistic in z units.\n")
    rows = []
    for prior in C.PRIORS:
        for s in (0.5, 1.0, 1.5):
            for K in (1, 1000):
                c = next(r for r in a["replication"] if r["prior"] == prior and r["sharpe"] == s and r["K"] == K
                         and r["persistence"] == 1.0 and r["bias_z"] == 0.0)
                rows.append([pct(prior, 0), f"{s:g}", big(K), pct(c["power"], 1), pct(c["ppv"], 0),
                             pct(c["reserve_power_true"], 0), pct(c["reserve_power_if_estimate_believed"], 0),
                             pct(c["p_replicate"], 0), pct(c["ppv_after"], 1), pct(c["p_true_found_and_replicated"], 1)])
    add(table(["Prior", "Sharpe", "K", "Discovery power", "PPV promoted", "Reserve power, true", "Believed",
               "P(replicate)", "PPV after", "P(found and replicated)"], rows))
    rows = []
    for persistence, bias, label in ((1.0, 0.0, "intact"), (0.5, 0.0, "half of the effect survives"),
                                     (0.0, 0.0, "effect ended at the boundary"), (1.0, 0.5, "shared defect 0.5 z"),
                                     (1.0, 1.0, "shared defect 1 z")):
        c = next(r for r in a["replication"] if r["prior"] == 0.05 and r["sharpe"] == 1.0 and r["K"] == 1000
                 and r["persistence"] == persistence and r["bias_z"] == bias)
        rows.append([label, pct(c["reserve_power_true"], 0), pct(c["reserve_false_rate"], 0),
                     num(c["likelihood_ratio_reserve"], 1), pct(c["ppv_after"], 1)])
    add("Prior 5%, Sharpe 1.0, K = 1 000:\n")
    add(table(["Reserve condition", "True candidate replicates", "False candidate replicates", "Likelihood ratio",
               "PPV after"], rows))

    add("### A17. Evidence ladder\n\nLikelihood ratio of each grade and the share of true candidates after it, for "
        "priors of 1%, 5% and 20%. Stages are assumed independent given the truth (non-overlapping data, no "
        "shared defect). `Reaches`: probability that a true candidate gets this far.\n")
    for s in (0.5, 1.0, 1.5):
        add(f"Analytic inputs, true timing Sharpe {s:g}, family of 1 000:\n")
        rows = []
        for i in range(4):
            first = next(r for r in a["ladder"] if r["inputs"] == "analytic" and r["sharpe"] == s and r["family"] == 1000)
            st = first["steps"][i]
            row = [st["stage"], pct(st["p_pass_true"], 1), pct(st["p_pass_false"], 3), num(st["likelihood_ratio"], 1)]
            for prior in C.PRIORS:
                r = next(r for r in a["ladder"] if r["inputs"] == "analytic" and r["sharpe"] == s and r["family"] == 1000
                         and r["prior"] == prior)
                row.append(pct(r["steps"][i]["ppv"], 1))
            row.append(pct(st["p_true_candidate_reaches"], 2))
            rows.append(row)
        add(table(["Stage", "P(pass | true)", "P(pass | false)", "LR", "PPV, prior 1%", "PPV, prior 5%",
                   "PPV, prior 20%", "Reaches"], rows))
    add("Inputs measured on the B1 statistic elsewhere in the repository (not an accepted method; `INFERENCE_VALIDITY` "
        "§5.4, `EVIDENCE_PROTECTION` §6):\n")
    rows = []
    for label in ("weaker planted effects", "stronger planted effects"):
        for i in range(2):
            rs = [r for r in a["ladder"] if r["inputs"] == f"repository-measured, {label}"]
            st = rs[0]["steps"][i]
            rows.append([label, st["stage"], pct(st["p_pass_true"], 1), pct(st["p_pass_false"], 2), num(st["likelihood_ratio"], 1)]
                        + [pct(next(r for r in rs if r["prior"] == p)["steps"][i]["ppv"], 1) for p in C.PRIORS])
    add(table(["Case", "Stage", "P(pass | true)", "P(pass | false)", "LR", "PPV, prior 1%", "PPV, prior 5%", "PPV, prior 20%"],
              rows))

    add("### A18. Configurations that were tried but not counted\n")
    add(table(["Declared family", "Tried / declared", "Nominal family-wise level", "Actual"],
              [[big(r["declared"]), f"{r['multiple']}×", pct(r["nominal_fwer"], 0), pct(r["actual_fwer"], 0)]
               for r in a["uncounted"]]))

    add("### A19. Shrinking a selected estimate\n\nPosterior-mean factor for an observed Sharpe when true Sharpes are "
        "N(0, τ²) and every hypothesis has some effect (normal-normal model). The best of 1 000 null-like "
        "candidates is shown before and after shrinkage.\n")
    add(table(["τ (spread of true Sharpes)", "Years", "Shrinkage factor", "Best of 1 000, apparent", "after shrinkage"],
              [[f"{r['tau']:g}", num(r["years"], 1), num(r["factor"]), num(r["best_of_1000_apparent"]),
                num(r["best_of_1000_posterior_mean"])] for r in a["shrinkage"] if r["years"] in (a["assumptions"]["explore_years"], 12.9)]))

    add("### A20. Splitting one history between discovery and a reserve\n\nProbability that a true candidate is found "
        "(family-wise 10% over K) and then replicated once at 5%, by the share of the history held back. The "
        "reserve share 0.226 is the proposed boundary on a 2014 start. `PPV after` uses a 5% prior.\n")
    for label in ("2014 start", "2020 start", "2024 start"):
        add(f"{label} ({next(r for r in a['split'] if r['history'] == label)['years_total']:.1f} years):\n")
        rows = []
        for r in a["split"]:
            if r["history"] != label or r["K"] not in (1, 1000):
                continue
            sh = {round(x["reserve_share"], 3): x for x in r["shares"]}
            rows.append([big(r["K"]), f"{r['sharpe']:g}", pct(sh[0.0]["power"], 1)]
                        + [f"{pct(sh[k]['p_true_found_and_replicated'], 1)}" for k in (0.1, 0.226, 0.35, 0.5)]
                        + [f"{r['best_reserve_share']:.2f} → {pct(r['best_p_found_and_replicated'], 1)}",
                           pct(sh[0.226]["ppv_after"], 0)])
        add(table(["K", "Sharpe", "Found, no reserve", "Found and replicated, reserve 10%", "22.6%", "35%", "50%",
                   "Best share → probability", "PPV after, 22.6%"], rows))

    add("### A21. Data domains under the proposed boundary\n\nBoundary 2024-01-01; activation assumed 2026-12-01 "
        "(a planning assumption, not a decision). Start dates are the documented coverage in `DATA.md`; coverage "
        "is not research eligibility. MDE: timing Sharpe of one prespecified test at 80% power / of a member of "
        "a family of 1 000. Class: `lab.conf01a.triage` for a single test / a family of 1 000.\n")
    rows = []
    for r in a["domains"]:
        def cellf(x):
            return "none" if x is None else (f"{x['rows']} rows, MDE {x['mde_sharpe_single']:.2f} / "
                                              f"{x['mde_sharpe_family_1000']:.2f}, {x['triage_single']} / {x['triage_family_1000']}")
        rows.append([r["domain"], r["start"], cellf(r["proposed_explore"]), cellf(r["proposed_reserve"]),
                     cellf(r["no_reserve"]), cellf(r["own_70_30_explore"])])
    add(table(["Domain", "Coverage starts", "(a) exploration before 2024", "(a) reserve from 2024",
               "(b) no reserve: all history", "(d) own manifest: first 70%"], rows))

    add("### A22. Reserve query budgets\n\nAll queried candidates false. `Plain`: every query at one-sided 5%. "
        "`Family-wise`: per-query level that keeps the chance of any false replication in the whole budget at "
        "10%. Reserve power is for a true candidate on 2.9 years.\n")
    add(table(["Queries", "Expected false, plain", "P(any false), plain", "Best null z among them", "Bits (ternary verdicts)",
               "Per-query level, family-wise", "Reserve power at Sharpe 1.0: plain / family-wise", "at Sharpe 1.5"],
              [[r["plain_5pct"]["queries"], num(r["plain_5pct"]["expected_false"]), pct(r["plain_5pct"]["p_any_false"], 0),
                num(r["plain_5pct"]["best_of_budget_z"]), num(r["plain_5pct"]["bits_ternary"], 1),
                pct(r["fwer_10pct"]["alpha_each"], 2),
                f"{pct(r['reserve_power_sharpe_1.0']['plain_5pct'], 0)} / {pct(r['reserve_power_sharpe_1.0']['fwer_10pct'], 0)}",
                f"{pct(r['reserve_power_sharpe_1.5']['plain_5pct'], 0)} / {pct(r['reserve_power_sharpe_1.5']['fwer_10pct'], 0)}"]
               for r in a["budgets"]]))

    add("### A23. One pooled test against single tests\n\nm frozen candidates, a share θ of them true with timing "
        "Sharpe 1.0, average correlation r̄ between their timing series, 2.9-year reserve. Pooled: one test of "
        "the equal-weight composite at 5%. Singles: m tests at 5%/m; probability that at least one true "
        "candidate is confirmed. Count: test that more candidates replicate at 5% than chance. The pooled test "
        "gains over one true candidate when θ·√(m / (1 + (m − 1)·r̄)) > 1.\n")
    rows = []
    for theta in (0.1, 0.3, 0.5, 0.8):
        for m in (5, 20, 50):
            cs = [next(r for r in a["pooled"] if r["data"] == "reserve 2.9 y" and r["sharpe"] == 1.0 and r["theta"] == theta
                       and r["m"] == m and r["rbar"] == rb) for rb in (0.0, 0.1, 0.3)]
            rows.append([f"{theta:g}", m, " / ".join(num(c["gain_condition"]) for c in cs),
                         " / ".join(pct(c["pooled_power"], 0) for c in cs), pct(cs[0]["p_any_true_confirmed"], 0),
                         pct(cs[0]["count_test_power"], 0), pct(cs[0]["one_unadjusted_single_power"], 0)])
    add(table(["θ", "m", "Gain condition at r̄ = 0 / 0.1 / 0.3", "Pooled power at r̄ = 0 / 0.1 / 0.3",
               "Any true single confirmed (Bonferroni)", "Count test", "One true candidate alone at 5%"], rows))

    add("### A24. Prospective evidence\n\nPower of one frozen candidate, and of a pooled stream of ten candidates of "
        "which half are true (r̄ = 0.1), after T years of own-captured data.\n")
    add(table(["Years", "28-bar windows", "MDE Sharpe", "MDE as break-even drift a year",
               "Single: Sharpe 0.5 / 1.0 / 1.5 / 2.0", "Pooled stream: Sharpe 0.5 / 1.0 / 1.5 / 2.0"],
              [[num(r["years"], 1), r["windows_28"], num(r["mde_sharpe_80"]), pct(r["mde_break_even_drift_80"], 0),
                " / ".join(pct(r["single"][k], 0) for k in ("0.5", "1.0", "1.5", "2.0")),
                " / ".join(pct(r["pooled_10_theta_0.5"][k], 0) for k in ("0.5", "1.0", "1.5", "2.0"))]
               for r in a["prospective"]]))

    add("### A25. Sequential designs in theory\n\nExact for Gaussian statistics with independent increments. Overall "
        "size of an unadjusted one-sided 5% test repeated at equally spaced looks:\n")
    add(table(["Looks"] + [str(r["looks"]) for r in a["sequential_theory"]["repeated_unadjusted"]],
              [["Overall size"] + [pct(r["size"], 1) for r in a["sequential_theory"]["repeated_unadjusted"]]]))
    rows = []
    for d in a["sequential_theory"]["designs"]:
        for op in d["operating"]:
            rows.append([d["looks"], {"obf": "O'Brien–Fleming type", "pocock": "Pocock type"}[d["kind"]],
                         f"{d['first_bound']:.2f} / {d['middle_bound']:.2f} / {d['last_bound']:.2f}", f"{op['sharpe']:g}",
                         pct(op["fixed_power"], 0), pct(op["power"], 0), num(op["expected_years"], 1)])
    add("Alpha-spending designs over five years (one-sided 5%):\n")
    add(table(["Looks", "Spending", "z bound: first / middle / last", "Sharpe", "Fixed test at 5 y", "Sequential power",
               "Expected years"], rows))
    add("z boundary of the anytime-valid normal mixture after a number of unit-variance increments (fixed-sample "
        "critical value 1.645):\n")
    add(table(["τ²"] + [f"{t} increments" for t in (4, 13, 26, 65, 130)],
              [[f"{tau2:g}"] + [num(_one(a["sequential_theory"]["mixture_boundary"], tau2=tau2, increments=t)["z_bound"])
                                for t in (4, 13, 26, 65, 130)] for tau2 in (0.02, 0.08, 0.3)]))

    add("### A26. Power-first triage of example questions\n\nThresholds (proposals, not policy): confirmable when "
        f"power at the top of the plausible range (Sharpe {a['triage_rules']['plausible_sharpe'][1]:g}) is at "
        f"least {pct(a['triage_rules']['confirm_power'], 0)}; descriptive when it is below "
        f"{pct(a['triage_rules']['floor_power'], 0)} or there are fewer than {a['triage_rules']['min_episodes']} "
        "independent episodes; pooled otherwise.\n")
    few = a["triage_rules"]["min_episodes"]
    rows = []
    for r in a["triage_examples"]:
        if r["episodes"] is not None and r["episodes"] < few:
            rows.append([r["question"], r["class"], f"not meaningful: {r['episodes']} episodes", "—", "—"])
            continue
        years = r["years_for_confirm_power_at_top"]
        rows.append([r["question"], r["class"], pct(r["power_at_top_of_plausible_range"], 0), num(r["mde_sharpe"]),
                     "never" if isinstance(years, str) else num(years, 1)])
    add(table(["Question", "Class", "Power at Sharpe 1.0", "MDE Sharpe", "Years to 80% power at Sharpe 1.0"], rows))
    add("The between-regime spread is an input here. Estimating it from the regimes themselves costs more (A13). "
        "The class says nothing about admissibility: a rule computed from the price itself is not admitted by "
        "the I1 statistic at all, whatever its power.\n")
    return "\n".join(doc)


def _rate(c, stat, side="upper"):
    v = c["stats"].get(stat)
    return v[side] if v else None


def render_report(rep, tune=None):
    doc = []
    add = doc.append
    add("## B. Simulation tables\n\nReporting seeds only (`report.json`); every rate carries its simulation count and a "
        "95% Wilson interval. Synthetic worlds of `lab.conf01a_worlds` under random namespace 123. The statistics "
        "are instruments of this task, not the lab's inference. One-sided 5% tests.\n")
    sp = rep.get("size_power")
    if sp:
        cells = sp["cells"]
        n_sims = cells[0]["stats"]["batch"]["sims"]
        add(f"### B1. Rows are not observations: rejection rates under a true null\n\n{n_sims} simulations per cell, "
            "3 652 rows, no effect. `Overlap, naive`: h-bar outcomes observed every bar, rows treated as "
            "independent. `Windows`: non-overlapping h-bar outcomes. `Per bar`: one term per bar, terms treated "
            "as independent. `Batch`: t-test on batch means of the per-bar terms (the B1 form).\n")
        for world, label in (("garch", "Volatility clustering, heavy tails, no regimes"),
                             ("regime", "The same with hidden drift regimes of 400 bars")):
            add(f"{label} (`{world}`):\n")
            rows = []
            for rho in (0.5, 0.9, 0.98, 0.995):
                for h in (7, 28, 90):
                    c = _one(cells, world=world, effect="stable", rho=rho, beta=0.0, rows=3652, horizon=h)
                    de = C.regime_design_effect(h, rho, 400) if world == "regime" else 1.0
                    rows.append([f"{rho:g}", h, ci(_rate(c, "overlap_naive")), ci(_rate(c, "non_overlap")),
                                 ci(_rate(c, "per_bar")), ci(_rate(c, "batch")),
                                 f"{c['stats']['per_bar']['var_t']:.2f} / {de:.2f}"])
            add(table(["ρ", "Horizon", "Overlap, naive", "Windows", "Per bar", "Batch",
                       "Variance of per-bar z: measured / formula A4"], rows))

        add("### B2. Idealised against realistic worlds\n\nPower of the batch test for the same planted effect "
            "(signal-to-noise 0.06, ideal timing Sharpe 1.15) in each world, with the null rejection rate of the "
            "same test in brackets. Analytic: formula A3/A5 for independent Gaussian returns. Rows 3 652.\n")
        rows = []
        for rho in (0.9, 0.98):
            for h in (7, 28, 90):
                row = [f"{rho:g}", h, pct(C.power(0.06 * C.capture(h, rho) * math.sqrt(3652 - h - 2),
                                                  df=C.lab_batches(3652) - 1), 0)]
                for world, effect in (("iid", "stable"), ("heavy", "stable"), ("garch", "stable"), ("regime", "stable"),
                                      ("garch", "regime")):
                    c1 = _one(cells, world=world, effect=effect, rho=rho, beta=0.06, rows=3652, horizon=h)
                    c0 = _one(cells, world=world, effect=effect, rho=rho, beta=0.0, rows=3652, horizon=h)
                    row.append(f"{pct(_rate(c1, 'batch')['rate'], 0)} ({pct(_rate(c0, 'batch')['rate'], 1)})")
                rows.append(row)
        add(table(["ρ", "Horizon", "Analytic", "Independent Gaussian", "Heavy tails", "Volatility clustering",
                   "Drift regimes", "Effect in half of the regimes"], rows))

        add("### B3. Power by horizon and sample length\n\nBatch test, world `garch`, signal persistence 0.9; planted "
            "signal-to-noise 0.03 / 0.06 / 0.12 (ideal timing Sharpe 0.57 / 1.15 / 2.29).\n")
        rows = []
        for h in HORIZONS:
            row = [h]
            for n in ROWS:
                cs = [_one(cells, world="garch", effect="stable", rho=0.9, beta=b, rows=n, horizon=h) for b in (0.03, 0.06, 0.12)]
                row.append("—" if cs[0] is None else " / ".join(pct(_rate(c, "batch")["rate"], 0) for c in cs))
            rows.append(row)
        add(table(["Horizon"] + [f"{n} rows" for n in ROWS], rows))

        add("### B4. Minimum detectable effect measured by simulation\n\nBatch test, world `garch`. The effect at which "
            "the measured power curve reaches 80% (line through probit(power) over the planted effects; `>` marks "
            "an extrapolation beyond the largest planted effect). Shown as the ideal timing Sharpe of the signal "
            "and, in brackets, as the break-even drift a year of the tested rule.\n")
        for rho in (0.5, 0.9, 0.98):
            add(f"Signal persistence ρ = {rho:g}:\n")
            rows = []
            for h in HORIZONS:
                row = [h]
                for n in ROWS:
                    pts = []
                    for b in (0.02, 0.03, 0.06, 0.12):
                        c = _one(cells, world="garch", effect="stable", rho=rho, beta=b, rows=n, horizon=h)
                        if c:
                            pts.append((b, _rate(c, "batch")["rate"]))
                    mde, beyond = probit_mde(pts) if pts else (None, False)
                    if mde is None:
                        row.append("—")
                    else:
                        drift = C.break_even_drift(C.signal_gap(mde, h, rho), h)
                        row.append(f"{'>' if beyond else ''}{mde * math.sqrt(C.DAYS):.2f} ({pct(drift, 0)})")
                rows.append(row)
            add(table(["Horizon"] + [f"{n} rows" for n in ROWS], rows))

        add("### B5. Does a higher observation frequency help?\n\nThe same ten years (3 652 rows), world `garch`, planted "
            "signal-to-noise 0.06. `Per bar` uses every bar; `Windows` uses one outcome per h bars. Mean "
            "statistic (expected z) in brackets.\n")
        rows = []
        for rho in (0.5, 0.9, 0.98, 0.995):
            for h in (7, 28, 90):
                c = _one(cells, world="garch", effect="stable", rho=rho, beta=0.06, rows=3652, horizon=h)
                a_, b_ = c["stats"]["batch"], c["stats"].get("non_overlap")
                rows.append([f"{rho:g}", h, f"{pct(a_['upper']['rate'], 0)} ({a_['mean_t']:.2f})",
                             f"{pct(b_['upper']['rate'], 0)} ({b_['mean_t']:.2f})" if b_ else "—",
                             num((a_["mean_t"] / b_["mean_t"]) ** 2, 1) if b_ and b_["mean_t"] > 0 else "—",
                             num(C.tau_overlap(h, rho) and h / C.tau_overlap(h, rho), 1)])
        add(table(["ρ", "Horizon", "Every bar (batch test)", "One window per h bars", "Information ratio measured",
                   "Formula h / inflation (A2)"], rows))

    cmp_ = rep.get("comparators")
    if cmp_:
        cells = cmp_["cells"]
        n_sims = cells[0]["stats"]["b1_reference"]["sims"]
        add(f"### B6. Diagnostic comparators: frozen B1 reference and I1 `causal_block`\n\n{n_sims} simulations per cell "
            "through the lab engine on the same worlds. Neither method is treated as accepted. Null rejection / "
            "power at signal-to-noise 0.03 / power at 0.06. `I1 admitted`: a trial the method does not admit "
            "counts as a miss; the last column is the share of trials it admits.\n")
        for world in ("garch", "regime"):
            add(f"World `{world}`:\n")
            rows = []
            for rho in (0.9, 0.98):
                for n in (1065, 2500, 3652):
                    for h in (7, 28, 90):
                        cs = [_one(cells, world=world, rho=rho, beta=b, rows=n, horizon=h) for b in (0.0, 0.03, 0.06)]
                        rows.append([f"{rho:g}", n, h]
                                    + [" / ".join(pct(c["stats"][k]["upper"]["rate"], 0) for c in cs)
                                       for k in ("b1_reference", "i1_causal_block", "i1_admitted_only")]
                                    + [pct(cs[0]["i1_admitted"]["rate"], 0), num(cs[0]["i1_mean_batches"], 0)])
            add(table(["ρ", "Rows", "Horizon", "B1 reference", "I1 statistic", "I1 admitted", "Admitted share",
                       "Mean I1 batches"], rows))

    se = rep.get("search")
    if se:
        cells = se["cells"]
        worlds_n = int(max(c["worlds"] for c in cells))
        ts = se["member_true_sharpe"]
        add(f"### B7. Searching 1 000 correlated candidates, then one reserve check\n\n{worlds_n} worlds per row. 50 "
            "families of 20 sign rules (pairwise correlation 0.8 of the signals inside a family), horizon 28, 4 717 "
            "rows of which the last 22.6% are the reserve. A share of the families (the prior) is true. True member "
            f"timing Sharpe {ts['0.06']:.2f} / {ts['0.12']:.2f} / {ts['0.18']:.2f} at signal-to-noise 0.06 / 0.12 / "
            "0.18. Selection two-sided at family-wise 10% (Bonferroni on batch t; joint sign-flip max; unadjusted 5%; "
            "the single best). Reserve: one-sided 5% in the direction found.\n")
        for world in ("garch", "regime"):
            add(f"World `{world}`:\n")
            rows = []
            for prior, beta, persist in [(0.0, 0.0, 1.0)] + [(p, b, 1.0) for p in C.PRIORS for b in (0.06, 0.12, 0.18)]:
                for rule in ("bonferroni", "sign_flip_max", "unadjusted", "top1"):
                    c = next((x for x in cells if x["world"] == world and abs(x["reserve_share"] - 1065 / 4717) < 1e-9
                              and x["prior"] == prior and x["beta"] == beta and x["persistence"] == persist
                              and x["rule"] == rule), None)
                    if c is None:
                        continue
                    w, sel, tr = c["worlds"], c["selected"], c["true_selected"]
                    fa = sel - tr
                    true_sharpe = ts.get(str(beta))
                    ex = (c["est_sharpe_true_sum"] / tr / true_sharpe) if tr and true_sharpe else None
                    rows.append([pct(prior, 0), f"{beta:g}", rule, f"{tr / w:.2f} / {fa / w:.2f}",
                                 pct(tr / sel, 0) if sel else "—", pct(c["any_false"] / w, 0),
                                 pct(c["true_families_found"] / c["true_families"], 1) if c["true_families"] else "—",
                                 num(ex, 2) if ex else "—",
                                 f"{num(c['est_sharpe_false_sum'] / fa, 2) if fa else '—'}",
                                 f"{pct(c['true_replicated'] / tr, 0) if tr else '—'} / {pct(c['false_replicated'] / fa, 0) if fa else '—'}",
                                 pct(c["pooled_rejected"] / c["pooled_tested"], 0) if c["pooled_tested"] else "—"])
            add(table(["Prior", "Signal-to-noise", "Rule", "True / false selected per search", "PPV", "Searches with a false selection",
                       "True families found", "Exaggeration of true", "Apparent Sharpe of false",
                       "Replicated: true / false", "Pooled reserve test rejects"], rows))

        add("### B8. The same search with different reserve shares\n\nBonferroni selection, world `garch`, prior 5%. "
            "Probability per search that at least one true candidate is found and replicated; expected number of "
            "false candidates found and replicated; share of true families found.\n")
        rows = []
        for beta in (0.12, 0.18):
            for share in sorted({c["reserve_share"] for c in cells}):
                c = next(x for x in cells if x["world"] == "garch" and x["reserve_share"] == share and x["prior"] == 0.05
                         and x["beta"] == beta and x["persistence"] == 1.0 and x["rule"] == "bonferroni")
                w = c["worlds"]
                rows.append([f"{beta:g}", pct(share, 1), pct(c["true_families_found"] / c["true_families"], 1),
                             ci(_wilson(c["any_true_found_and_replicated"], w)), f"{c['false_found_and_replicated'] / w:.3f}",
                             pct(c["true_replicated"] / c["true_selected"], 0) if c["true_selected"] else "—"])
        add(table(["Signal-to-noise", "Reserve share", "True families found", "Searches with a true candidate found and replicated",
                   "False found and replicated per search", "True selected that replicate"], rows))

        add("### B9. An effect that ended at the boundary\n\nPrior 5%, the effect is present in exploration and absent in "
            "the reserve (proposed split, Bonferroni selection).\n")
        rows = []
        for world in ("garch", "regime"):
            for beta in (0.12, 0.18):
                for persist in (1.0, 0.0):
                    c = next(x for x in cells if x["world"] == world and abs(x["reserve_share"] - 1065 / 4717) < 1e-9
                             and x["prior"] == 0.05 and x["beta"] == beta and x["persistence"] == persist
                             and x["rule"] == "bonferroni")
                    tr = c["true_selected"]
                    rows.append([world, f"{beta:g}", "persists" if persist else "ended", int(tr),
                                 ci(_wilson(c["true_replicated"], tr)) if tr else "—"])
        add(table(["World", "Signal-to-noise", "Effect in the reserve", "True candidates selected", "Replicated"], rows))

    sq = rep.get("sequential")
    if sq:
        cells = sq["cells"]
        add("### B10. Sequential designs under optional stopping\n\nA frozen sign rule (horizon 28) followed for five "
            "years with a look every 91 bars; settings chosen on tuning seeds (`tuning.json`) and frozen before "
            f"this run. {sq['sims_null']} null and {sq['sims_alt']} alternative simulations per cell. Nominal level "
            "5%. Rejection at any look under a true null:\n")
        designs = []
        for c in cells:
            if c["design"] not in designs:
                designs.append(c["design"])
        nulls = []
        for c in cells:
            key = (c["world"], c["rho"])
            if c["sharpe"] == 0.0 and key not in nulls:
                nulls.append(key)
        add(table(["Design (family/batch bars/setting)"] + [f"{w}, ρ = {r:g}" for w, r in nulls],
                  [[d] + [ci(_one(cells, design=d, world=w, rho=r, sharpe=0.0)) for w, r in nulls] for d in designs]))
        add("Power and mean time to a decision (years; five when no rejection):\n")
        alts = []
        for c in cells:
            key = (c["world"], c["effect"], c["sharpe"])
            if c["sharpe"] > 0 and key not in alts:
                alts.append(key)
        add(table(["Design"] + [f"{w}/{e}, Sharpe {x:g}" for w, e, x in alts],
                  [[d] + [f"{pct(c['rate'], 0)}, {c['mean_stop_years']:.1f} y"
                          for w, e, x in alts for c in [_one(cells, design=d, world=w, effect=e, sharpe=x)]]
                   for d in designs]))
    if tune:
        add("### B11. Tuning record of the sequential designs\n\nTuning seeds only (`tuning.json`). The predeclared rule "
            "picks, per family, the setting with the highest mean power among those within two standard errors "
            "of the nominal level in every null world; if none qualifies, the one with the smallest worst null "
            "rate.\n")
        rows = []
        for fam, sel in tune["selected"].items():
            held = sum(1 for c in sel["candidates"] if c["worst_null_rate"] <= sel["limit"])
            rows.append([fam, "/".join(str(x) for x in sel["design"]), pct(sel["worst_null_rate"], 1),
                         pct(sel["mean_power"], 0), "yes" if sel["held_level"] else "**no**",
                         f"{held} of {len(sel['candidates'])}"])
        add(table(["Family", "Selected setting", "Worst null rate (tuning)", "Mean power (tuning)", "Held its level",
                   "Candidates that held"], rows))

    rk = rep.get("risk")
    if rk:
        cells = rk["cells"]
        n_sims = cells[0]["stats"]["log_variance"]["sims"]
        add(f"### B12. A risk-state target by horizon and sample length\n\n{n_sims} simulations per cell. Two-state "
            "volatility world (mean state length 60 bars, Student-t(5) shocks, no return predictability). The "
            "signal reports the state of the decision bar; non-overlapping h-bar windows; one-sided 5% test that "
            "the log realised variance of the window is higher after a high-volatility signal. Rejection rates "
            "for a volatility ratio of 1 (null) / 1.25 / 1.5 / 2.\n")
        for acc in (1.0, 0.75):
            add(f"Signal accuracy {pct(acc, 0)}:\n")
            rows = []
            for h in (1, 7, 28, 90):
                row = [h]
                for n in (180, 365, 730, 1825, 3652):
                    cs = [_one(cells, vol_ratio=r, accuracy=acc, rows=n, horizon=h) for r in (1.0, 1.25, 1.5, 2.0)]
                    row.append("—" if cs[0] is None else " / ".join(pct(_rate(c, "log_variance")["rate"], 0) for c in cs))
                rows.append(row)
            add(table(["Horizon"] + [f"{n} days" for n in (180, 365, 730, 1825, 3652)], rows))
        add("The same with a binary target (the log price falls by one h-bar standard deviation inside the window), "
            "signal accuracy 100%:\n")
        rows = []
        for h in (1, 7, 28, 90):
            row = [h]
            for n in (180, 365, 730, 1825, 3652):
                cs = [_one(cells, vol_ratio=r, accuracy=1.0, rows=n, horizon=h) for r in (1.0, 1.25, 1.5, 2.0)]
                row.append("—" if cs[0] is None else " / ".join(pct(_rate(c, "decline_event")["rate"], 0) for c in cs))
            rows.append(row)
        add(table(["Horizon"] + [f"{n} days" for n in (180, 365, 730, 1825, 3652)], rows))
    return "\n".join(doc)


def _wilson(k, n):
    from .conf01a_sim import rate
    return rate(k, n)


def render(folder):
    folder = Path(folder)
    load = lambda name: json.loads((folder / name).read_text(encoding="utf-8")) if (folder / name).exists() else None
    a, rep, tune = load("analytic.json"), load("report.json"), load("tuning.json")
    head = ["# CONF-01A tables\n",
            "Generated by `python -m lab.conf01a_tables --render docs/lab/results/conf01a`. Do not edit by hand.\n",
            "Synthetic and analytical results only. Nothing here is an estimate of a market relationship, and no "
            "number authorises a confirmation, a reserve query or a zone allocation.\n"]
    if a:
        head.append(f"- `analytic.json`: code hash `{a['code_sha256'][:16]}…`")
    if tune:
        head.append(f"- `tuning.json`: tuning seeds {tune['sequential']['seeds']['null']['first']}–"
                    f"{tune['sequential']['seeds']['null']['last']}, code hash `{tune['code_sha256'][:16]}…`")
    if rep:
        head.append(f"- `report.json`: reporting seeds, code hash `{rep['code_sha256'][:16]}…`")
    parts = ["\n".join(head) + "\n"]
    if a:
        parts.append(render_analytic(a))
    if rep:
        parts.append(render_report(rep, tune))
    return "\n".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--analytic", help="write the analytical tables to this JSON file")
    ap.add_argument("--render", help="folder with analytic.json, tuning.json and report.json")
    ap.add_argument("--out", help="markdown file for --render")
    ap.add_argument("--compact", help="rewrite this JSON result file without indentation; content unchanged")
    a = ap.parse_args(argv)
    if a.compact:
        path = Path(a.compact)
        data = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(data, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
        print(f"compacted {path}")
    if a.analytic:
        path = Path(a.analytic)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(analytic(), indent=1, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        print(f"wrote {path}")
    if a.render:
        text = render(a.render)
        if a.out:
            Path(a.out).write_text(text, encoding="utf-8")
            print(f"wrote {a.out}")
        else:
            print(text)


if __name__ == "__main__":
    main()
