from AlgorithmImports import *
import datetime


class Trailing_Stop_Loss(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*self.setStartDate)
        self.set_end_date(*self.setEndDate)
        self.set_cash(100000)

        tickers = getattr(self, "symbols")

        self.entryTicket = {}
        self.stopMarketTicket = {}
        self.entryTime = {}
        self.stopMarketOrderFillTime = {}
        self.highestPrice = {}
        self.period = datetime.timedelta(days=30)

        weight = 1 / len(tickers)

        for ticker in tickers:
            sym = self.add_equity(ticker, Resolution.HOUR).symbol

            self.entryTicket[sym] = None
            self.stopMarketTicket[sym] = None
            self.entryTime[sym] = datetime.datetime.min
            self.stopMarketOrderFillTime[sym] = datetime.datetime.min
            self.highestPrice[sym] = 0

        self.set_benchmark(tickers[0])
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)

    def on_data(self, data: Slice):

        for sym in list(self.entryTicket.keys()):
            if (self.time - self.stopMarketOrderFillTime[sym]).days < 30:
                continue

            price = self.securities[sym].price

            if not self.portfolio[sym].invested and not self.transactions.get_open_orders(sym):
                qty = self.calculate_order_quantity(sym, 1 / len(self.entryTicket))
                self.entryTicket[sym] = self.limit_order(sym, qty, price, f"Entry{sym}")
                self.entryTime[sym] = self.time
            # move limit price if is not filled after 1 day
            ticket = self.entryTicket[sym]
            if ticket is not None and (self.time - self.entryTime[sym]).days > 1 and ticket.status != OrderStatus.FILLED:
                self.entryTime[sym] = self.time
                upd = UpdateOrderFields()
                upd.limit_price = price
                ticket.update(upd)

            stopTicket = self.stopMarketTicket[sym]
            if self.stopMarketTicket is not None and self.portfolio[sym].invested:
                if price > self.highestPrice[sym]:
                    self.highestPrice[sym] = price
                    upd = UpdateOrderFields()
                    upd.stop_price = price * 0.95
                    stopTicket.update(upd)

    def on_order_event(self, orderEvent: OrderEvent):
        sym = orderEvent.symbol
        if sym in self.entryTicket and self.entryTicket[sym] is not None and orderEvent.order_id == self.entryTicket[sym].order_id and orderEvent.status == OrderStatus.FILLED:
            avgPrice = orderEvent.fill_price
            # send stop loss order if entry limit order is filled
            qty = -self.entryTicket[sym].quantity
            self.stopMarketTicket[sym] = self.stop_market_order(sym, qty, avgPrice * 0.95)

        if sym in self.stopMarketTicket and self.stopMarketTicket[sym] is not None and orderEvent.order_id == self.stopMarketTicket[sym].order_id and orderEvent.status == OrderStatus.FILLED:
            self.stopMarketOrderFillTime[sym] = self.time
            self.highestPrice[sym] = 0
