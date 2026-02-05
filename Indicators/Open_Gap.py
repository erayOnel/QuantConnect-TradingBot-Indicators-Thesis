from AlgorithmImports import *
import datetime


class Open_Gap_Strategy(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        tickers = getattr(self, "symbols")
        self.rolling_windows = {}

        for ticker in tickers:
            symbol = self.add_equity(ticker, Resolution.MINUTE).symbol

            self.rolling_windows[symbol] = RollingWindow[TradeBar](2)

            consolidator = TradeBarConsolidator(datetime.timedelta(days=1))
            self.subscription_manager.add_consolidator(symbol, consolidator)
            consolidator.data_consolidated += self.__make__handler(symbol)

            self.schedule.on(self.date_rules.every_day(symbol), self.time_rules.before_market_close(symbol, 15), lambda sym = symbol: self.ExitPositions(sym))

    def __make__handler(self, symbol):
        return lambda  sender, bar: self.rolling_windows[symbol].add(bar)

    def on_data(self, data: Slice):
        for symbol, window in self.rolling_windows.items():
            if not window.is_ready:
                continue

            if not data .contains_key(symbol) or data[symbol] is None:
                continue

            if not (self.time.hour == 9 and self.time.minute == 31):
                continue

            open_price = data[symbol].open
            prev_close = window[0].close

            if open_price >= 1.01 * prev_close:
                self.set_holdings(symbol, -1)
            elif open_price <= 0.99 * prev_close:
                self.set_holdings(symbol, 1)

    def ExitPositions(self, symbol: Symbol):
        self.liquidate(symbol)





