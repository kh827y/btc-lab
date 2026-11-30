"""GEN-01A: machine-readable taxonomy of data concepts, states and economic mechanisms.

Preparatory and unprotected. Everything here is data: which quantities exist, which states of
them are economically meaningful, and which falsifiable mechanisms link states to outcomes.
Generators (lab.gen01a_generators) instantiate mechanisms instead of multiplying indicators by
parameters, and the semantic synthetic worlds (lab.gen01a_worlds) use the recorded narratives
as the beliefs a proposer might merely repeat.

Three rules:

1. A narrative is recorded, never assumed. `narrative` is the direction conventional market
   commentary expects. No generator turns it into an expectation; programmatic hypotheses are
   two-sided and every mechanism carries competing explanations.
2. Concepts are a closed vocabulary. A hypothesis names concepts, and a binding maps concepts
   to dataset columns, so a proposal cannot name a file, a URL or an arbitrary column.
3. Nothing here says a concept is available or eligible. Availability, history, knowledge
   times and permissions belong to DATA.md and lab.pit; the grammar carries the requirement.

Synthetic-only development: nothing here is market evidence.
"""
from .canonical import digest

TAXONOMY = "btc-lab/taxonomy/0"            # draft: may change until GEN-01 acceptance

# Mechanism groups of the active policy ("group observations by mechanism and dependency").
# `book` is not named there: resting quotes are kept apart from executed trades (AGENTS.md).
GROUPS = {
    "price_vol": "price and realised volatility",
    "spot_flow": "spot executed flow and ETF (related, not interchangeable)",
    "leverage": "derivatives quantity and price of leverage",
    "options": "options",
    "holders": "holders, supply and on-chain valuation",
    "macro": "macroeconomics, liquidity conditions and events",
    "book": "resting order-book liquidity (quotes, not trades)",
}
DOMAINS = {
    "price": "price_vol", "volume": "spot_flow", "spot_flow": "spot_flow", "cvd": "spot_flow",
    "etf": "spot_flow", "derivatives": "leverage", "open_interest": "leverage",
    "funding": "leverage", "liquidations": "leverage", "options": "options",
    "orderbook": "book", "onchain_valuation": "holders", "holders": "holders",
    "macro": "macro", "liquidity": "macro", "events": "macro",
}
# How a quantity behaves, which decides the states that make sense for it.
KINDS = {
    "price": "positive, trending level",
    "stock": "positive, trending quantity outstanding",
    "flow": "per-bar quantity (signed, or non-negative activity)",
    "rate": "signed, roughly stationary level",
    "level": "positive, roughly stationary level",
    "cumulative": "signed running total of a flow",
    "depth": "non-positive distance below a running maximum",
    "event": "sparse 0/1 indicator",
}
POSITIVE = ("price", "stock", "level")
THEMES = {
    "trend_confirmation": "buying after confirmation of an upward trend",
    "dip_in_uptrend": "buying corrections within an upward trend",
    "deep_drawdown": "buying after deep drawdowns, including in downward trends",
    "decline_risk": "estimating the risk of further declines",
    "overheating": "detecting overheating",
    "regime_transition": "detecting market regime transitions",
    "microtrend": "identifying microtrends lasting 1-4 weeks",
    "entry_choice": "buying now, waiting or splitting an entry on equal capital",
}
RELATIONS = {
    "single": "one indicator state against the outcome",
    "cross_domain": "states from two or more mechanism groups",
    "conditional": "a relationship stated inside a declared regime",
    "interaction": "a joint state claimed to carry more than its parts",
    "divergence": "two quantities moving against each other",
    "lead_lag": "a state that is claimed to act with a delay",
    "regime_dependent": "a relationship claimed to differ inside and outside a regime",
    "behaviour_change": "a relationship claimed to differ across a declared structural era",
}
# Target classes and the outcome kinds that can express them. Kinds outside contract v1 are
# kept so the hypothesis exists and is counted; lowering reports what the core is missing.
TARGETS = {
    "expected_return": ("forward_log_return",),
    "trend_continuation": ("forward_log_return",),
    "reversal": ("forward_log_return",),
    "downside_risk": ("forward_min_return",),
    "volatility": ("forward_realized_vol",),
    "decision": ("deferral_value",),
}
HORIZONS = {"micro": (7, 14, 28), "swing": (28, 90), "long": (90, 180)}
REFUTERS = {
    "opposite_sign": "the estimated effect has the opposite sign",
    "no_effect_at_power": "an effect of the stated useful size is excluded",
    "explained_by_controls": "the effect vanishes once the declared controls are removed",
    "explained_by_components": "the joint state adds nothing beyond its component states",
    "same_outside_regime": "the effect is the same outside the declared regime",
    "unstable_across_halves": "the sign differs between the two halves of the sample",
    "not_replicated": "the effect is absent on data not used to propose it",
}


