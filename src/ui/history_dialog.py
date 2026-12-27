"""Embedded Energy tab: totals, tariff and usage history, one line per plug plus the overall."""
from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import (
    QBoxLayout,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QScrollBar,
    QToolTip,
)

from core.energy_service import EnergyService
from core.store import Store
from ui.charts import LineColors, LineToggles, UsageChart, UsageLine
from ui import tokens as t
from ui.theme import theme
from ui.widgets import cost_line, metric_card
from ui.split_button import SplitButton
from ui.page_layout import ChoiceBox, ControlPage, DecimalBox, panel, text_label
from ui.usage_breakdown import UsageBreakdown


RANGES = ("Today by hour", "This quarter", "Last 12 months", "All time")
RANGE_IDS = ("hours", "quarter", "year", "all")
QUARTER = 1


def fmt_minutes(minutes: int) -> str:
    return f"{minutes // 60} h {minutes % 60:02d} m"


class HistoryPanel(ControlPage):
    def __init__(self, parent, store: Store, energy: EnergyService, colors: LineColors):
        super().__init__(parent)
        theme()
        self._store = store
        self._energy = energy
        energy.changed.connect(self.render_all)
        self._colors = colors
        self._names: dict[str, str] = {}

        self._price = DecimalBox(decimals=4, maximum=1000, value=store.price_per_kwh())
        self._price.setSpecialValueText("Unset")
        self._price.setMinimumWidth(140)
        self._price.setAccessibleName("Tariff per kWh")
        self._price.valueChanged.connect(self._on_price)
        self._name = QLabel("Energy")
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        self._name.setProperty("role", "heading")
        self._name.setWordWrap(True)
        self._detail = QLabel("Scan for plugs in Devices to see their energy.")
        self._detail.setProperty("tone", "muted")
        self._detail.setWordWrap(True)
        header = QHBoxLayout()
        self._device_filter = ChoiceBox()
        self._device_filter.addItem("All plugs", None)
        self._device_filter.setAccessibleName("Energy device filter")
        self._device_filter.setMaximumWidth(280)
        self._device_filter.currentIndexChanged.connect(self.render_all)
        header.addWidget(self._device_filter, 1)
        self._range = ChoiceBox()
        self._range.setMaximumWidth(240)
        self._range.addItems(RANGES)
        self._range.setAccessibleName("History range")
        self._range.setCurrentIndex(QUARTER)
        self._range.currentIndexChanged.connect(self.render_all)
        header.addWidget(self._range, 1)
        header.addStretch()
        split = self._split = SplitButton("Export CSV…")
        self._export = split.main
        self._export.clicked.connect(self._export_csv)
        split.add_action("Copy CSV to clipboard", self._copy_csv)
        header.addWidget(split)
        totals = QHBoxLayout()
        self._today, self._today_cost = metric_card(totals, "Today", "Since midnight")
        self._month, self._month_cost = metric_card(totals, "This month", "Month to date")
        self._runtime, self._runtime_month = metric_card(totals, "On today", "Combined runtime across plugs")
        for index in range(totals.count()):
            totals.itemAt(index).widget().setMinimumHeight(108)
        self._usage = QLabel()
        self._usage.setProperty("tone", "muted")
        self._usage.setWordWrap(True)
        self._summary_error = self._error_label()
        self._history_error = self._error_label()
        self._toggles = LineToggles(colors, include_overall=False)  # the stack is the overall
        self._toggles.changed.connect(self.render_all)
        self._chart = UsageChart()
        self._pan = QScrollBar(Qt.Orientation.Horizontal)
        self._pan.setAccessibleName("Scroll through usage history")
        self._pan.valueChanged.connect(self._chart.set_start)
        self._chart.view_changed.connect(self._sync_pan)
        self._forecast_note = text_label("", "caption")
        self._forecast_note.hide()
        self._empty = QLabel()
        self._empty.setWordWrap(True)
        self._empty.setProperty("tone", "muted")
        layout = self.content
        layout.setSpacing(t.SP_LG)
        layout.addLayout(header)
        layout.addLayout(totals)
        self._coverage = text_label("Waiting for energy readings", "caption")
        status = QHBoxLayout()
        status.addWidget(self._detail, 1)
        status.addWidget(self._coverage)
        layout.addLayout(status)
        layout.addWidget(self._summary_error)
        chart_panel, chart = panel("Usage history")
        chart.addWidget(self._toggles)
        self._chart.setMinimumHeight(220)
        self._chart.setMaximumHeight(260)
        chart.addWidget(self._chart)
        chart.addWidget(self._pan)
        chart.addWidget(self._forecast_note)
        chart.addWidget(self._history_error)
        chart.addWidget(self._empty)
        layout.addWidget(chart_panel)
        self._bottom = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self._bottom.setSpacing(t.SP_LG)
        self._breakdown = UsageBreakdown()
        self._breakdown.setMinimumWidth(0)
        self._breakdown.setMaximumWidth(16777215)
        self._bottom.addWidget(self._breakdown, 1)
        tariff_panel, tariff_layout = panel("Tariff & cost")
        tariff_row = QHBoxLayout()
        tariff = text_label("Rate per kWh")
        tariff.setBuddy(self._price)
        tariff_row.addWidget(tariff, 1)
        tariff_row.addWidget(self._price)
        tariff_layout.addLayout(tariff_row)
        tariff_layout.addWidget(text_label("Set your rate to estimate costs.", "caption"))
        self._cost_today = QLabel("—")
        self._cost_month = QLabel("—")
        for title, value in (("Cost today", self._cost_today), ("This month", self._cost_month)):
            row = QHBoxLayout()
            row.addWidget(text_label(title), 1)
            row.addWidget(value)
            tariff_layout.addLayout(row)
        tariff_layout.addWidget(text_label("Estimates use your saved tariff.", "caption"))
        tariff_layout.addStretch()
        self._bottom.addWidget(tariff_panel, 1)
        layout.addLayout(self._bottom)
        layout.addWidget(self._usage)
        layout.addStretch()
        self.render_all()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._bottom.setDirection(
            QBoxLayout.Direction.TopToBottom if self.viewport().width() < 760 else QBoxLayout.Direction.LeftToRight
        )

    def _choice(self) -> tuple[str, list[str] | None]:
        ip = self._device_filter.currentData()
        return RANGE_IDS[self._range.currentIndex()], [ip] if ip in self._names else None

    def _sync_filter(self) -> None:
        selected = self._device_filter.currentData()
        self._device_filter.blockSignals(True)
        self._device_filter.clear()
        self._device_filter.addItem("All plugs", None)
        for ip, name in self._names.items():
            self._device_filter.addItem(name, ip)
        self._device_filter.setCurrentIndex(max(0, self._device_filter.findData(selected)))
        self._device_filter.blockSignals(False)

    def _error_label(self) -> QLabel:
        label = QLabel()
        label.setProperty("tone", "error")
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.hide()
        return label

    def render_all(self) -> None:
        names = self._energy._plugs.names()
        if names != self._names:
            self._names = names
            self._sync_filter()
        view = self._energy.view(*self._choice())
        self._render_totals(view)
        self._render_history(view)
        self._usage.setText(view["usage"])
        self._detail.setText(view["stored"] if names else "Scan for plugs in Devices to see their energy.")
        self._summary_error.hide()
        self._history_error.setText(view["error"])
        self._history_error.setVisible(bool(view["error"]))
        self._empty.setText(
            "No plugs yet. Scan your network in Devices." if not names
            else "Loading daily history…" if view["loading"] else "No energy data is available yet."
        )
        self._empty.setVisible(not view["known"] and not view["error"])

    def _render_totals(self, view: dict) -> None:
        today, month, count = view["today"], view["month"], view["plugs"]
        partial = view["reporting"] < count
        self._coverage.setText(
            f"Partial · {view['reporting']} of {count} plugs reporting" if partial else f"{count} plugs reporting"
        )
        ip = self._device_filter.currentData()
        shown = {ip: self._names[ip]} if ip in self._names else self._names
        summaries = self._energy._summaries
        self._breakdown.show_usage(shown, {ip: s.today_wh for ip, s in summaries.items()}, self._colors)
        for part, value, note, cost in (
            (today, self._today, self._today_cost, self._cost_today),
            (month, self._month, self._month_cost, self._cost_month),
        ):
            known = part["wh"] is not None
            value.setText(f"{part['wh'] / 1000:.2f} kWh" if known else "—")
            note.setText(
                cost_line(part["wh"], self._price.value(), "Set a tariff below for cost") if known
                else "Waiting for energy readings"
            )
            cost.setText("—" if part["cost"] is None else f"{part['cost']:.2f}")
        known = today["minutes"] is not None
        self._runtime.setText(fmt_minutes(today["minutes"]) if known else "—")
        self._runtime_month.setText(f"This month {fmt_minutes(month['minutes'])}" if known else "This month —")

    def _on_price(self, value: float) -> None:
        self._energy.set_price(value)

    def _copy_csv(self) -> None:
        QGuiApplication.clipboard().setText(self._energy.csv(*self._choice()))
        QToolTip.showText(QCursor.pos(), "Copied to clipboard", self)

    def _export_csv(self) -> None:
        text = self._energy.csv(*self._choice())
        name = f"Energy - {RANGES[self._range.currentIndex()]}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "Export energy history", name, "CSV files (*.csv)")
        if not path:
            return
        try:
            Path(path).write_text(text, encoding="utf-8", newline="")
        except OSError as error:
            self._history_error.setText("Could not save the file. Try another location.")
            self._history_error.setToolTip(str(error))
            self._history_error.show()

    def _render_history(self, view: dict) -> None:
        self._toggles.set_plugs([(line["id"], line["name"]) for line in view["lines"]])
        lines = [
            UsageLine(line["name"], self._colors(line["id"]), line["wh"])
            for line in view["lines"] if self._toggles.shown(line["id"])
        ]
        kind, future = view["kind"], bool(view["note"])
        keys = [
            int(key[:2]) if kind == "hour" else date.fromisoformat(key if kind == "day" else f"{key}-01")
            for key in view["keys"]
        ]
        self._chart.show_lines(lines, keys, kind, view["known"] if future else None)
        self._forecast_note.setText(view["note"])
        self._forecast_note.setVisible(future)
        self._export.setEnabled(bool(view["known"]))

    def _sync_pan(self) -> None:
        """Keep the scroll bar on the chart's window; it is hidden when everything fits."""
        chart = self._chart
        self._pan.blockSignals(True)
        self._pan.setRange(0, chart.max_start())
        self._pan.setPageStep(chart.window_size())
        self._pan.setValue(chart.start())
        self._pan.blockSignals(False)
        self._pan.setVisible(chart.max_start() > 0)
