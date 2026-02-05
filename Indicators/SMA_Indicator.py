from AlgorithmImports import *
import datetime
import pandas as pd


class SMA_Algorithm(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        self.SMAs = {}
        for symbol in self.symbols:
            equity = self.add_equity(symbol, Resolution.DAILY)
            self.SMAs[symbol] = self.SMA(equity.symbol, 30, Resolution.DAILY)

        self.set_warm_up(max([30 for x in self.symbols]), Resolution.DAILY)

        self.log(f"{self.SMAs}")

    def on_data(self, data: Slice):

        for symbol in self.symbols:
            if not self.SMAs[symbol].is_ready:
                continue

            hist = list(self.History(symbol, datetime.timedelta(days=365), Resolution.DAILY))
            if len(hist) == 0:
                continue

            df = pd.DataFrame({
                'open': [bar.open for bar in hist],
                'high': [bar.high for bar in hist],
                'low': [bar.low for bar in hist]
            })

            price = self.securities[symbol].price

            if price * 1.05 >= df["high"].max() and self.SMAs[symbol].current.value < price:
                if not self.portfolio[symbol].is_long:
                    self.set_holdings(symbol, 1 / len(self.symbols))

            elif price * 0.95 <= df["low"].min() and self.SMAs[symbol].current.value > price:
                if not self.portfolio[symbol].is_short:
                    self.set_holdings(symbol, -1 / len(self.symbols))

            else:
                self.liquidate(symbol)

            # self.plot("Benchmark", f"{symbol}52-High", df["high"].max())
            # self.plot("Benchmark", f"{symbol}52-Low", df["low"].min())
            # self.plot("Benchmark", f"{symbol}SMA", self.SMAs[symbol].current.value)
