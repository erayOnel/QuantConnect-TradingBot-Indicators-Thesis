from AlgorithmImports import *
from datetime import timedelta

class Options_Trading_Algorithm(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2023, 1, 1)
        self.set_cash(100000)
        self.set_warm_up(90)  

        self.maxHigh = {}
        self.symbols = ["MSFT", "AAPL", "GOOG"]
        self.underlyings = {}

        for ticker in self.symbols:
            eq = self.add_equity(ticker, Resolution.MINUTE)
            eq.set_data_normalization_mode(DataNormalizationMode.RAW)
            self.underlyings[ticker] = eq.symbol

            opt = self.add_option(ticker, Resolution.MINUTE)
            opt.set_filter(lambda universe: universe
                           .strikes(-0.10, 0.10)
                           .expiration(timedelta(days=5), timedelta(days=60)))

            self.maxHigh[eq.symbol] = self.max(eq.symbol, 21, Resolution.DAILY, Field.HIGH)

    def on_data(self, data: Slice):
        if self.time.hour < 15:
            return

        for symbol, indicator in self.maxHigh.items():
            if not indicator.is_ready:
                if self.time.minute == 0:  # Saat başında logla
                    self.debug(f"{self.time} - Indicator not ready for {symbol}")
                return

        for ticker, symbol in self.underlyings.items():
            price = self.securities[symbol].close
            max_high = self.maxHigh[symbol].current.value

            if price > max_high * 0.95 and symbol in data.option_chains:
                chain = data.option_chains[symbol]
                self.debug(f"{self.time} - BUY SIGNAL for {symbol}, Contracts: {len(chain)}")
                self.buy_call(chain, symbol)

    def buy_call(self, chain: OptionChain, underlying: Symbol):
        if not chain:
            return

        expiries = sorted(set(x.expiry for x in chain))[-3:]

        for expiry in expiries:
            calls = [x for x in chain if x.expiry == expiry and x.right == OptionRight.CALL]
            if not calls:
                continue

            liquid_calls = sorted(
                [x for x in calls if x.volume > 0 and x.ask_price > 0 and x.bid_price > 0],
                key=lambda x: x.volume,
                reverse=True
            )[:5]

            if not liquid_calls:
                continue

            underlying_price = self.securities[underlying].close
            best_call = min(liquid_calls, key=lambda x: abs(x.strike - underlying_price))

            quantity = int(self.portfolio.total_portfolio_value * 0.05 / best_call.ask_price)
            if quantity > 0:
                self.market_order(best_call.symbol, quantity)
                self.debug(f"{self.time} - Bought {quantity} {best_call.symbol}")
                return