def _concept(domain, kind, definition, signed=True, quantity=None, cadence="1D", derive=None):
    return {"domain": domain, "kind": kind, "signed": signed, "quantity": quantity,
            "cadence": cadence, "derive": derive, "definition": definition}


# `quantity` names the economic quantity behind a concept: two concepts with one quantity are
# two views of the same thing (a cumulative series and its increments). `derive` computes a
# concept from another by a transform chain; an op outside lab.features is a stated need.
CONCEPTS = {
    "close": _concept("price", "price", "BTC spot price at the bar close", False),
    "realized_vol": _concept(
        "price", "level", "trailing 30-bar standard deviation of 1-bar log returns", False,
        derive={"from": "close", "transforms": [{"op": "logret", "k": 1}, {"op": "rstd", "w": 30}]}),
    "drawdown": _concept(
        "price", "depth", "close relative to its trailing 365-bar maximum, minus one",
        derive={"from": "close", "transforms": [{"op": "drawdown", "w": 365}]}),
    "spot_volume": _concept("volume", "flow", "executed spot volume per bar", False),
    "taker_net_flow": _concept("spot_flow", "flow", "taker buy minus taker sell spot volume",
                               quantity="spot_net_taker_flow"),
    "cvd": _concept("cvd", "cumulative", "cumulative taker_net_flow (cumulative volume delta)",
                    quantity="spot_net_taker_flow"),
    "etf_net_flow": _concept("etf", "flow", "net creations of spot ETF shares per bar",
                             quantity="etf_net_flow"),
    "etf_holdings": _concept("etf", "stock", "BTC held by spot ETFs", False,
                             quantity="etf_net_flow"),
    "open_interest": _concept("open_interest", "stock", "open interest of BTC perpetuals and "
                              "futures", False),
    "funding_rate": _concept("funding", "rate", "perpetual funding rate"),
    "perp_basis": _concept("derivatives", "rate", "perpetual or futures premium over spot"),
    "liq_long": _concept("liquidations", "flow", "liquidated long notional per bar", False),
    "liq_short": _concept("liquidations", "flow", "liquidated short notional per bar", False),
    "iv_atm": _concept("options", "level", "at-the-money implied volatility", False),
    "iv_skew": _concept("options", "rate", "put minus call implied volatility at equal delta"),
    "iv_term": _concept("options", "rate", "long-tenor minus short-tenor implied volatility"),
    "book_depth": _concept("orderbook", "level", "resting liquidity near the mid price", False),
    "book_imbalance": _concept("orderbook", "rate", "bid minus ask resting liquidity, scaled"),
    "mvrv": _concept("onchain_valuation", "level", "market value over realised value", False),
    "sopr": _concept("onchain_valuation", "level", "spent output profit ratio", False),
    "lth_supply": _concept("holders", "stock", "supply held by long-term holders", False),
    "exchange_balance": _concept("holders", "stock", "BTC held on exchanges", False),
    "real_yield": _concept("macro", "rate", "long-maturity real interest rate"),
    "dollar_index": _concept("macro", "price", "broad US dollar index", False),
    "equity_index": _concept("macro", "price", "broad equity index", False),
    "net_liquidity": _concept("liquidity", "stock", "central-bank balance sheet net of "
                              "reserve drains", False, cadence="1W"),
    "stablecoin_supply": _concept("liquidity", "stock", "outstanding stablecoin supply", False),
    "event_macro": _concept("events", "event", "scheduled macro release on this bar", False,
                            cadence="event"),
    "event_shock": _concept("events", "event", "unscheduled significant market event on this "
                            "bar", False, cadence="event"),
    "structural_era": _concept("events", "event", "0/1 flag of a structural date declared in "
                               "advance (never searched)", False, cadence="event"),
}
for _name, _c in CONCEPTS.items():
    _c["quantity"] = _c["quantity"] or _name
    _c["group"] = DOMAINS[_c["domain"]]


def _state(kinds, chain, op, value, ladder, meaning, signed_only=False):
    return {"kinds": kinds, "chain": chain, "op": op, "value": value, "ladder": ladder,
            "signed_only": signed_only, "meaning": meaning}


