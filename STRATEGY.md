# Strategy

One-position EMA momentum on ETH, SOL and RAY quoted in BTC. The bot warms up for 40 candles per asset, then buys 40% of holdings in the strongest asset only when its 8-candle EMA clears its 32-candle EMA by 0.5%. It exits on a -3% stop, a +6% take-profit, or when the EMA edge turns negative, then cools down for 8 steps. Because the score is final BTC times one minus the worst drawdown, the bot trades rarely, never holds more than one asset, and keeps 60% in BTC at all times.
