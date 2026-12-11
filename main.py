"""BTC Ledger paper-trading bot.

Trades ETH, SOL and RAY against BTC on 15-minute candles. The score is
final BTC times one minus the worst drawdown, so capital preservation
matters as much as return: one position at a time, sized at 40% of
holdings, with a hard stop, a take-profit, and a trend exit. Every
trade pays 0.3%, so the bot only trades on a clear EMA separation and
then sits out a cooldown instead of churning.
"""

import json
import sys

ASSETS = ("ETH", "SOL", "RAY")
FAST_SPAN = 8
SLOW_SPAN = 32
ENTRY_EDGE = 0.005      # fast EMA must clear slow EMA by 0.5%
STOP_LOSS = -0.03       # exit at -3% from entry
TAKE_PROFIT = 0.06      # exit at +6% from entry
POSITION_PCT = 40       # percent of total holdings per trade
COOLDOWN_STEPS = 8      # candles to wait after any exit
WARMUP = 40             # candles per asset before first entry


class AssetState:
    """Per-asset EMA state and candle count."""

    def __init__(self) -> None:
        self.fast = None
        self.slow = None
        self.count = 0
        self.last_close = None

    def update(self, close: float) -> None:
        self.count += 1
        self.last_close = close
        fast_alpha = 2.0 / (FAST_SPAN + 1)
        slow_alpha = 2.0 / (SLOW_SPAN + 1)
        if self.fast is None:
            self.fast = close
            self.slow = close
        else:
            self.fast += fast_alpha * (close - self.fast)
            self.slow += slow_alpha * (close - self.slow)

    def edge(self) -> float:
        if self.slow in (None, 0):
            return 0.0
        return (self.fast - self.slow) / self.slow


class Bot:
    """One-position momentum bot with drawdown guards."""

    def __init__(self) -> None:
        self.states = {asset: AssetState() for asset in ASSETS}
        self.holding = None        # asset name or None
        self.entry_price = None    # close at the buy decision
        self.cooldown = 0
        self.step = 0

    def decide(self, asset: str, close: float) -> dict:
        state = self.states[asset]
        state.update(close)
        if asset == "ETH":
            self.step += 1
            if self.cooldown > 0:
                self.cooldown -= 1

        if self.holding == asset:
            change = close / self.entry_price - 1.0
            trend_broken = state.edge() < 0
            if change <= STOP_LOSS or change >= TAKE_PROFIT or trend_broken:
                self.holding = None
                self.entry_price = None
                self.cooldown = COOLDOWN_STEPS
                return {"action": "sell", "pct": POSITION_PCT}
            return {"action": "hold"}

        if self.holding is not None or self.cooldown > 0:
            return {"action": "hold"}
        if state.count < WARMUP:
            return {"action": "hold"}

        # Only buy the strongest asset of the three right now.
        edges = {name: s.edge() for name, s in self.states.items()
                 if s.count >= WARMUP}
        if not edges or max(edges, key=edges.get) != asset:
            return {"action": "hold"}
        if state.edge() >= ENTRY_EDGE:
            self.holding = asset
            self.entry_price = close
            return {"action": "buy", "pct": POSITION_PCT}
        return {"action": "hold"}


def main() -> None:
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        candle = json.loads(line)
        asset = candle["asset"]
        close = float(candle["close"])
        decision = bot.decide(asset, close)
        out.write(json.dumps(decision) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
