from AlgorithmImports import *
import datetime
from nltk.sentiment import SentimentIntensityAnalyzer


class Experimental_Twitter_Bot(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2012, 1, 1)
        self.set_end_date(2017, 1, 1)
        self.set_cash(100000)

        self.tsla = self.add_equity("TSLA", Resolution.MINUTE).symbol
        self.musk = self.add_data(MuskTweet, "MUSKTWTS", Resolution.MINUTE).symbol

        self.schedule.on(self.date_rules.every_day(self.tsla), self.time_rules.before_market_close(self.tsla, 15), self.ExitPositions)

    def on_data(self, data):
        if self.musk in data:
            score = data[self.musk].value
            content = data[self.musk].tweet

            if score > 0.5:
                self.set_holdings(self.tsla, 1)
            elif score < -0.5:
                self.set_holdings(self.tsla, -1)

            if abs(score) > 0.5:
                self.log("Score: " + str(score) + ", Tweet: " + content)

    def ExitPositions(self):
        self.liquidate()


class MuskTweet(PythonData):

    SIA = SentimentIntensityAnalyzer()

    def get_source(self, config, date, is_live_mode):
        source = "https://www.dropbox.com/scl/fi/7ff4n6bvzqnpl2r1poayp/MuskTweetsPreProcessed.csv?rlkey=15aamdr7fz8tb38ebosfuao0q&dl=1"
        return SubscriptionDataSource(source, SubscriptionTransportMedium.REMOTE_FILE)

    def reader(self, config, line, date, is_live_mode):
        if not (line.strip() and line[0].isdigit()):
            return None

        data = line.split(",")
        tweet = MuskTweet()

        try:
            tweet.symbol = config.symbol
            tweet.time = datetime.datetime.strptime(data[0], "%Y-%m-%d %H:%M:%S") + datetime.timedelta(minutes = 1)
            content = data[1].lower()

            if "tsla" in content or "tesla" in content:
                tweet.value = self.SIA.polarity_scores(content)["compound"]
            else:
                tweet.value = 0

            tweet["Tweet"] = str(content)

        except ValueError:
            return None

        return tweet
