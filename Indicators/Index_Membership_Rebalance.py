from AlgorithmImports import *
import datetime


class Index_Rebalance(QCAlgorithm):

    def initialize(self):

        self.set_start_date(*self.setStartDate)  # Set Start Date
        self.set_end_date(*self.setEndDate)  # Set End Date
        self.set_cash(100000)  # Set Strategy Cash

        self.add_risk_management(TrailingStopRiskManagementModel(0.05))

        ticker = getattr(self, "symbols")

        for ticker in ticker:
            self.add_equity(ticker, Resolution.HOUR)

        self.change = self.add_data(SPXChange, "change", Resolution.HOUR).symbol

    def on_data(self, data: Slice):
        if self.change in data:
            targets = []
            for ticker in data[self.change].added:
                if ticker in data:
                    targets.append(PortfolioTarget(ticker, 0.1))
            for ticker in data[self.change].removed:
                if ticker in data:
                    targets.append(PortfolioTarget(ticker, -0.05))
            self.set_holdings(targets)


class SPXChange(PythonData):

    def get_source(self, config, date, isLive):
        source = "https://www.dropbox.com/scl/fi/coa6frnvy2fazjrebcq3t/SPYChanges.csv?rlkey=4fm2qereslsx67w1le1acpy3b&e=2&dl=1"
        return SubscriptionDataSource(source, SubscriptionTransportMedium.REMOTE_FILE);

    def reader(self, config, line, date, isLive):
        if not (line.strip() and line[0].isdigit()):
            return None

        data = line.split(',')
        change = SPXChange()

        try:
            change.Symbol = config.symbol
            change.Time = datetime.datetime.strptime(data[0], '%Y-%m-%d') + datetime.timedelta(hours=10)  #- datetime.timedelta(days=5)

            change.Value = 0
            change["added"] = str(data[1]).split(" ")
            change["removed"] = str(data[2]).split(" ")

        except ValueError:
            return None

        return change
