from AlgorithmImports import *
import datetime
import numpy as np


class Net_Current_Value_Effect(QCAlgorithm):

    def initialize(self) -> None:
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        self.universe_settings.leverage = 3
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.FundamentalFunction)
        self.settings.minimum_order_margin_portfolio_percentage = 0.0
        self.settings.daily_precise_end_time = False

        self.Fundamental_count: int = 3000
        self.Market: str = "usa"
        self.Country_id: str = "USA"
        self.Fin_sector_code: int = 103
        self.Ncav_threshold: float = 1.5

        self.long_symbols: List[Symbol] = []

        self.rebalance_month: int = 7
        self.selection_flag: bool = True

        self.exchange: Symbol = self.add_equity("SPY", Resolution.DAILY).symbol
        self.schedule.on(self.date_rules.month_start(self.exchange), self.time_rules.after_market_open(self.exchange),
                         self.Selection)

    def FundamentalFunction(self, fundamental: List[Fundamental]) -> List[Symbol]:
        if not self.selection_flag:
            return self.long_symbols

        filtered: List[Fundamental] = [f for f in fundamental if f.has_fundamental_data
                                       and f.market == self.Market
                                       and f.company_reference.country_id == self.Country_id
                                       and f.asset_classification.morningstar_sector_code != self.Fin_sector_code
                                       and not np.isnan(f.earning_reports.basic_average_shares.twelve_months)
                                       and f.earning_reports.basic_average_shares.twelve_months != 0
                                       and not np.isnan(f.market_cap)
                                       and f.market_cap != 0
                                       and not np.isnan(f.valuation_ratios.working_capital_per_share)
                                       and f.valuation_ratios.working_capital_per_share != 0
                                       ]

        sorted_by_market_cap: List[Fundamental] = sorted(filtered, key=lambda f: f.market_cap, reverse=True)[
                                                  :self.Fundamental_count]

        self.long_symbols = [x.symbol for x in sorted_by_market_cap
                             if ((
                                             x.valuation_ratios.working_capital_per_share * x.earning_reports.basic_average_shares.twelve_months) / x.market_cap) > self.Ncav_threshold]

        return self.long_symbols

    def on_data(self, slice: Slice) -> None:
        if not self.selection_flag:
            return
        self.selection_flag = False

        portfolio: List[PortfolioTarget] = [PortfolioTarget(symbol, 1 / len(self.long_symbols)) for symbol in
                                            self.long_symbols if
                                            slice.contains_key(symbol) and slice[symbol] is not None]

        self.set_holdings(portfolio, True)
        # self.long_symbols.clear()

    def Selection(self) -> None:
        if self.time.month == self.rebalance_month:
            self.selection_flag = True

    def on_securities_changed(self, changes: SecurityChanges) -> None:
        for security in changes.added_securities:
            security.set_fee_model(CustomFeeModel())


class CustomFeeModel(FeeModel):
    def get_order_fee(self, parameters: OrderFeeParameters) -> OrderFee:
        fee: float = parameters.security.price * parameters.order.absolute_quantity * 0.00005
        return OrderFee(CashAmount(fee, "USD"))