# Named states: a transform template, a comparison and a short parameter ladder, most plausible
# first (the SEARCH-01 convention). A string in a template or as `value` names a ladder.
# Only one orientation of a two-sided state is listed: against the rest of the sample a state
# and its complement are the same test with the direction reversed (lab.gen01a_grammar).
STATES = {
    "above_ma": _state(("price",), [["zscore", {"w": "w"}]], ">", 0.0, {"w": (200, 50)},
                       "above its trailing average"),
    "rising": _state(POSITIVE, [["logret", {"k": "k"}]], ">", 0.0, {"k": (28, 7)},
                     "higher than k bars ago"),
    "run_up": _state(("price",), [["logret", {"k": "k"}], ["rank", {"w": 365}]], ">", 0.9,
                     {"k": (28, 7)}, "trailing return in its top decile of the last year"),
    "sell_off": _state(("price",), [["logret", {"k": "k"}], ["rank", {"w": 365}]], "<", 0.1,
                       {"k": (7, 28)}, "trailing return in its bottom decile of the last year"),
    "surge": _state(("stock",), [["logret", {"k": "k"}], ["zscore", {"w": 180}]], ">", 1.0,
                    {"k": (28, 7)}, "growing unusually fast"),
    "contraction": _state(("stock",), [["logret", {"k": "k"}], ["zscore", {"w": 180}]], "<",
                          -1.0, {"k": (28, 7)}, "shrinking unusually fast"),
    "net_pos": _state(("flow",), [["rmean", {"w": "k"}]], ">", 0.0, {"k": (28, 7)},
                      "net positive over the last k bars", True),
    "burst": _state(("flow",), [["rmean", {"w": "k"}], ["zscore", {"w": 180}]], ">", 1.0,
                    {"k": (7, 28)}, "unusually large over the last k bars"),
    "drain": _state(("flow",), [["rmean", {"w": "k"}], ["zscore", {"w": 180}]], "<",
                    -1.0, {"k": (7, 28)}, "unusually negative over the last k bars", True),
    "positive": _state(("rate",), [], ">", 0.0, {}, "above zero", True),
    "high": _state(("rate", "level"), [["zscore", {"w": "w"}]], ">", 1.0, {"w": (90, 365)},
                   "high against its own recent history"),
    "low": _state(("rate", "level"), [["zscore", {"w": "w"}]], "<", -1.0, {"w": (90, 365)},
                  "low against its own recent history"),
    "increasing": _state(("rate", "cumulative"), [["diff", {"k": "k"}]], ">", 0.0, {"k": (28, 7)},
                         "higher than k bars ago"),
    "deep": _state(("depth",), [], "<", "v", {"v": (-0.5, -0.3)}, "far below the trailing peak"),
    "on": _state(("event",), [], ">", 0.5, {}, "the event flag is set on this bar"),
    "recent": _state(("event",), [["rmean", {"w": "w"}]], ">", 0.0, {"w": (7, 28)},
                     "the event flag was set within the last w bars"),
}
# Regimes a relationship may be conditioned on, and controls a rival explanation may name.
# Both are short declared libraries: a search over arbitrary conditions is the Cartesian
# product this design avoids.
REGIMES = {
    "uptrend": ("close", "above_ma"), "high_vol": ("realized_vol", "high"),
    "deep_drawdown": ("drawdown", "deep"), "leverage_build": ("open_interest", "surge"),
    "funding_positive": ("funding_rate", "positive"), "liquidity_growing": ("net_liquidity", "rising"),
    "etf_inflow": ("etf_net_flow", "net_pos"), "post_event": ("event_macro", "recent"),
    "structural_era": ("structural_era", "on"),
}
CONTROLS = {
    "trailing_return": {"concept": "close", "transforms": [{"op": "logret", "k": 28}]},
    "realized_vol": {"concept": "realized_vol", "transforms": []},
}


def _m(mid, theme, relations, target, horizons, roles, when, narrative, claim, channel, rivals,
       refuted_by, given=None, versus="rest", ceiling=None, lags=()):
    return {"id": mid, "theme": theme, "relations": list(relations), "target": target,
            "horizons": horizons, "roles": {k: [list(o) for o in v] for k, v in roles.items()},
            "when": when, "given": given, "versus": versus, "narrative": narrative,
            "claim": claim, "channel": channel,
            "rivals": [{"statement": s, "control": c} for s, c in rivals],
            "refuted_by": list(refuted_by), "ceiling": ceiling, "lags": list(lags)}


_BASE = ("opposite_sign", "no_effect_at_power")
_DRIFT = ("A state that is long-biased in a rising market inherits the average return without "
          "any timing content", None)
_PAST = ("The state only records the price move that produced it", "trailing_return")
_VOL = ("The state coincides with a volatility regime; the effect is volatility timing",
        "realized_vol")
