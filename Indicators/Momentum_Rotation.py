from AlgorithmImports import *
import datetime


class Momentum_Asset_Allocation(QCAlgorithm):

    def initialize(self) -> None:
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        period: int = 12 * 21
        self.traded_count: int = 3
        symbols = getattr(self, "symbols")

        self.set_warm_up(period, Resolution.DAILY)

        self.rocDict = {}

        for ticker in symbols:
            self.add_equity(ticker, Resolution.DAILY)
            self.rocDict[ticker] = self.roc(ticker, period, Resolution.DAILY)

        self.lastRebalanceMonth = -1

    def on_data(self, data: Slice):
        # self.debug(f"Warming up: {self.is_warming_up}")

        if self.time.day != 1:
            return

        if self.time.month == self.lastRebalanceMonth:
            return

        self.lastRebalanceMonth = self.time.month

        momentum_ready = {sym: roc for sym, roc in self.rocDict.items() if
                          roc.is_ready and data.contains_key(sym) and data[sym] is not None}

        for sym, roc in self.rocDict.items():
            self.debug(f"{sym} ROC Ready: {roc.is_ready}")

        ranked = sorted(momentum_ready.items(), key=lambda kv: kv[1].current.value, reverse=True)

        longSymbols = [kv[0] for kv in ranked][:self.traded_count]

        # self.debug(f"Ranked count: {len(ranked)}")
        # self.debug(f"Selected symbols: {longSymbols}")

        for holding in list(self.portfolio.values()):
            if holding.invested and holding.symbol.value not in longSymbols:
                self.liquidate(holding.symbol)

        if longSymbols:
            weight = 1 / len(longSymbols)
            for sym in longSymbols:
                self.set_holdings(sym, weight)

        # self.debug(f"Time: {self.time}, Warming Up: {self.is_warming_up}")
        # self.debug(f"Rebalance month check: {self.time.month} vs {self.lastRebalanceMonth}")
        # self.debug(f"ROC ready assets: {[sym for sym, roc in self.rocDict.items() if roc.is_ready]}")
        # self.debug(f"Ranked assets: {ranked}")
        # self.debug(f"Selected long symbols: {longSymbols}")
