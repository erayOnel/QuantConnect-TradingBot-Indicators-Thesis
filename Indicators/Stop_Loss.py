from AlgorithmImports import *
import datetime


class Stop_Loss_Algorithm(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        tickers = getattr(self, "symbols")
        self.equities = {}
        self.entryPrice = {}
        self.nextEntryTime = {}
        self.period = datetime.timedelta(days=31)

        for ticker in tickers:
            eq = self.add_equity(ticker, Resolution.DAILY)
            eq.set_data_normalization_mode(DataNormalizationMode.RAW)
            symbol = eq.symbol
            self.equities[ticker] = symbol
            self.entryPrice[symbol] = 0
            self.nextEntryTime[symbol] = self.time +self.period

        self.set_benchmark(self.equities[tickers[0]])
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)

    def on_data(self, data: Slice):
        for ticker, symbol in self.equities.items():
            if not data.contains_key(symbol):
                continue
            bar = data[symbol]
            if bar is None:
                continue

            price = bar.close
            invested = self.portfolio[symbol].invested

            if not invested:
                if self.nextEntryTime[symbol] <= self.time:
                    self.set_holdings(symbol, 1/len(self.equities))
                    self.log(f"Buy {ticker} @ {price}")
                    self.entryPrice[symbol] = price

            else:
                if self.entryPrice[symbol] * 1.1 < price or self.entryPrice[symbol] * 0.9 > price:
                    self.liquidate(symbol)
                    self.log(f"Sell {ticker} @ {price}")
                    self.nextEntryTime[symbol] = self.time + self.period