# Role options are (concept, state); "!state" is the opposite side of the same threshold.
# `when` is a role, or ["all", role, role, ...] for a joint state, or ["product", a, b] for the
# sign agreement of two centred quantities. `narrative` is the conventional direction of the
# target when the state holds: recorded for measurement, not assumed.
MECHANISMS = [
    _m("TRD-1", "trend_confirmation", ("single",), "trend_continuation", "swing",
       {"x": [("close", "above_ma"), ("close", "rising")]}, "x", "+",
       "After price is in an established uptrend the forward return is higher than otherwise.",
       "Information is incorporated gradually and demand persists, so trends continue.",
       [_DRIFT, _VOL], _BASE + ("unstable_across_halves",)),
    _m("TRD-2", "trend_confirmation", ("cross_domain", "conditional"), "trend_continuation",
       "swing", {"x": [("taker_net_flow", "net_pos"), ("etf_net_flow", "net_pos"),
                       ("spot_volume", "burst")], "g": [("close", "above_ma")]}, "x", "+",
       "Within an uptrend, periods of net spot buying are followed by higher returns than other "
       "uptrend periods.",
       "A trend carried by executed spot demand reflects accumulation rather than leverage.",
       [_PAST], _BASE + ("explained_by_controls",), given="g"),
    _m("TRD-3", "trend_confirmation", ("divergence", "cross_domain", "interaction"), "reversal",
       "swing", {"a": [("close", "rising")],
                 "b": [("taker_net_flow", "!net_pos"), ("etf_net_flow", "!net_pos"),
                       ("open_interest", "!rising")]}, ["all", "a", "b"], "-",
       "A price advance without net spot buying or rising open interest is followed by lower "
       "returns than other periods.",
       "An advance without participation exhausts resting liquidity and reverts.",
       [("The joint state adds nothing beyond its two component states", None)],
       _BASE + ("explained_by_components",)),
    _m("DIP-1", "dip_in_uptrend", ("regime_dependent", "conditional"), "expected_return", "swing",
       {"x": [("close", "sell_off")], "g": [("close", "above_ma")]}, "x", "+",
       "A sharp short-term decline is followed by higher returns inside a long uptrend than the "
       "same decline outside one.",
       "In an uptrend, sellers are liquidity takers facing persistent underlying demand.",
       [("Sell-offs are followed by the same returns in any regime", None), _VOL],
       _BASE + ("same_outside_regime",), given="g", versus="outside"),
    _m("DIP-2", "dip_in_uptrend", ("cross_domain", "conditional"), "expected_return", "micro",
       {"x": [("liq_long", "burst")], "g": [("close", "above_ma")]}, "x", "+",
       "Within an uptrend, a burst of long liquidations is followed by higher returns.",
       "Forced selling removes leveraged holders and leaves price below what demand supports.",
       [_PAST, _VOL], _BASE + ("explained_by_controls",), given="g"),
    _m("DIP-3", "dip_in_uptrend", ("divergence", "cross_domain", "interaction"), "reversal",
       "micro", {"a": [("close", "!rising")],
                 "b": [("taker_net_flow", "net_pos"), ("etf_net_flow", "net_pos")]},
       ["all", "a", "b"], "+",
       "A price decline during which spot flow stays net positive is followed by higher returns.",
       "Passive selling met by aggressive buying indicates absorption of supply.",
       [("The joint state adds nothing beyond its two component states", None)],
       _BASE + ("explained_by_components",)),
    _m("DDN-1", "deep_drawdown", ("single",), "expected_return", "long",
       {"x": [("drawdown", "deep")]}, "x", "+",
       "After price has fallen far below its trailing peak the long-horizon forward return is "
       "higher than otherwise.",
       "Capitulation transfers supply to holders with longer horizons.",
       [("Too few independent episodes exist for any test; the statement is descriptive", None),
        ("Survivorship: the asset is studied because past drawdowns recovered", None)],
       _BASE, ceiling="descriptive"),
    _m("DDN-2", "deep_drawdown", ("cross_domain", "conditional"), "expected_return", "long",
       {"x": [("lth_supply", "rising"), ("exchange_balance", "contraction")],
        "g": [("drawdown", "deep")]}, "x", "+",
       "Within a deep drawdown, accumulation by long-term holders is followed by higher returns "
       "than other drawdown periods.",
       "Coins moving to holders who rarely sell reduce the supply available to further selling.",
       [("Holder supply rises mechanically with coin age during any quiet period", None)],
       _BASE, given="g", ceiling="descriptive"),
    _m("DDN-3", "deep_drawdown", ("single",), "expected_return", "long",
       {"x": [("mvrv", "low"), ("sopr", "low")]}, "x", "+",
       "When market value is low against realised value the long-horizon forward return is "
       "higher than otherwise.",
       "Holders in aggregate loss have little left to sell, which sets a valuation floor.",
       [("Realised value is a slow function of past price; the state restates the drawdown",
         "trailing_return")], _BASE + ("explained_by_controls",), ceiling="descriptive"),
    _m("DDN-4", "deep_drawdown", ("interaction", "cross_domain"), "reversal", "swing",
       {"a": [("drawdown", "deep")], "b": [("liq_long", "burst")],
        "c": [("spot_volume", "burst")]}, ["all", "a", "b", "c"], "+",
       "A deep drawdown with a burst of long liquidations on unusually high spot volume is "
       "followed by higher returns than other periods.",
       "A capitulation clears leveraged supply in one event.",
       [("The joint state adds nothing beyond its component states", None)],
       _BASE + ("explained_by_components",), ceiling="descriptive"),
    _m("RSK-1", "decline_risk", ("single",), "downside_risk", "micro",
       {"x": [("realized_vol", "high"), ("iv_atm", "high")]}, "x", "-",
       "When volatility is high the minimum forward return is lower than otherwise.",
       "Volatility clusters, so wide recent moves imply wide moves ahead.",
       [("The statement is about dispersion, not direction: the maximum rises equally", None)],
       _BASE),
    _m("RSK-2", "decline_risk", ("cross_domain", "conditional"), "downside_risk", "micro",
       {"x": [("open_interest", "surge")], "g": [("funding_rate", "positive")]}, "x", "-",
       "While funding is positive, fast growth of open interest is followed by a lower minimum "
       "forward return than other positive-funding periods.",
       "Crowded leveraged longs are forced sellers on a decline, which deepens it.",
       [_PAST, _VOL], _BASE + ("explained_by_controls",), given="g"),
    _m("RSK-3", "decline_risk", ("single",), "downside_risk", "micro",
       {"x": [("iv_skew", "high")]}, "x", "-",
       "When puts are expensive against calls the minimum forward return is lower than otherwise.",
       "Hedging demand reflects information about downside held by option buyers.",
       [("Skew is a risk premium paid after declines and forecasts nothing", "trailing_return")],
       _BASE + ("explained_by_controls",)),
    _m("RSK-4", "decline_risk", ("single",), "downside_risk", "micro",
       {"x": [("book_depth", "low")]}, "x", "-",
       "When resting liquidity is thin the minimum forward return is lower than otherwise.",
       "A thin book turns a given sell order into a larger price move.",
       [("Depth is withdrawn after volatility rises and adds nothing to it", "realized_vol")],
       _BASE + ("explained_by_controls",)),
    _m("RSK-5", "decline_risk", ("cross_domain", "conditional"), "downside_risk", "swing",
       {"x": [("taker_net_flow", "drain"), ("etf_net_flow", "drain"),
              ("exchange_balance", "surge")], "g": [("close", "!above_ma")]}, "x", "-",
       "Within a downtrend, heavy net spot selling is followed by a lower minimum forward "
       "return than other downtrend periods.",
       "Persistent selling by spot holders extends a decline.",
       [_PAST], _BASE + ("explained_by_controls",), given="g"),
    _m("RSK-6", "decline_risk", ("cross_domain", "single"), "expected_return", "swing",
       {"x": [("real_yield", "increasing"), ("dollar_index", "above_ma"),
              ("net_liquidity", "contraction")]}, "x", "-",
       "While financial conditions tighten the forward return is lower than otherwise.",
       "Tighter conditions raise the return required to hold a non-yielding asset.",
       [("A handful of macro cycles exist; the state is one long episode, not many", None),
        ("The effect is the equity-market move of the same period", None)], _BASE),
    _m("OVH-1", "overheating", ("single",), "expected_return", "swing",
       {"x": [("funding_rate", "high"), ("funding_rate", "positive"), ("perp_basis", "high")]},
       "x", "-",
       "When leveraged long exposure is expensive the forward return is lower than otherwise.",
       "Crowded longs pay to hold, and their unwinding removes demand.",
       [("Funding is high after rallies; the state restates the trailing return",
         "trailing_return"), ("Funding is positive most of the time and inherits drift", None)],
       _BASE + ("explained_by_controls",)),
    _m("OVH-2", "overheating", ("single",), "expected_return", "long",
       {"x": [("mvrv", "high"), ("sopr", "high")]}, "x", "-",
       "When market value is high against realised value the long-horizon forward return is "
       "lower than otherwise.",
       "Large unrealised profits make holders willing sellers.",
       [("The state restates a long rally and its timing is unknowable in advance",
         "trailing_return")], _BASE + ("explained_by_controls",), ceiling="descriptive"),
    _m("OVH-3", "overheating", ("cross_domain", "conditional"), "reversal", "swing",
       {"x": [("open_interest", "surge")], "g": [("close", "run_up")]}, "x", "-",
       "After a sharp advance, fast growth of open interest is followed by lower returns than "
       "other periods after a sharp advance.",
       "A rally carried by new leverage has no further buyers once positions are full.",
       [_PAST, _VOL], _BASE + ("explained_by_controls",), given="g"),
    _m("OVH-4", "overheating", ("single",), "volatility", "micro",
       {"x": [("iv_term", "low"), ("iv_atm", "high")]}, "x", "+",
       "When near-dated implied volatility is high against longer tenors the forward realised "
       "volatility is higher than otherwise.",
       "Option sellers demand more for a turbulent period they expect to arrive soon.",
       [("Implied volatility follows realised volatility and adds nothing to it",
         "realized_vol")], _BASE + ("explained_by_controls",)),
    _m("OVH-5", "overheating", ("cross_domain", "conditional"), "expected_return", "swing",
       {"x": [("lth_supply", "contraction"), ("exchange_balance", "surge")],
        "g": [("close", "run_up")]}, "x", "-",
       "After a sharp advance, distribution by long-term holders is followed by lower returns "
       "than other periods after a sharp advance.",
       "Holders with the longest horizons sell into strength and supply the market.",
       [_PAST], _BASE + ("explained_by_controls",), given="g"),
    _m("REG-1", "regime_transition", ("single",), "volatility", "micro",
       {"x": [("realized_vol", "low")]}, "x", "+",
       "After volatility has been unusually low the forward realised volatility is higher than "
       "its own recent level predicts.",
       "Compressed ranges build positions that are forced out when price leaves the range.",
       [("Volatility mean-reverts from any extreme; the statement is that reversion", None)],
       _BASE),
    _m("REG-2", "regime_transition", ("single",), "downside_risk", "swing",
       {"x": [("close", "!above_ma")]}, "x", "-",
       "After price has fallen below its long trailing average the minimum forward return is "
       "lower than otherwise.",
       "A broken trend changes the behaviour of participants who followed it.",
       [_DRIFT, _VOL], _BASE + ("unstable_across_halves",)),
    _m("REG-3", "regime_transition", ("behaviour_change", "regime_dependent"), "expected_return",
       "swing", {"x": [("funding_rate", "high"), ("etf_net_flow", "net_pos"),
                       ("exchange_balance", "contraction")],
                 "g": [("structural_era", "on")]}, "x", None,
       "The relationship between the state and the forward return differs after a declared "
       "structural date.",
       "A change in who holds and trades the asset changes what an indicator measures.",
       [("One structural date gives two samples; any difference may be chance", None)],
       ("same_outside_regime",), given="g", versus="outside"),
    _m("REG-4", "regime_transition", ("regime_dependent", "cross_domain"), "expected_return",
       "swing", {"x": [("close", "sell_off")], "g": [("net_liquidity", "rising")]}, "x", "+",
       "A sharp short-term decline is followed by higher returns while liquidity is growing "
       "than the same decline while it is not.",
       "Growing liquidity supplies the buyers that absorb forced selling.",
       [("Liquidity regimes last years and coincide with the trend", None)],
       _BASE + ("same_outside_regime",), given="g", versus="outside"),
    _m("REG-5", "regime_transition", ("lead_lag", "cross_domain"), "expected_return", "swing",
       {"x": [("stablecoin_supply", "surge"), ("net_liquidity", "surge")]}, "x", "+",
       "Fast growth of available liquidity is followed, with a delay, by higher returns.",
       "New purchasing power reaches the spot market only after it has been issued.",
       [("Supply is issued in response to price and follows it", "trailing_return")],
       _BASE + ("explained_by_controls",), lags=(7, 28)),
    _m("REG-6", "regime_transition", ("divergence", "interaction"), "downside_risk", "micro",
       {"a": [("close", "rising")], "b": [("taker_net_flow", "net_pos"), ("cvd", "increasing")]},
       ["product", "a", "b"], "+",
       "When price and net spot flow move in the same direction the minimum forward return is "
       "higher than when they disagree.",
       "Disagreement between price and executed flow marks an unstable balance of participants.",
       [("Sign agreement is the normal state and carries no information", None)], _BASE),
    _m("MIC-1", "microtrend", ("single",), "expected_return", "micro",
       {"x": [("taker_net_flow", "burst"), ("taker_net_flow", "net_pos")]}, "x", "+",
       "After unusually strong net spot buying the forward return over one to four weeks is "
       "higher than otherwise.",
       "Large buyers split orders over days, so flow persists.",
       [("The price impact of the flow is already in the price and partly reverts",
         "trailing_return")], _BASE + ("explained_by_controls",)),
    _m("MIC-2", "microtrend", ("single",), "expected_return", "micro",
       {"x": [("etf_net_flow", "net_pos"), ("etf_net_flow", "burst")]}, "x", "+",
       "After net ETF creations the forward return over one to four weeks is higher than "
       "otherwise.",
       "Allocations through funds arrive in streaks.",
       [("Creations follow the price with a settlement delay", "trailing_return")],
       _BASE + ("explained_by_controls",)),
    _m("MIC-3", "microtrend", ("conditional", "cross_domain"), "trend_continuation", "micro",
       {"x": [("close", "rising")], "g": [("event_macro", "recent"), ("event_shock", "recent")]},
       "x", "+",
       "After a significant event, a positive short-term return is followed by higher returns "
       "than other post-event periods.",
       "Participants adjust to news over days, not at once.",
       [_DRIFT], _BASE, given="g"),
    _m("MIC-4", "microtrend", ("cross_domain", "conditional"), "expected_return", "micro",
       {"x": [("liq_short", "burst")], "g": [("funding_rate", "!positive")]}, "x", "+",
       "While funding is negative, a burst of short liquidations is followed by higher returns.",
       "Crowded shorts forced to buy back start a move that others then follow.",
       [_PAST], _BASE + ("explained_by_controls",), given="g"),
    _m("MIC-5", "microtrend", ("single",), "expected_return", "micro",
       {"x": [("book_imbalance", "positive"), ("book_imbalance", "high")]}, "x", "+",
       "When resting bids exceed resting offers the forward return is higher than otherwise.",
       "Resting demand absorbs selling and leaves price free to rise.",
       [("Quotes are cancelled before they trade and reveal nothing about intent", None)],
       _BASE),
    _m("ENT-1", "entry_choice", ("single",), "decision", "micro",
       {"x": [("realized_vol", "high")]}, "x", None,
       "When volatility is high, deferring or splitting a purchase ends with more BTC per unit "
       "of capital than buying at once.",
       "Wide ranges make a lower price inside the deferral window more likely.",
       [("Deferral gives up drift; the value depends on a future drift history cannot fix", None)],
       _BASE),
    _m("ENT-2", "entry_choice", ("single",), "decision", "micro",
       {"x": [("close", "above_ma"), ("close", "sell_off")]}, "x", None,
       "The state identifies origins at which buying at once beats deferring the purchase.",
       "If trends continue, waiting for a correction costs more than it saves.",
       [("Deferral gives up drift; the value depends on a future drift history cannot fix", None)],
       _BASE),
    _m("ENT-3", "entry_choice", ("single",), "decision", "micro",
       {"x": [("drawdown", "deep")]}, "x", None,
       "In a deep drawdown, splitting a purchase ends with more BTC per unit of capital than "
       "buying at once.",
       "Declines continue in clusters, so part of the capital meets a lower price.",
       [("Too few independent drawdowns exist for any test; the statement is descriptive", None)],
       _BASE, ceiling="descriptive"),
]
BY_ID = {m["id"]: m for m in MECHANISMS}


