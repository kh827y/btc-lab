"""Power, effective information and confirmation economics: the analytical part of CONF-01A.

Everything in this module is a formula or a numerical integral. Each function states the
assumptions under which it holds; none of them is a validated estimate for dependent financial
data, and none uses market data. The simulations that test these formulas against dependent,
heavy-tailed and regime-changing synthetic worlds are in `lab.conf01a_sim`; the written
analysis is docs/lab/results/conf01a/REPORT.md.

Units. Time is in daily bars and years of 365 bars (Bitcoin trades every day). An effect is
expressed as the annualised Sharpe ratio of the timing part of a rule, i.e. of the centred
position times the return, which is the lab's primary quantity (timing covariance against
matched exposure). Under independent returns the expected z-statistic of an efficient test of
such a rule is `sharpe * sqrt(years)`; this identity is the root of every table here.

This is preparatory work for CONF-01. It defines no confirmation engine, no policy and no zone
allocation, and it treats neither the frozen B1 reference nor the I1 statistic as accepted.
"""
import datetime as dt
import math

import numpy as np
from scipy import optimize, stats

DAYS = 365.0
DAILY_VOL = 0.03                    # planning assumption shared with lab.worlds; not an estimate
ALPHA, POWER = 0.05, 0.80
HORIZONS = (7, 14, 28, 56, 90)
EXTRA_HORIZONS = (1, 180)           # 1: the high-frequency limit; 180: the upper end of "months"
PRIORS = (0.01, 0.05, 0.20)         # share of true candidates, PLAN-01 CONF-01 criterion (d)
_PHI0 = 1.0 / math.sqrt(2.0 * math.pi)


# -- power of one test ------------------------------------------------------------------------------
def zq(p):
    """Upper-tail standard normal quantile."""
    return float(stats.norm.isf(p))


def power(ncp, alpha=ALPHA, df=None, crit=None):
    """One-sided power of a z-test (df None) or of a t-test with `df` degrees of freedom.

    Assumes a Gaussian statistic with unit variance (z) or an independent chi-square variance
    estimate (t). `crit` overrides the critical value of the z-test.
    """
    if df is None:
        return float(stats.norm.sf((zq(alpha) if crit is None else crit) - ncp))
    return float(stats.nct.sf(stats.t.isf(alpha, df), df, ncp))


def ncp_needed(alpha=ALPHA, target=POWER, df=None, crit=None):
    """Expected z-statistic at which a one-sided test reaches `target` power."""
    if df is None:
        return (zq(alpha) if crit is None else crit) + zq(1.0 - target)
    return float(optimize.brentq(lambda x: power(x, alpha, df) - target, 0.0, 60.0))


