"""Hourly Solana paper-trading bot for make.fun bars-replay/v1.

Strategy (calibrated only on the kit's published dev window, evaluated on
rolling 72-hour sub-windows to match the 3-day final):
- Every 6 hours, score each asset by 18h momentum plus half its 6h
  momentum, minus a quarter of its realised 18h volatility.
- Hold the top 4 positive-scoring assets, equal weight, capped at the
  25% per-symbol limit. If nothing scores positive, hold only the two
  least-weak assets at 12.5% each (small exposure beats buy-and-hold in
  a falling market and keeps the trade count above the minimum).
- If SOL itself is down more than 3% over the lookback, halve exposure.
- Disaster stop: exit a position 6% below entry, or 5% below its peak
  once in profit. Rebalance sells are issued one bar before the buys
  they fund, because same-reply sale proceeds cannot fund buys.
Deterministic: no clock, no randomness, no network.
"""

import math
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 18
REBALANCE_EVERY = 6
TOP_K = 4
VOL_PENALTY = 0.25
MAX_SLIPPAGE_BPS = 300

closes = {}      # symbol -> list of close prices (floats, ratio use only)
entry_price = {}  # symbol -> close when the buy was decided
peak_price = {}   # symbol -> highest close since entry
pending_target = None  # dict symbol -> target weight, bought next bar
bars_seen = 0
first_trade_bar = None


def score(symbol):
    cs = closes[symbol]
    if len(cs) < LOOKBACK + 1:
        return None
    window = cs[-(LOOKBACK + 1):]
    momentum = window[-1] / window[0] - 1.0
    recent = window[-1] / window[-7] - 1.0
    rets = [math.log(window[i + 1] / window[i]) for i in range(len(window) - 1)]
    vol = statistics.pstdev(rets) * math.sqrt(LOOKBACK)
    return momentum + 0.5 * recent - VOL_PENALTY * vol


def buy_orders(state, target):
    orders = []
    cash = state.cash
    for symbol in sorted(target):
        held = state.positions.get(symbol)
        current = state.value(symbol, held.qty) if held else 0
        want = int(target[symbol] * state.equity) - current
        room = state.weight_room(symbol)
        amount = min(want, room, int(cash * 0.995))
        # No small top-ups of existing positions: fees would eat them.
        threshold = 0.05 * state.equity if current else 0.02 * state.equity
        if amount > threshold and amount >= 1_000_000:
            orders.append({
                "side": "buy",
                "symbol": symbol,
                "notional_quote_units": amount,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            })
            cash -= amount
            entry_price[symbol] = closes[symbol][-1]
            peak_price[symbol] = closes[symbol][-1]
    return orders


def on_batch(state, batch):
    global pending_target, bars_seen, first_trade_bar
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(float(bar["c"]))
    bars_seen += 1
    if state.warming_up:
        return []

    # Disaster stops first.
    sells = []
    for symbol, held in sorted(state.positions.items()):
        if symbol not in closes or not closes[symbol]:
            continue
        price = closes[symbol][-1]
        peak_price[symbol] = max(peak_price.get(symbol, price), price)
        entry = entry_price.get(symbol, price)
        if price < entry * 0.94 or (price > entry and price < peak_price[symbol] * 0.95):
            sells.append({
                "side": "sell",
                "symbol": symbol,
                "qty": held.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            })
    if sells:
        pending_target = None
        return sells

    # Buys funded by last bar's sells.
    if pending_target is not None:
        target, pending_target = pending_target, None
        return buy_orders(state, target)

    ready = [s for s in closes if len(closes[s]) >= LOOKBACK + 1]
    if len(ready) < 4:
        return []
    if first_trade_bar is None:
        first_trade_bar = bars_seen
    if (bars_seen - first_trade_bar) % REBALANCE_EVERY != 0:
        return []

    scores = {s: score(s) for s in ready}
    ranked = sorted(ready, key=lambda s: (-scores[s], s))
    target_syms = [s for s in ranked[:TOP_K] if scores[s] > 0]
    # Hysteresis: keep a held asset that is still near the top instead of
    # paying two fees to rotate into a barely-better score.
    for held_sym in sorted(state.positions):
        if held_sym in target_syms or held_sym not in scores:
            continue
        if scores[held_sym] > -0.01 and ranked.index(held_sym) < TOP_K + 2:
            replaceable = [s for s in target_syms if s not in state.positions]
            if replaceable:
                worst = min(replaceable, key=lambda s: scores[s])
                if scores[held_sym] > scores[worst] - 0.01:
                    target_syms[target_syms.index(worst)] = held_sym
    exposure = 1.0
    if not target_syms:
        target_syms = ranked[:2]
        exposure = 0.25
    if "SOL" in closes and len(closes["SOL"]) >= LOOKBACK + 1:
        sol_ret = closes["SOL"][-1] / closes["SOL"][-(LOOKBACK + 1)] - 1.0
        if sol_ret < -0.03:
            exposure = min(exposure, 0.5)
    weight = min(0.25, exposure / len(target_syms))
    target = {s: weight for s in target_syms}

    exits = [s for s in sorted(state.positions) if s not in target]
    if exits:
        pending_target = target
        return [{
            "side": "sell",
            "symbol": s,
            "qty": state.positions[s].qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        } for s in exits]
    return buy_orders(state, target)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