class Vocab(dict):
    """One version of the taxonomy: its concepts (the mapping itself), its other tables and its
    identity (GEN-01B).

    The base version is the tables of this module and never changes. A later version adds
    approved items to its parent (lab.gen01b_extensions) and is identified by a hash of the
    parent and the additions. `pending` names items that are proposed and not approved: a
    hypothesis may be written with them and nothing may be executed with them. `ops` are
    operators a version declares by name and prose; they are not implemented by adding them.
    Treat as immutable.
    """

    def __init__(self, concepts, states, mechanisms, ops, sha256, parent=None, pending=()):
        super().__init__(concepts)
        self.states, self.mechanisms, self.ops = dict(states), list(mechanisms), dict(ops)
        self.by_id = {m["id"]: m for m in self.mechanisms}
        self.sha256, self.parent, self.pending = sha256, parent, frozenset(pending)


FIELDS = ("domain", "group", "kind", "signed", "quantity", "derive", "cadence", "definition")
_BASE = []


def vocabulary():
    """The base version: what the grammar needs to know about concepts, states and mechanisms."""
    if not _BASE:
        _BASE.append(Vocab({k: {f: c[f] for f in FIELDS} for k, c in CONCEPTS.items()},
                           STATES, MECHANISMS, {}, export()["sha256"]))
    return _BASE[0]