def lab_batches(n_rows):
    """Number of batches of the lab's batch rule (lab.evaluate.batches with no purge gap)."""
    return int(min(40, max(4, n_rows // 40)))


def sharpe_ncp(sharpe, years, design_effect=1.0):
    """Expected z of an efficient test: Sharpe * sqrt(years / design effect) (Lo, 2002)."""
    return sharpe * math.sqrt(years / design_effect)


def sharpe_mde(years, alpha=ALPHA, target=POWER, df=None, design_effect=1.0, crit=None):
    """Smallest annualised timing Sharpe detected with `target` power in `years` of data."""
    return ncp_needed(alpha, target, df, crit) * math.sqrt(design_effect / years)


def years_needed(sharpe, alpha=ALPHA, target=POWER, df=None, design_effect=1.0, crit=None):
    """Years of data for `target` power at a given timing Sharpe."""
    return design_effect * (ncp_needed(alpha, target, df, crit) / sharpe) ** 2


# -- effective sample size ----------------------------------------------------------------------------
def tau_overlap(h, rho):
    """Variance inflation of the sample covariance of an AR(1) signal with overlapping h-bar sums.

    1 + 2 * sum_{k=1}^{h-1} (1 - k/h) * rho**k (Bartlett, 1946): the signal has autocorrelation
    rho**k, the overlapping sums of independent returns have autocorrelation 1 - k/h. Equals 1
    for a signal that is new every bar and tends to h for a constant one.
    """
    k = np.arange(1, h)
    return float(1.0 + 2.0 * np.sum((1.0 - k / h) * rho ** k))


def ess_overlap(n, h, rho):
    """Effective number of independent products among n overlapping h-bar observations."""
    return n / tau_overlap(h, rho)


def tau_ar1(rho_a, rho_b):
    """Bartlett's inflation for the product of two independent AR(1) series."""
    return (1.0 + rho_a * rho_b) / (1.0 - rho_a * rho_b)


def regime_phi(length):
    """Lag-one autocorrelation of a symmetric two-state chain that switches with probability 1/length."""
    return 1.0 - 2.0 / length


def position_acf(rho, k, position="binary"):
    """Autocovariance at lag k of the centred position: sign rule (s > 0) or the signal itself."""
    r = np.asarray(rho, dtype=float) ** np.abs(k)
    return 0.25 * (2.0 / math.pi) * np.arcsin(r) if position == "binary" else r


def tranche_moments(h, rho, position="binary"):
    """(covariance with the predicted return per unit slope, variance) of the per-bar weight.

    The weight of a bar is the sum of the centred positions of the h decisions held over it.
    The signal is Gaussian AR(1) and moves only the first bar a decision earns, so a decision
    made j bars earlier still carries a share rho**(j-1) of the information.
    """
    g = _PHI0 if position == "binary" else 1.0
    cov = g * (h if rho == 1.0 else (1.0 - rho ** h) / (1.0 - rho))
    k = np.arange(1, h)
    var = h * position_acf(rho, 0, position) + 2.0 * np.sum((h - k) * position_acf(rho, k, position))
    return float(cov), float(var)


def capture(h, rho, position="binary"):
    """Share of the ideal timing Sharpe that a rule held for h bars captures.

    The ideal rule holds a position proportional to the signal for one bar; its expected
    z-statistic is beta * sqrt(n) for a daily signal-to-noise beta. A sign rule captures
    sqrt(2/pi) = 0.80 of it at h = 1; holding longer dilutes a short-lived signal.
    """
    cov, var = tranche_moments(h, rho, position)
    return cov / math.sqrt(var)


def weight_acf(h, rho, position="binary", lags=4000):
    """Autocorrelation of the tranche weight at lags 0..lags."""
    k = np.arange(-(h - 1), lags + h)
    g = position_acf(rho, k, position)
    kern = h - np.abs(np.arange(-(h - 1), h))
    acov = np.convolve(g, kern, mode="valid")[:lags + 1]
    return acov / acov[0]


def regime_design_effect(h, rho, length, stress=0.01, position="binary"):
    """Variance inflation of the per-bar timing statistic under hidden drift regimes.

    Expected returns move by +-d between regimes of mean `length` bars, `stress` = (d / daily
    volatility)^2, independently of the signal. Then Var(sum w r) = n sigma^2 E[w^2] * (1 +
    stress * tau), tau = sum over lags of (weight autocorrelation) * (regime autocorrelation).
    A test that treats the terms as independent understates its variance by this factor.
    """
    a = weight_acf(h, rho, position, lags=int(max(4000, 12 * length)))
    phi = regime_phi(length) ** np.arange(len(a))
    return float(1.0 + stress * (1.0 + 2.0 * np.sum(a[1:] * phi[1:])))


def naive_size(design_effect, alpha=ALPHA):
    """Actual one-sided size of a nominal-alpha z-test whose variance is understated by the factor."""
    return float(stats.norm.sf(zq(alpha) / math.sqrt(design_effect)))


def ess_variance(n, kurtosis=3.0):
    """Gaussian-equivalent sample size of a variance estimate from n independent returns.

    Var(log s^2) = (kurtosis - 1) / n, so heavy tails cost a factor 2 / (kurtosis - 1).
    Infinite when the fourth moment does not exist; then no such factor applies.
    """
    return 2.0 * n / (kurtosis - 1.0)


def variance_ratio_ncp(vol_ratio, n, on_frac=0.5, kurtosis=3.0):
    """Expected z of a test that volatility differs by `vol_ratio` between two exogenous states."""
    return 2.0 * math.log(vol_ratio) * math.sqrt(n * on_frac * (1.0 - on_frac) / (kurtosis - 1.0))


def drift_se(years, vol=DAILY_VOL):
    """Standard error of an annualised log drift: annual volatility / sqrt(years) (Merton, 1980).

    It depends on the calendar span only: sampling the same span more often does not reduce it.
    """
    return vol * math.sqrt(DAYS) / math.sqrt(years)


def retained_decisions(missing, h, cluster=1.0):
    """Share of h-bar decisions that hold no missing bar.

    `missing` is the share of bars without a return; gaps arrive independently in runs of mean
    length `cluster`. A decision is lost when any gap overlaps its h held bars.
    """
    return float(math.exp(-(missing / cluster) * (h + cluster - 1.0)) if cluster > 1.0
                 else (1.0 - missing) ** h)


def regime_se(years, regimes, tau):
    """Standard error of the mean timing Sharpe across exchangeable regimes.

    Each regime has its own true Sharpe with between-regime standard deviation `tau`
    (random effects; DerSimonian and Laird, 1986). The second term does not shrink with more
    rows inside the same regimes.
    """
    return math.sqrt(1.0 / years + tau * tau / regimes)


def binomial_min_episodes(alpha=ALPHA, base=0.5):
    """Fewest episodes for which a perfect record is significant against a base rate."""
    return int(math.ceil(math.log(alpha) / math.log(base)))


def episode_mde(episodes, h, alpha=ALPHA, target=POWER, vol=DAILY_VOL):
    """Smallest mean excess h-bar log return detectable from `episodes` independent episodes (t-test)."""
    return ncp_needed(alpha, target, df=episodes - 1) * vol * math.sqrt(h) / math.sqrt(episodes)


# -- multiplicity -------------------------------------------------------------------------------------
_GH_X, _GH_W = np.polynomial.hermite_e.hermegauss(120)
_GH_W = _GH_W / math.sqrt(2.0 * math.pi)


def max_cdf(c, K, r=0.0):
    """P(max of K equicorrelated standard normal statistics <= c), correlation r >= 0."""
    if r <= 0.0:
        return float(np.exp(K * stats.norm.logcdf(c)))
    if r >= 1.0:
        return float(stats.norm.cdf(c))
    inner = stats.norm.logcdf((c - math.sqrt(r) * _GH_X) / math.sqrt(1.0 - r))
    return float(np.sum(_GH_W * np.exp(K * inner)))


def max_critical(K, fwer=0.10, r=0.0):
    """Critical value of the maximum of K one-sided z-statistics at family-wise level `fwer`."""
    if K == 1:
        return zq(fwer)
    return float(optimize.brentq(lambda c: max_cdf(c, K, r) - (1.0 - fwer), -2.0, 12.0))


def m_eff(K, r, fwer=0.10):
    """Number of independent tests with the same max-statistic critical value as K correlated ones."""
    c = max_critical(K, fwer, r)
    return float(math.log(1.0 - fwer) / stats.norm.logcdf(c))


def expected_max(K, r=0.0):
    """Expected maximum of K equicorrelated standard normal statistics under the global null."""
    x = np.linspace(-8.0, 10.0, 36001)
    cdf = np.exp(K * stats.norm.logcdf(x))
    pos, neg = x >= 0.0, x <= 0.0
    # E[M] = integral of (1 - F) over x > 0 minus integral of F over x < 0; the common factor
    # of equicorrelated statistics has mean zero and the rest scales by sqrt(1 - r).
    indep = float(np.trapezoid(1.0 - cdf[pos], x[pos]) - np.trapezoid(cdf[neg], x[neg]))
    return math.sqrt(1.0 - r) * indep


def uncounted_fwer(fwer, declared, multiple):
    """Family-wise error when `multiple` times more configurations were tried than were declared."""
    return 1.0 - (1.0 - fwer / declared) ** (multiple * declared)


# -- discovery economics ------------------------------------------------------------------------------
def ppv(prior, pw, alpha):
    """Share of true hypotheses among the rejected ones (Wacholder et al., 2004; Ioannidis, 2005)."""
    hit, false = prior * pw, (1.0 - prior) * alpha
    return hit / (hit + false) if hit + false > 0 else float("nan")


def selected_mean(ncp, crit):
    """Mean of a N(ncp, 1) statistic given that it exceeded `crit` (truncated normal)."""
    a = crit - ncp
    return ncp + float(np.exp(stats.norm.logpdf(a) - stats.norm.logsf(a)))


def exaggeration(ncp, crit):
    """Expected in-sample estimate of a selected true effect, as a multiple of the truth (Type M)."""
    return selected_mean(ncp, crit) / ncp


def shrinkage(tau, years):
    """Posterior-mean factor for an observed Sharpe when true Sharpes are N(0, tau^2)."""
    return tau * tau / (tau * tau + 1.0 / years)


def discovery(K, prior, sharpe, years, fwer=0.10, r=0.0, alpha=None, design_effect=1.0):
    """Expected outcome of testing K hypotheses on one history.

    A share `prior` of the K hypotheses has timing Sharpe `sharpe`, the rest zero. Selection is
    by a max-statistic at family-wise level `fwer` (equicorrelation r between statistics), or by
    an unadjusted per-test level `alpha` when given. Statistics are Gaussian with unit variance.
    Expectations are exact under any dependence; `p_any_false` assumes the stated correlation.
    """
    crit = zq(alpha) if alpha is not None else max_critical(K, fwer, r)
    per_test = float(stats.norm.sf(crit))
    ncp = sharpe_ncp(sharpe, years, design_effect)
    pw = power(ncp, crit=crit)
    true, false = prior * K * pw, (1.0 - prior) * K * per_test
    return {"K": K, "prior": prior, "sharpe": sharpe, "years": years, "crit": crit, "per_test_alpha": per_test,
            "ncp": ncp, "power": pw, "expected_true": true, "expected_false": false,
            "ppv": true / (true + false) if true + false > 0 else float("nan"),
            "apparent_sharpe_true": selected_mean(ncp, crit) / math.sqrt(years) if sharpe > 0 else float("nan"),
            "apparent_sharpe_false": selected_mean(0.0, crit) / math.sqrt(years),
            "exaggeration": exaggeration(ncp, crit) if sharpe > 0 else float("nan")}


def replication(prior, sharpe, years_explore, years_reserve, K, fwer=0.10, alpha_reserve=0.05, r=0.0,
                persistence=1.0, bias_z=0.0):
    """Discovery on one period followed by one check on a later, independent period.

    `persistence` is the share of the effect that survives into the reserve; `bias_z` shifts
    the reserve statistic of every candidate by a common amount (a defect shared by both
    periods, such as a point-in-time error or the centring bias of a price-derived rule).
    """
    d = discovery(K, prior, sharpe, years_explore, fwer, r)
    ncp_r = persistence * sharpe * math.sqrt(years_reserve)
    pw_r = power(ncp_r + bias_z, alpha_reserve)
    false_r = power(bias_z, alpha_reserve)
    after = d["ppv"] * pw_r / (d["ppv"] * pw_r + (1.0 - d["ppv"]) * false_r)
    naive = power(d["apparent_sharpe_true"] * math.sqrt(years_reserve), alpha_reserve)
    return {**d, "reserve_ncp": ncp_r, "reserve_power_true": pw_r, "reserve_false_rate": false_r,
            "p_replicate": d["ppv"] * pw_r + (1.0 - d["ppv"]) * false_r, "ppv_after": after,
            "reserve_power_if_estimate_believed": naive, "p_true_found_and_replicated": d["power"] * pw_r,
            "likelihood_ratio_reserve": pw_r / false_r}


def ladder(prior, stages):
    """Positive predictive value after each stage of evidence.

    `stages` is a list of (name, P(pass | true), P(pass | false)). Stages are assumed
    conditionally independent given the truth, which holds only for non-overlapping data and
    no shared defect.
    """
    out, odds = [], prior / (1.0 - prior)
    for name, pt, pf in stages:
        lr = pt / pf if pf > 0 else float("inf")
        odds *= lr
        out.append({"stage": name, "p_pass_true": pt, "p_pass_false": pf, "likelihood_ratio": lr,
                    "ppv": odds / (1.0 + odds)})
    return out


def prevalence(K, prior, mode="fixed", K0=100, gamma=0.5):
    """Share of true hypotheses among K under three explicit assumptions.

    fixed    the share stays at `prior` however many hypotheses are generated.
    count    the first K0 hypotheses contain all the true ones: prior * K0 / K beyond K0.
    decay    the share falls as (K / K0) ** -gamma beyond K0.
    """
    if mode == "fixed" or K <= K0:
        return prior
    return prior * K0 / K if mode == "count" else prior * (K / K0) ** -gamma


# -- reserve allocation -------------------------------------------------------------------------------
def split(sharpe, years_total, reserve_share, K, fwer=0.10, alpha_reserve=0.05, r=0.0, prior=0.05):
    """Outcome of giving a share of one history to an independent reserve check."""
    te, tr = years_total * (1.0 - reserve_share), years_total * reserve_share
    if tr <= 0.0:
        d = discovery(K, prior, sharpe, te, fwer, r)
        return {**d, "reserve_share": 0.0, "p_true_found_and_replicated": float("nan"), "ppv_after": d["ppv"],
                "reserve_power_true": float("nan")}
    return {**replication(prior, sharpe, te, tr, K, fwer, alpha_reserve, r), "reserve_share": reserve_share}


def best_split(sharpe, years_total, K, fwer=0.10, alpha_reserve=0.05, r=0.0, prior=0.05):
    """Reserve share that maximises P(a true candidate is found and then replicated)."""
    res = optimize.minimize_scalar(
        lambda f: -split(sharpe, years_total, f, K, fwer, alpha_reserve, r, prior)["p_true_found_and_replicated"],
        bounds=(0.02, 0.98), method="bounded")
    return float(res.x), float(-res.fun)


def pooled_ncp(theta, sharpe, years, m, rbar=0.0):
    """Expected z of an equal-weight composite of m frozen candidates on fresh data.

    A share `theta` of the candidates has timing Sharpe `sharpe`, the rest zero, and their
    timing series correlate by `rbar` on average. The composite gains over one true candidate
    only when theta * sqrt(m / (1 + (m - 1) * rbar)) exceeds 1.
    """
    return theta * sharpe * math.sqrt(years) * math.sqrt(m / (1.0 + (m - 1.0) * rbar))


def pooled_versus_single(theta, sharpe, years, m, rbar=0.0, alpha=ALPHA):
    """One pooled test against m single tests at the same total level (Bonferroni).

    Single tests are treated as independent when computing the chance that at least one true
    candidate is confirmed; the expected number of false confirmations needs no assumption.
    """
    true = theta * m
    single = power(sharpe * math.sqrt(years), alpha / m)
    return {"m": m, "theta": theta, "rbar": rbar, "pooled_ncp": pooled_ncp(theta, sharpe, years, m, rbar),
            "pooled_power": power(pooled_ncp(theta, sharpe, years, m, rbar), alpha),
            "single_power_each": single, "p_any_true_confirmed": 1.0 - (1.0 - single) ** true,
            "expected_true_confirmed": true * single, "expected_false_confirmed": (m - true) * alpha / m,
            "one_unadjusted_single_power": power(sharpe * math.sqrt(years), alpha)}


def count_test(theta, sharpe, years, m, alpha_each=0.05, alpha_global=0.05):
    """Power of the replication-count test: are more of m candidates replicated than chance?

    Each candidate gets one check at `alpha_each`; the global null (no candidate is true) is
    rejected when the number replicated exceeds the binomial critical count. Independence of
    the m checks is assumed; correlated candidates make the count over-dispersed.
    """
    crit = int(stats.binom.isf(alpha_global, m, alpha_each)) + 1
    k = int(round(theta * m))
    pw = power(sharpe * math.sqrt(years), alpha_each)
    pmf = np.convolve(stats.binom.pmf(np.arange(k + 1), k, pw),
                      stats.binom.pmf(np.arange(m - k + 1), m - k, alpha_each))
    return {"m": m, "true": k, "critical_count": crit, "size": float(stats.binom.sf(crit - 1, m, alpha_each)),
            "power": float(pmf[crit:].sum()), "expected_replicated": k * pw + (m - k) * alpha_each}


def budget(queries, alpha_each=0.05, fwer=None):
    """What a budget of reserve queries costs when every queried candidate is false.

    With `fwer` given, the per-query level that keeps the chance of any false replication at
    `fwer` over the whole budget (Bonferroni) replaces `alpha_each`.
    """
    a = fwer / queries if fwer is not None else alpha_each
    return {"queries": queries, "alpha_each": a, "expected_false": queries * a,
            "p_any_false": 1.0 - (1.0 - a) ** queries, "critical_z": zq(a),
            "bits_ternary": queries * math.log2(3.0), "best_of_budget_z": expected_max(queries)}


# Start of the documented coverage of each data domain (DATA.md at ae7d4a4). Coverage is not
# research eligibility, and these dates say nothing about outcomes.
DOMAINS = (
    ("spot price, daily (Bitstamp BTC/USD)", dt.date(2014, 1, 1)),
    ("valuation, MVRV", dt.date(2014, 1, 1)),
    ("spot flow, minute bars (Binance)", dt.date(2017, 8, 17)),
    ("perpetual funding", dt.date(2020, 1, 1)),
    ("derivatives hourly panel, open interest", dt.date(2020, 9, 1)),
    ("implied volatility (DVOL)", dt.date(2021, 4, 1)),
    ("CME positioning (COT)", dt.date(2022, 1, 4)),
    ("on-chain cohorts (Bitview)", dt.date(2022, 11, 1)),
    ("spot ETF flows", dt.date(2024, 1, 11)),
)
BOUNDARY = dt.date(2024, 1, 1)      # explore_end of the proposed first configuration (EVIDENCE_PROTECTION §3)
ACTIVATION = dt.date(2026, 12, 1)   # planning assumption for reserve_end; the owner has not set it


def domain_rows(start, boundary=BOUNDARY, activation=ACTIVATION):
    """(exploration bars, reserve bars) of a domain under a boundary and an activation date."""
    explore = max(0, (boundary - start).days)
    reserve = max(0, (activation - max(start, boundary)).days)
    return explore, reserve


# -- sequential designs -------------------------------------------------------------------------------
def spending(kind, t, alpha=ALPHA):
    """Cumulative one-sided level spent at information fraction t (Lan and DeMets, 1983)."""
    t = np.clip(np.asarray(t, dtype=float), 0.0, 1.0)
    if kind == "obf":
        with np.errstate(divide="ignore"):
            return 2.0 * stats.norm.sf(zq(alpha / 2.0) / np.sqrt(t))
    if kind == "pocock":
        return alpha * np.log(1.0 + (math.e - 1.0) * t)
    if kind == "linear":
        return alpha * t
    raise ValueError(kind)


def _gs(bounds, info, drift=0.0, solve=None, points=1501):
    """Exit probabilities of a Brownian motion with drift observed at `info`.

    The process S has independent Gaussian increments, S_k ~ N(drift * info_k, info_k), and
    stops when S_k / sqrt(info_k) >= bounds[k]. With `solve` (cumulative levels to spend) each
    bound is found so that the exit probability under `drift` matches the increment spent.
    Numerical integration of the sub-density of the paths that have not stopped
    (Armitage, McPherson and Rowe, 1969).
    """
    info = np.asarray(info, dtype=float)
    low = -9.0 * math.sqrt(info[-1]) + min(0.0, drift * info[-1])
    out, bounds = [], list(bounds) if solve is None else []
    u = g = None
    for k, ik in enumerate(info):
        di = ik - (info[k - 1] if k else 0.0)
        sd = math.sqrt(di)

        def exit_prob(b):
            c = b * math.sqrt(ik)
            if k == 0:
                return float(stats.norm.sf((c - drift * di) / sd))
            return float(np.trapezoid(g * stats.norm.sf((c - u - drift * di) / sd), u))

        if solve is not None:
            spend = solve[k] - (solve[k - 1] if k else 0.0)
            b = 12.0 if spend <= 1e-14 or exit_prob(12.0) >= spend else optimize.brentq(
                lambda x: exit_prob(x) - spend, -6.0, 12.0, xtol=1e-10)
            bounds.append(float(b))
        b = bounds[k]
        out.append(exit_prob(b))
        s = np.linspace(low, b * math.sqrt(ik), points)
        if k == 0:
            g_new = stats.norm.pdf((s - drift * di) / sd) / sd
        else:
            kern = stats.norm.pdf((s[:, None] - u[None, :] - drift * di) / sd) / sd
            g_new = np.trapezoid(kern * g[None, :], u, axis=1)
        u, g = s, g_new
    return np.array(bounds), np.array(out)


def gs_bounds(info, alpha=ALPHA, kind="obf"):
    """One-sided efficacy boundaries (z scale) of an alpha-spending design at `info` fractions."""
    info = np.asarray(info, dtype=float)
    return _gs(None, info / info[-1], 0.0, spending(kind, info / info[-1], alpha))[0]


def gs_operating(bounds, info, ncp):
    """Operating characteristics for an expected final z-statistic `ncp`.

    Returns the power, the exit probability at each look and the expected share of the maximum
    information used. Exact for Gaussian statistics with independent increments.
    """
    t = np.asarray(info, dtype=float) / info[-1]
    exits = _gs(bounds, t, ncp)[1]
    stay = 1.0 - exits.sum()
    return {"power": float(exits.sum()), "exit": exits.tolist(),
            "expected_information": float(np.sum(exits * t) + stay * t[-1])}


def repeated_size(looks, alpha=ALPHA):
    """Overall size of testing at an unadjusted one-sided `alpha` at each of `looks` equal looks."""
    t = np.arange(1, looks + 1) / looks
    return float(_gs([zq(alpha)] * looks, t, 0.0)[1].sum())


def mixture_log_e(s, t, tau2):
    """Log of the one-sided normal-mixture e-value for a sum `s` of `t` unit-variance increments.

    E = 2 (1 + tau2 t)^(-1/2) exp(tau2 s^2 / (2 (1 + tau2 t))) Phi(s sqrt(tau2 / (1 + tau2 t))):
    the likelihood ratio of N(theta, 1) against N(0, 1) increments averaged over a half-normal
    prior on theta > 0 with scale sqrt(tau2) (Robbins, 1970). Under independent N(0, 1)
    increments it is a nonnegative martingale started at 1, so by Ville's inequality
    P(it ever reaches 1 / alpha) <= alpha at any stopping time.
    """
    a = 1.0 + tau2 * np.asarray(t, dtype=float)
    s = np.asarray(s, dtype=float)
    return math.log(2.0) - 0.5 * np.log(a) + tau2 * s * s / (2.0 * a) + stats.norm.logcdf(s * np.sqrt(tau2 / a))


def mixture_bound(t, alpha=ALPHA, tau2=1.0):
    """z-scale boundary of the mixture test after t increments: the sum s at which E = 1 / alpha."""
    t = float(t)
    f = lambda z: float(mixture_log_e(z * math.sqrt(t), t, tau2)) + math.log(alpha)
    return float(optimize.brentq(f, 0.0, 40.0))


# -- economic translation -----------------------------------------------------------------------------
def state_gap(sharpe, h, on_frac=0.5, vol=DAILY_VOL):
    """On-minus-off difference in expected h-bar log return of a state rule with a given timing Sharpe.

    The rule is on a share `on_frac` of the time and the state outlasts the holding period;
    the daily expected-return gap g then gives a daily timing Sharpe g * sqrt(on_frac *
    (1 - on_frac)) / vol. A state that changes inside the holding period has a smaller gap at
    the same Sharpe, so this is the largest gap consistent with that Sharpe.
    """
    return sharpe / math.sqrt(DAYS) * vol / math.sqrt(on_frac * (1.0 - on_frac)) * h


def signal_gap(beta, h, rho, vol=DAILY_VOL):
    """On-minus-off difference in expected h-bar return for the sign rule on an AR(1) signal."""
    return beta * vol * 2.0 * math.sqrt(2.0 / math.pi) * (h if rho == 1.0 else (1.0 - rho ** h) / (1.0 - rho))


def skill(gap, on_frac=0.5):
    """Timing covariance per decision: on_frac * (1 - on_frac) * gap (DEC-01 'skill')."""
    return on_frac * (1.0 - on_frac) * gap


def break_even_drift(gap, h, on_frac=0.5):
    """Annual log drift at which 'buy now when on, wait h bars when off' equals buying at once.

    Waiting when off gains on_frac * gap - drift * h per deferred purchase in expectation
    (DEC-01: value = skill - drift cost). Above this drift the rule loses to buying at once
    even though its skill is real.
    """
    return on_frac * gap * DAYS / h


def entry_improvement(gap, h, on_frac=0.5, drift=0.0):
    """Expected log-price improvement of a purchase deferred by h bars when the rule is off."""
    return on_frac * gap - drift * h / DAYS


def drawdown_probability(depth, h, vol=DAILY_VOL):
    """P(the log price falls by `depth` at some point within h bars): driftless Gaussian walk.

    Reflection principle, continuous monitoring: 2 * Phi(-depth / (vol * sqrt(h))). It ignores
    drift, heavy tails and volatility clustering and is used only as a base rate for the
    minimum detectable difference in probability.
    """
    return 2.0 * float(stats.norm.sf(depth / (vol * math.sqrt(h))))


def proportion_mde(windows, on_frac, base, alpha=ALPHA, target=POWER, design_effect=1.0):
    """Smallest increase in an event probability between flagged and unflagged windows.

    Two-sample z-test on independent non-overlapping windows; `base` is the probability in
    unflagged windows. Returns nan when even probability 1 is not detectable.
    """
    n1, n0 = windows * on_frac / design_effect, windows * (1.0 - on_frac) / design_effect

    def pw(p1):
        pbar = (n1 * p1 + n0 * base) / (n1 + n0)
        se0 = math.sqrt(pbar * (1.0 - pbar) * (1.0 / n1 + 1.0 / n0))
        se1 = math.sqrt(p1 * (1.0 - p1) / n1 + base * (1.0 - base) / n0)
        return float(stats.norm.sf((zq(alpha) * se0 - (p1 - base)) / se1)) if se1 > 0 else 1.0

    if pw(1.0 - 1e-9) < target:
        return float("nan")
    return float(optimize.brentq(lambda p: pw(p) - target, base + 1e-9, 1.0 - 1e-9)) - base


# -- power-first triage -------------------------------------------------------------------------------
TRIAGE = {"plausible_sharpe": (0.2, 1.0),   # PLAN-01 planning prior for an ideal timing Sharpe
          "confirm_power": 0.80, "floor_power": 0.20, "min_episodes": 12}


def triage(years, K=1, r=0.0, design_effect=1.0, episodes=None, regimes=None, regime_tau=0.0,
           fwer=0.10, rules=None):
    """Power-first class of a research question, from stated inputs only.

    confirmable   a single prespecified test has at least `confirm_power` at the top of the
                  plausible range of effects;
    pooled        between `floor_power` and `confirm_power`: worth carrying as a candidate with
                  a shrunk estimate, confirmable only inside a pooled stream or over more time;
    descriptive   below `floor_power`, or fewer independent episodes than `min_episodes`:
                  report base rates and intervals, run no confirmatory test.
    The thresholds are proposals for the owner, not policy.
    """
    rules = {**TRIAGE, **(rules or {})}
    crit = max_critical(K, fwer, r) if K > 1 else zq(ALPHA)
    var = design_effect / years + (regime_tau ** 2 / regimes if regimes else 0.0)
    top = rules["plausible_sharpe"][1]
    pw = power(top / math.sqrt(var), crit=crit)
    need = ncp_needed(target=rules["confirm_power"], crit=crit)
    if (episodes is not None and episodes < rules["min_episodes"]) or pw < rules["floor_power"]:
        cls = "descriptive"
    elif pw >= rules["confirm_power"]:
        cls = "confirmable"
    else:
        cls = "pooled"
    # Years at which the top of the plausible range reaches confirm_power; infinite when the
    # between-regime term alone keeps the standard error too large.
    room = (top / need) ** 2 - (regime_tau ** 2 / regimes if regimes else 0.0)
    return {"class": cls, "critical_z": crit, "power_at_top_of_plausible_range": pw,
            "mde_sharpe": need * math.sqrt(var),
            "years_for_confirm_power_at_top": design_effect / room if room > 0 else float("inf"),
            "episodes": episodes}
