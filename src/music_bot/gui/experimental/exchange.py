"""The volume exchange: the volume is bought and sold like a share, on a market that is made up.

The money (₵) and the market exist only in this window: nothing real is bought or fetched.
What you hold is the volume: buy a lot and it gets louder, sell one and it gets quieter.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout

from ...core.i18n import t
from .. import theme
from .gadget import GADGET_W, Gadget, pixel_font, tint

EXCHANGE_TICK_MS = 250  # the price moves this often
EXCHANGE_CANDLE_TICKS = 4  # a candle is one second
EXCHANGE_CANDLES = 26  # on the chart
EXCHANGE_START_PRICE = 10.0  # ₵ for 1% of volume
EXCHANGE_START_MONEY = 1000.0
EXCHANGE_LOT = 10  # % of volume in one deal
EXCHANGE_FEE = 0.02  # of every deal
EXCHANGE_SPREAD = 0.01  # buy a bit above the price, sell a bit below
EXCHANGE_CREDIT = 300.0  # how far into debt the broker lets you buy
EXCHANGE_BAILOUT = 200.0  # what the broker gives back after a margin call
EXCHANGE_NEWS_TICKS = (20, 36)  # between two pieces of news
EXCHANGE_ADVICE_TICKS = (14, 26)  # between two pieces of the expert's advice
EXCHANGE_ADVICE_PULL = 0.012  # how hard the market goes against the expert, each tick
EXCHANGE_ADVICE_LASTS = 10  # ticks


@dataclass
class Candle:
    open: float
    high: float
    low: float
    close: float


def news_items() -> list[tuple[str, float]]:
    """Headlines and what they do to the price (a share: -0.2 is a 20% fall)."""
    return [
        (t("The neighbour downstairs is unhappy"), -0.2),
        (t("Quiet hour announced in the building"), -0.15),
        (t("The cat woke up"), -0.08),
        (t("The neighbours left for the weekend"), 0.14),
        (t("A new album is out"), 0.1),
        (t("Headphones got cheaper"), 0.05),
    ]


def deal_cost(price: float, lots: int = 1) -> float:
    """What buying `lots` costs, with the spread and the fee."""
    return price * (1 + EXCHANGE_SPREAD) * EXCHANGE_LOT * lots * (1 + EXCHANGE_FEE)


def deal_income(price: float, lots: int = 1) -> float:
    """What selling `lots` brings, after the spread and the fee."""
    return price * (1 - EXCHANGE_SPREAD) * EXCHANGE_LOT * lots * (1 - EXCHANGE_FEE)


def held_lots(volume: int) -> int:
    """The volume held, in whole lots, for a level set some other way."""
    return max(0, min(100, round(volume / EXCHANGE_LOT) * EXCHANGE_LOT))


def money(value: float) -> str:
    return f"{round(value):,}".replace(",", " ") + "₵"


class Exchange(Gadget):
    """A candle chart, an order book, a tape of deals, news and an expert who is always wrong."""

    NAME = "exchange"

    def __init__(self, seed: int | None = None) -> None:
        super().__init__()
        self.random = random.Random(seed)
        self.price = EXCHANGE_START_PRICE
        self.money = EXCHANGE_START_MONEY
        self.holding = 0  # % of volume owned: the volume itself
        self.candles: list[Candle] = []
        self._candle = Candle(self.price, self.price, self.price, self.price)
        self._ticks = 0
        self.day_open = self.price
        self.book: list[tuple[float, int]] = []  # asks above, bids below
        self.tape: list[tuple[float, int, bool, bool]] = []  # price, %, bought, yours
        self.news = ""
        self._news_in = self.random.randint(*EXCHANGE_NEWS_TICKS)
        self.advice = ""  # "buy" or "sell"
        self._advice_in = self.random.randint(*EXCHANGE_ADVICE_TICKS) // 2
        self._advice_left = 0
        for _ in range(EXCHANGE_CANDLES * EXCHANGE_CANDLE_TICKS):  # a market with a past
            self.tick(quiet=True)
        self._timer = QTimer(self)
        self._timer.setInterval(EXCHANGE_TICK_MS)
        self._timer.timeout.connect(self.tick)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 186, 8, 4)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.buy_button = QPushButton(t("Buy {value}%", value=EXCHANGE_LOT))
        self.buy_button.setObjectName("labAction")
        self.sell_button = QPushButton(t("Sell {value}%", value=EXCHANGE_LOT))
        self.sell_button.setObjectName("labPlain")
        for button in (self.buy_button, self.sell_button):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            row.addWidget(button, stretch=1)
        self.buy_button.clicked.connect(self.buy)
        self.sell_button.clicked.connect(self.sell)
        layout.addLayout(row)

    def hint(self) -> str:
        return t(
            "Buy volume to make it louder, sell it to make it quieter. Every deal takes {fee}%.",
            fee=round(EXCHANGE_FEE * 100),
        )

    # the market

    @property
    def bid(self) -> float:
        return self.price * (1 - EXCHANGE_SPREAD)

    @property
    def ask(self) -> float:
        return self.price * (1 + EXCHANGE_SPREAD)

    @property
    def equity(self) -> float:
        """The money and the volume, if all of it were sold now."""
        return self.money + self.holding / EXCHANGE_LOT * deal_income(self.price)

    def started(self) -> None:
        self.holding = held_lots(self.volume)
        self._timer.start()

    def follow(self, value: int) -> None:
        holding = held_lots(value)
        if holding != self.holding:
            self.holding = holding
            self.update()

    def stopped(self) -> None:
        self._timer.stop()

    def tick(self, *, quiet: bool = False) -> None:
        """The price moves once."""
        rnd = self.random
        drift = 0.03 * math.log(EXCHANGE_START_PRICE / self.price)  # it wanders, then comes back
        if self._advice_left > 0:
            # the market always goes against the expert
            drift += -EXCHANGE_ADVICE_PULL if self.advice == "buy" else EXCHANGE_ADVICE_PULL
            self._advice_left -= 1
        self.price = max(0.5, self.price * math.exp(drift + rnd.gauss(0, 0.014)))
        if not quiet:
            self._news_in -= 1
            if self._news_in <= 0:
                self.break_news()
            self._advice_in -= 1
            if self._advice_in <= 0:
                self.give_advice()
        candle = self._candle
        candle.high = max(candle.high, self.price)
        candle.low = min(candle.low, self.price)
        candle.close = self.price
        self._ticks += 1
        if self._ticks % EXCHANGE_CANDLE_TICKS == 0:
            self.candles = [*self.candles, candle][-EXCHANGE_CANDLES:]
            self._candle = Candle(self.price, self.price, self.price, self.price)
        self.book = [
            (self.ask * (1 + 0.006 * level), rnd.randint(1, 40)) for level in (2, 1, 0)
        ] + [(self.bid * (1 - 0.006 * level), rnd.randint(1, 40)) for level in (0, 1, 2)]
        if rnd.random() < 0.5:
            bought = rnd.random() < 0.5
            self._record(self.ask if bought else self.bid, rnd.randint(1, 15), bought, False)
        if not quiet:
            self._check_margin()
            self.update()

    def break_news(self, index: int | None = None) -> None:
        items = news_items()
        if index is None:
            index = self.random.randrange(len(items))
        headline, move = items[index]
        self.news = headline
        self.price = max(0.5, self.price * (1 + move))
        self._news_in = self.random.randint(*EXCHANGE_NEWS_TICKS)
        self._candle.high = max(self._candle.high, self.price)
        self._candle.low = min(self._candle.low, self.price)
        self._candle.close = self.price
        self.update()

    def give_advice(self, advice: str | None = None) -> None:
        self.advice = advice or self.random.choice(("buy", "sell"))
        self._advice_left = EXCHANGE_ADVICE_LASTS
        self._advice_in = self.random.randint(*EXCHANGE_ADVICE_TICKS)
        self.update()

    def _record(self, price: float, amount: int, bought: bool, yours: bool) -> None:
        self.tape = [(price, amount, bought, yours), *self.tape][:3]

    # the deals

    def buy(self) -> None:
        if self.holding >= 100:
            self.said.emit(t("You own all the volume there is"))
            return
        cost = deal_cost(self.price)
        if self.money - cost < -EXCHANGE_CREDIT:
            self.said.emit(t("The broker says no: not enough money, even on credit"))
            return
        self.money -= cost
        self.holding += EXCHANGE_LOT
        self._record(self.ask, EXCHANGE_LOT, True, True)
        self.said.emit(
            t("Bought {value}% for {cost}", value=EXCHANGE_LOT, cost=money(cost))
            if self.money >= 0
            else t("Bought on credit: {money} in debt", money=money(-self.money))
        )
        self._want(self.holding)
        self.update()

    def sell(self) -> None:
        if self.holding <= 0:
            self.said.emit(t("Nothing to sell: you hold no volume"))
            return
        income = deal_income(self.price)
        self.money += income
        self.holding -= EXCHANGE_LOT
        self._record(self.bid, EXCHANGE_LOT, False, True)
        self.said.emit(t("Sold {value}% for {income}", value=EXCHANGE_LOT, income=money(income)))
        self._want(self.holding)
        self.update()

    def _check_margin(self) -> None:
        """In debt with nothing to cover it: the broker sells all the volume."""
        if self.money >= 0 or self.equity >= 0:
            return
        if self.holding:
            self._record(self.bid, self.holding, False, True)
        self.holding = 0
        self.money = EXCHANGE_BAILOUT
        self.said.emit(
            t(
                "Margin call! The broker sold all your volume and left you {money}",
                money=money(EXCHANGE_BAILOUT),
            )
        )
        self._want(0)

    # drawing

    def advice_text(self) -> str:
        if not self._advice_left or not self.advice:
            return ""
        return t("Expert: BUY!") if self.advice == "buy" else t("Expert: SELL!")

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        green, red = QColor(theme.GREEN), QColor(theme.RED)
        change = (self.price / self.day_open - 1) * 100
        up = change >= 0
        # the header: the price and what you have
        p.setFont(pixel_font(self, 14, QFont.Weight.Black))
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(4, 0, 150, 20), Qt.AlignmentFlag.AlignVCenter, f"dB/₵ {self.price:.2f}")
        p.setPen(green if up else red)
        p.drawText(
            QRectF(118, 0, 80, 20),
            Qt.AlignmentFlag.AlignVCenter,
            f"{'▲' if up else '▼'}{abs(change):.1f}%",
        )
        p.setFont(pixel_font(self, 12, QFont.Weight.DemiBold))
        p.setPen(QColor(theme.TEXT) if self.money >= 0 else red)
        p.drawText(
            QRectF(190, 0, GADGET_W - 194, 20),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            t("Money {money} · yours {value}%", money=money(self.money), value=self.holding),
        )
        self._paint_chart(p, QRectF(4, 24, 290, 126), green, red)
        self._paint_book(p, QRectF(302, 24, GADGET_W - 306, 126), green, red)
        # the news line
        news = QRectF(4, 156, GADGET_W - 8, 22)
        p.setBrush(tint(theme.AMBER, 40))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(news, 6, 6)
        p.setPen(QColor(theme.TEXT))
        p.setFont(pixel_font(self, 12, QFont.Weight.DemiBold))
        p.drawText(
            news.adjusted(8, 0, -8, 0),
            Qt.AlignmentFlag.AlignVCenter,
            "📰 " + (self.news or t("No news yet. Suspicious.")),
        )
        p.end()

    def _paint_chart(self, p: QPainter, area: QRectF, green: QColor, red: QColor) -> None:
        p.setBrush(tint(theme.BG_INPUT, 160))
        p.setPen(QPen(QColor(theme.BORDER), 1))
        p.drawRoundedRect(area, 8, 8)
        candles = [*self.candles, self._candle][-EXCHANGE_CANDLES:]
        if not candles:
            return
        top = max(c.high for c in candles)
        bottom = min(c.low for c in candles)
        span = max(top - bottom, 0.01)
        inner = area.adjusted(6, 8, -6, -8)

        def y(value: float) -> float:
            return inner.bottom() - (value - bottom) / span * inner.height()

        step = inner.width() / EXCHANGE_CANDLES
        for index, candle in enumerate(candles):
            x = inner.left() + (index + 0.5) * step
            color = green if candle.close >= candle.open else red
            p.setPen(QPen(color, 1.2))
            p.drawLine(QPointF(x, y(candle.high)), QPointF(x, y(candle.low)))
            body_top, body_bottom = (
                y(max(candle.open, candle.close)),
                y(min(candle.open, candle.close)),
            )
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(
                QRectF(x - step * 0.32, body_top, step * 0.64, max(1.5, body_bottom - body_top))
            )
        # where the price is now
        p.setPen(QPen(QColor(theme.MUTED), 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(inner.left(), y(self.price)), QPointF(inner.right(), y(self.price)))
        advice = self.advice_text()
        if advice:
            p.setFont(pixel_font(self, 12, QFont.Weight.Bold))
            box = QRectF(area.left() + 8, area.bottom() - 26, 170, 20)
            p.setBrush(QColor(theme.BG_CARD))
            p.setPen(QPen(QColor(theme.ACCENT), 1))
            p.drawRoundedRect(box, 8, 8)
            p.setPen(QColor(theme.TEXT))
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, "🧐 " + advice)

    def _paint_book(self, p: QPainter, area: QRectF, green: QColor, red: QColor) -> None:
        p.setBrush(tint(theme.BG_INPUT, 160))
        p.setPen(QPen(QColor(theme.BORDER), 1))
        p.drawRoundedRect(area, 8, 8)
        p.setFont(pixel_font(self, 11, QFont.Weight.DemiBold))
        row = 12.0
        y = area.top() + 4
        for index, (price, amount) in enumerate(self.book):
            color = red if index < 3 else green
            bar = QRectF(area.right() - 6 - amount * 1.4, y + 1, amount * 1.4, row - 2)
            p.setBrush(tint(color.name(), 50))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(bar)
            p.setPen(color)
            p.drawText(
                QRectF(area.left() + 6, y, 70, row), Qt.AlignmentFlag.AlignVCenter, f"{price:.2f}"
            )
            p.setPen(QColor(theme.MUTED))
            p.drawText(
                QRectF(area.left() + 60, y, area.width() - 68, row),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                f"{amount}%",
            )
            y += row
        y += 4
        p.setPen(QPen(QColor(theme.BORDER), 1))
        p.drawLine(QPointF(area.left() + 6, y - 2), QPointF(area.right() - 6, y - 2))
        for price, amount, bought, yours in self.tape:
            p.setPen(green if bought else red)
            mark = "▲" if bought else "▼"
            who = " " + t("you") if yours else ""
            p.drawText(
                QRectF(area.left() + 6, y, area.width() - 12, row),
                Qt.AlignmentFlag.AlignVCenter,
                f"{mark} {price:.2f} ×{amount}%{who}",
            )
            y += row