def state_atom(concept, state, level=None, vocab=None):
    """(transforms, op, value) of a named state of a concept at one ladder position.

    `level` maps ladder names to indices; missing names take the first (most plausible) value.
    "!state" gives the other side of the same threshold: comparisons are strict, so a value
    exactly at the threshold is in neither.
    """
    vocab = vocab or vocabulary()
    flip = state.startswith("!")
    s, c = vocab.states[state.lstrip("!")], vocab[concept]
    if c["kind"] not in s["kinds"] or (s["signed_only"] and not c["signed"]):
        raise ValueError(f"state {state} does not apply to {concept} ({c['kind']})")
    pick = {k: v[(level or {}).get(k, 0)] for k, v in s["ladder"].items()}
    chain = [{"op": op, **{p: pick.get(v, v) if isinstance(v, str) else v
                           for p, v in params.items()}} for op, params in s["chain"]]
    value = pick[s["value"]] if isinstance(s["value"], str) else s["value"]
    op = s["op"] if not flip else {">": "<", "<": ">"}[s["op"]]
    return chain, op, float(value)


def ladder_size(state, vocab=None):
    n = 1
    for values in (vocab or vocabulary()).states[state.lstrip("!")]["ladder"].values():
        n *= len(values)
    return n


def narratives(vocab=None):
    """{(concept, state, target class): [direction, mechanism]} for single-state mechanisms:
    the familiar stories a semantic world may confirm, invert or leave empty."""
    out = {}
    for m in (vocab or vocabulary()).mechanisms:
        if m["when"] == "x" and m["given"] is None and m["narrative"]:
            for concept, state in m["roles"]["x"]:
                out[(concept, state, m["target"])] = [m["narrative"], m["id"]]
    return out


