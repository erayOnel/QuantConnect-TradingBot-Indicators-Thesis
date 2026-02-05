from AlgorithmImports import *
from QuantConnect.DataSource import *


class CBOE_Data_Algorithm(QCAlgorithm):

    def initialize(self) -> None:
        self.set_start_date(2022, 1, 1)
        # self.set_end_date(2018,1,1)
        self.set_cash(100000)

        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol

        self.vix = self.add_data(CBOE, 'VIX', Resolution.DAILY).symbol
        self.vxv = self.add_data(CBOE, 'VIX3M', Resolution.DAILY).symbol


        self.vix_price = self.identity(self.vix, Resolution.DAILY)
        self.vxv_price = self.identity(self.vxv, Resolution.DAILY)
        self.ratio = IndicatorExtensions.over(self.vxv_price, self.vix_price)


        self.plot_indicator("Ratio", self.ratio)
        self.plot_indicator("Data", self.vix_price, self.vxv_price)


        history = self.history(CBOE, self.vix, 60, Resolution.DAILY)
        self.debug(f"We got {len(history.index)} items from our history request")

    def on_data(self, slice: Slice) -> None:
        if not (self.vix_price.is_ready and self.vxv_price.is_ready and self.ratio.is_ready):
            return

        
        if not self.portfolio.invested and self.ratio.current.value > 1:
            self.market_order(self.spy, 100)
    
        elif self.ratio.current.value < 1:
            self.liquidate()