from AlgorithmImports import *
import numpy as np
import itertools as it
from pandas.core.frame import DataFrame


class Pairs_Trading(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        # kucuk marketleri buyuk yap, buyukleri kucuk
        self.Market: Symbol = self.add_equity("SPY", Resolution.DAILY).symbol

        self.history_price: Dict[Symbol, RollingWindow] = {}
        self.period: int = 12 * 21
        self.leverage: int = 5
        self.min_share_price: float = 5.
        self.selection_month: int = 6

        self.max_traded_pairs: int = 5
        self.traded_pairs: List = []
        self.traded_quantity: Dict = {}

        self.sorted_pairs: List = []

        self.fundamental_count: int = 500
        self.fundamental_sorting_key = lambda x: x.dollar_volume

        self.month: int = 6
        self.selection_flag: bool = True
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.FundamentalSelectionFunction)
        self.settings.minimum_order_margin_portfolio_percentage = 0.
        self.settings.daily_precise_end_time = False
        self.schedule.on(self.date_rules.month_start(self.Market), self.time_rules.after_market_open(self.Market),
                         self.Selection)

    def on_securities_changed(self, changes: SecurityChanges) -> None:
        for security in changes.added_securities:
            security.set_fee_model(CustomFeeModel())
            security.set_leverage(self.leverage)

        for security in changes.removed_securities:
            symbol: Symbol = security.symbol
            if symbol in self.history_price:
                del self.history_price[symbol]

        symbols: List[Symbol] = [x for x in self.history_price.keys() if x != self.Market]
        self.symbol_pairs = list(it.combinations(symbols, 2))

        distances: Dict = {}
        for pair in self.symbol_pairs:
            if self.history_price[pair[0]].is_ready and self.history_price[pair[1]].is_ready:
                distances[pair] = self.Distance(self.history_price[pair[0]], self.history_price[pair[1]])

        if len(distances) != 0:
            self.sorted_pairs = [x[0] for x in sorted(distances.items(), key=lambda x: x[1])[:20]]

        self.liquidate()
        self.traded_pairs.clear()
        self.traded_quantity.clear()

    def FundamentalSelectionFunction(self, fundamental: List[Fundamental]) -> List[Symbol]:
        for stock in fundamental:
            symbol: Symbol = stock.symbol

            if symbol in self.history_price:
                self.history_price[symbol].add(stock.adjusted_price)

        # deepseekden duzelt
        if not self.selection_flag:
            return self.selected_symbols
        self.selection_flag = False

        selected: List[Fundamental] = [x for x in fundamental if
                                       x.has_fundamental_data and x.price > self.min_share_price and x.market == "usa"]

        if len(selected) > self.fundamental_count:
            selected = [x for x in
                        sorted(selected, key=self.fundamental_sorting_key, reverse=True)[:self.fundamental_count]]

        for stock in selected:
            symbol = stock.symbol

            if symbol in self.history_price:
                continue

            self.history_price[symbol] = RollingWindow[float](self.period)
            History = self.history(symbol, self.period, Resolution.DAILY)

            if History.empty:
                self.log(f"Not enough data for {symbol} yet")
                continue

            closes = History["close"].tolist()
            for close in reversed(closes):
                self.history_price[symbol].add(close)
            # closes: Series = history.loc[symbol].candlestick.close

        self.selected_symbols = [x.symbol for x in selected if self.history_price[x.symbol].is_ready]
        return self.selected_symbols

    def on_data(self, data: Slice) -> None:
        if self.sorted_pairs is None:
            return

        pairs_to_remove: List = []

        for pair in self.sorted_pairs:
            price_a: List[float] = list(self.history_price[pair[0]])
            price_b: List[float] = list(self.history_price[pair[1]])
            norm_a: np.ndarray = np.array(price_a) / price_a[-1]
            norm_b: np.ndarray = np.array(price_b) / price_b[-1]

            spread: np.ndarray = norm_a - norm_b
            mean: float = np.mean(spread)
            std: float = np.std(spread)
            actual_spread: float = spread[0]

            traded_portfolio_value: float = self.portfolio.total_portfolio_value / self.max_traded_pairs
            if actual_spread > mean + 2 * std or actual_spread < mean - 2 * std:
                if pair not in self.traded_pairs:
                    if len(self.traded_pairs) < self.max_traded_pairs:
                        symbol_a: Symbol = pair[0]
                        symbol_b: Symbol = pair[1]

                        a_price_norm: float = norm_a[0]
                        b_price_norm: float = norm_b[0]

                        a_price: float = price_a[0]
                        b_price: float = price_b[0]

                        if a_price_norm > b_price_norm:
                            if b_price != 0 and a_price != 0:
                                long_q: float = traded_portfolio_value / b_price
                                short_q: float = -traded_portfolio_value / a_price
                                if (self.securities.contains_key(symbol_a)
                                        and self.securities.contains_key(symbol_b)
                                        and self.securities[symbol_a].price != 0
                                        and self.securities[symbol_a].is_tradable
                                        and self.securities[symbol_b].price != 0
                                        and self.securities[symbol_b].is_tradable):
                                    self.market_order(symbol_a, short_q)
                                    self.market_order(symbol_b, long_q)
                                    self.traded_quantity[pair] = (short_q, long_q)
                                    self.traded_pairs.append(pair)

                        else:
                            if b_price != 0 and a_price != 0:
                                long_q = traded_portfolio_value / a_price
                                short_q = -traded_portfolio_value / b_price
                                if (self.securities.contains_key(symbol_a)
                                        and self.securities.contains_key(symbol_b)
                                        and self.securities[symbol_a].price != 0
                                        and self.securities[symbol_a].is_tradable
                                        and self.securities[symbol_b].price != 0
                                        and self.securities[symbol_b].is_tradable):
                                    self.market_order(symbol_a, long_q)
                                    self.market_order(symbol_b, short_q)

                                    self.traded_quantity[pair] = (long_q, short_q)
                                    self.traded_pairs.append(pair)
            else:
                if pair in self.traded_pairs and pair in self.traded_quantity:
                    self.market_order(pair[0], -self.traded_quantity[pair][0])
                    self.market_order(pair[1], -self.traded_quantity[pair][1])
                    pairs_to_remove.append(pair)

        for pair in pairs_to_remove:
            self.traded_pairs.remove(pair)
            del self.traded_quantity[pair]

    def Distance(self, price_a, price_b) -> float:
        price_a = list(price_a)
        price_b = list(price_b)

        norm_a: np.ndarray = np.array(price_a) / price_a[-1]
        norm_b: np.ndarray = np.array(price_b) / price_b[-1]
        return sum((norm_a - norm_b) ** 2)

    def Selection(self) -> None:
        if self.month == self.selection_month:
            self.selection_flag = True

        self.month += 1
        if self.month > 12:
            self.month = 1


class CustomFeeModel(FeeModel):
    def GetOrderFee(self, parameters):
        fee = parameters.security.price * parameters.order.absolute_quantity * 0.00005
        return OrderFee(CashAmount(fee, "USD"))