def associations(vocab=None):
    """{(concept, target class): +1 or -1}: the sign conventional commentary gives the link
    between a concept and a target, whatever the state used to say it ("high funding, lower
    returns" and "low funding, higher returns" are one belief). Recorded, never assumed."""
    vocab, out = vocab or vocabulary(), {}
    for (concept, state, target), (direction, _) in narratives(vocab).items():
        side = (1 if vocab.states[state.lstrip("!")]["op"] == ">" else -1) * (-1 if state[0] == "!" else 1)
        if out.setdefault((concept, target), side * (1 if direction == "+" else -1)) \
                != side * (1 if direction == "+" else -1):
            raise ValueError(f"the taxonomy records two opposite beliefs about {concept}, {target}")
    return out


def problems(m, vocab=None):
    """Problems of one mechanism against a taxonomy version ([] when it is sound)."""
    vocab, bad, w = vocab or vocabulary(), [], m["id"]
    used = [m["when"]] if isinstance(m["when"], str) else list(m["when"][1:])
    used += [m["given"]] if m["given"] else []
    if m["theme"] not in THEMES or m["target"] not in TARGETS or m["horizons"] not in HORIZONS \
            or not set(m["relations"]) <= set(RELATIONS) or m["narrative"] not in ("+", "-", None) \
            or m["versus"] not in ("rest", "outside") or not set(m["refuted_by"]) <= set(REFUTERS):
        bad.append(f"{w}: unknown theme, target, horizon set, relation, versus or refuter")
    if sorted(used) != sorted(m["roles"]) or (m["versus"] == "outside" and not m["given"]):
        bad.append(f"{w}: roles and expression disagree")
    for role, options in m["roles"].items():
        for concept, state in options:
            try:
                state_atom(concept, state, None, vocab)
            except (KeyError, ValueError) as e:
                bad.append(f"{w}.{role}: {e}")
    for r in m["rivals"]:
        if r["control"] is not None and r["control"] not in CONTROLS:
            bad.append(f"{w}: unknown control {r['control']}")
    if "explained_by_controls" in m["refuted_by"] and not any(r["control"] for r in m["rivals"]):
        bad.append(f"{w}: 'explained_by_controls' must go with a rival that names a control")
    return bad


