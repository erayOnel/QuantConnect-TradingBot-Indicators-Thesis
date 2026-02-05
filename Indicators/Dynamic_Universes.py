from AlgorithmImports import *
import datetime
from QuantConnect.Algorithm.Framework.Portfolio import PortfolioTarget


class Dynamic_Universe_Algorithm(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        tickers = getattr(self, "symbols", [])

        self.rebalance_time = datetime.datetime.min
        self.active_stocks = set()
        self.portfolio_targets = []

        self.add_universe(self.coarse_filter, self.fine_filter)
        self.universe_settings.resolution = Resolution.HOUR

    def coarse_filter(self, coarse):
        if self.time <= self.rebalance_time:
            return self.universe.unchanged
        self.rebalance_time = self.time + datetime.timedelta(days=30)

        filtered = [x for x in coarse if x.symbol.value in self.symbols]
        top = sorted(filtered, key=lambda x: x.DollarVolume, reverse=True)
        return [x.symbol for x in top][:200]

    def fine_filter(self, fine):
        filtered = [x for x in fine if x.symbol.value in self.symbols]
        sorted_by_marketcap = sorted(filtered, key = lambda x: x.market_cap)
        return [x.symbol for x in sorted_by_marketcap][:10]

    def on_securities_changed(self, changes):
        for sec in changes.removed_securities:
            self.liquidate(sec.symbol)
            self.active_stocks.discard(sec.symbol)
        for sec in changes.added_securities:
            self.active_stocks.add(sec.symbol)

        if self.active_stocks:
            weight = 1/len(self.active_stocks)
            self.portfolio_targets = [PortfolioTarget(s, weight) for s in self.active_stocks]
        else:
            self.portfolio_targets = []

    def on_data(self, data: Slice):
        if not self.portfolio_targets:
            return
        self.set_holdings(self.portfolio_targets)
        self.portfolio_targets = []

