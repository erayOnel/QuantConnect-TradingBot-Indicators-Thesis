from AlgorithmImports import *
import datetime

class Forex_Bollinger_Band(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        pairs = getattr(self, "symbols")
        self.b_bands = {}
        self.charts = {}

        for pair in pairs:
            symbol = self.add_forex(pair, Resolution.DAILY, Market.OANDA).symbol

            self.b_bands[symbol] = self.bb(symbol, 20, 2, MovingAverageType.SIMPLE, Resolution.DAILY)

            chart = Chart(f"Trade Plot {pair}")
            chart.add_series(Series("Price", SeriesType.LINE, pair))
            chart.add_series(Series("MiddleBand", SeriesType.LINE, pair))
            chart.add_series(Series("UpperBand", SeriesType.LINE, pair))
            chart.add_series(Series("LowerBand", SeriesType.LINE, pair))
            chart.add_series(Series("Buy", SeriesType.SCATTER, pair, Color.GREEN, ScatterMarkerSymbol.TRIANGLE))
            chart.add_series(Series("Sell", SeriesType.SCATTER, pair, Color.RED, ScatterMarkerSymbol.TRIANGLE_DOWN))
            chart.add_series(Series("Liquidate", SeriesType.SCATTER, pair, Color.BLUE, ScatterMarkerSymbol.DIAMOND))
            self.add_chart(chart)
            self.charts[symbol] = chart

    def on_data(self, data: Slice):
        for symbol, bb in self.b_bands.items():
            if not bb.is_ready or symbol not in data:
                continue

            price = data[symbol].price
            chart = self.charts[symbol]

            self.plot(chart.name, "Price", price)
            self.plot(chart.name, "MiddleBand", bb.middle_band.current.value)
            self.plot(chart.name, "UpperBand", bb.upper_band.current.value)
            self.plot(chart.name, "LowerBand", bb.lower_band.current.value)

            holdings = self.portfolio[symbol].is_long

            if not self.portfolio.invested:
                if price < bb.lower_band.current.value:
                    self.set_holdings(symbol, 1)
                    self.plot(chart.name, "Buy", price)
                elif price > bb.upper_band.current.value:
                    self.set_holdings(symbol, -1)
                    self.plot(chart.name, "Sell", price)

            else:
                if holdings and price > bb.middle_band.current.value:
                    self.liquidate(symbol)
                    self.plot(chart.name, "Liquidate", price)
                elif not holdings and price < bb.middle_band.current.value:
                    self.liquidate(symbol)
                    self.plot(chart.name, "Liquidate", price)
