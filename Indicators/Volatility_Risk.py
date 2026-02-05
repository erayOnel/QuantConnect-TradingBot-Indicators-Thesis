from AlgorithmImports import *
import datetime


class Volatility_Risk_Premium_Effect(QCAlgorithm):

    def initialize(self):
        self.debug(">> Initialize called")
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setStartDate)
        self.set_cash(100000)

        tickers = getattr(self, "symbols")
        self.underlying = {}
        self.last_day = {}
        self.leverage = 5

        for ticker in tickers:
            eq = self.add_equity(ticker, Resolution.DAILY)
            eq.set_leverage(self.leverage)
            symbol = eq.symbol
            opt = self.add_option(ticker, Resolution.DAILY)
            opt.set_filter(-20, 20, datetime.timedelta(25), datetime.timedelta(35))
            self.underlying[symbol] = {"price_symbol": symbol, "option_chain": opt}
            self.last_day[symbol] = -1

    def on_data(self, data: Slice):
        self.debug(f">>on_data at {self.time}")
        for symbol, info in self.underlying.items():
            if self.time.day == self.last_day[symbol]:
                self.debug(f" already ran for {symbol} on {self.time.date()}")
                continue
            self.last_day[symbol] = self.time.day

            chain = data.option_chains.get_value(symbol)
            if not chain:
                self.debug(f"No chain found for {symbol}")
                continue

            if not self.portfolio[symbol].invested:
                calls = [c for c in chain if c.right == OptionRight.CALL]
                puts = [p for p in chain if p.right == OptionRight.PUT]
                self.debug(f"chains found for {symbol}: {chain is not None}")

                expiries = list(set([p.expiry for p in puts]))
                if not expiries:
                    continue

                target_expiry = min(expiries, key=lambda d: abs((d - self.time).days - 30))

                underlying_price = self.securities[symbol].price
                strikes = list(set([p.strike for p in puts]))

                if not strikes:
                    continue

                atm_strike = min(strikes, key=lambda s: abs(s - underlying_price))
                otm_strike = min(strikes, key=lambda s: abs(s - underlying_price * 0.95))

                atm_call = next((c for c in calls if c.expiry == target_expiry and c.strike == atm_strike), None)
                atm_put = next((p for p in puts if p.expiry == target_expiry and p.strike == atm_strike), None)
                otm_put = next((p for p in puts if p.expiry == target_expiry and p.strike == otm_strike), None)

                if not all([atm_call and atm_put and otm_put]):
                    self.debug("Missing required options contracts")
                    continue
                margin_remain = self.portfolio.margin_remaining
                qty = int(margin_remain / (underlying_price * 100))

                if qty <= 0:
                    continue

                self.sell(atm_call.symbol, qty)
                self.sell(atm_put.symbol, qty)
                self.buy(otm_put.symbol, qty)

                self.set_holdings(symbol, 0.5)

            invested_options = [k for k, v in self.portfolio.items() if v.invested and k.SecurityType == SecurityType.OPTION]

            if len(invested_options) == 1:
                self.liquidate(symbol)