def check():
    """Internal consistency of the tables. Returns a list of problems (empty when sound)."""
    bad = []
    for name, c in CONCEPTS.items():
        if c["domain"] not in DOMAINS or c["kind"] not in KINDS:
            bad.append(f"concept {name}: unknown domain or kind")
        if c["derive"] and c["derive"]["from"] not in CONCEPTS:
            bad.append(f"concept {name}: derived from an unknown concept")
    for name, s in STATES.items():
        if not set(s["kinds"]) <= set(KINDS) or s["op"] not in (">", "<"):
            bad.append(f"state {name}: unknown kind or op")
    for name, (concept, state) in REGIMES.items():
        try:
            state_atom(concept, state)
        except (KeyError, ValueError) as e:
            bad.append(f"regime {name}: {e}")
    for name, c in CONTROLS.items():
        if c["concept"] not in CONCEPTS:
            bad.append(f"control {name}: unknown concept")
    if len(BY_ID) != len(MECHANISMS):
        bad.append("mechanism ids repeat")
    for m in MECHANISMS:
        bad += problems(m)
    for theme in THEMES:
        if not any(m["theme"] == theme for m in MECHANISMS):
            bad.append(f"theme {theme} has no mechanism")
    for rel in RELATIONS:
        if not any(rel in m["relations"] for m in MECHANISMS):
            bad.append(f"relation {rel} has no mechanism")
    for target in TARGETS:
        if not any(m["target"] == target for m in MECHANISMS):
            bad.append(f"target class {target} has no mechanism")
    for domain in DOMAINS:
        if not any(c["domain"] == domain for c in CONCEPTS.values()):
            bad.append(f"domain {domain} has no concept")
    return bad


def export():
    """The whole taxonomy as one JSON-safe document with its content hash."""
    doc = {"taxonomy": TAXONOMY, "groups": GROUPS, "domains": DOMAINS, "kinds": KINDS,
           "themes": THEMES, "relations": RELATIONS,
           "targets": {k: list(v) for k, v in TARGETS.items()},
           "horizons": {k: list(v) for k, v in HORIZONS.items()}, "refuters": REFUTERS,
           "concepts": CONCEPTS,
           "states": {k: {**s, "kinds": list(s["kinds"]),
                          "ladder": {a: list(b) for a, b in s["ladder"].items()}}
                      for k, s in STATES.items()},
           "regimes": {k: list(v) for k, v in REGIMES.items()}, "controls": CONTROLS,
           "mechanisms": MECHANISMS}
    return {**doc, "sha256": digest(doc)}
