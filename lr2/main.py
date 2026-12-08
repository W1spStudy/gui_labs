import sys

from PyQt5.QtCore import QObject, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)


class CurrencyModel(QObject):
    valuesChanged = pyqtSignal(float, float, float)

    RUB_PER_USD = 90.0
    RUB_PER_EUR = 98.0

    def set_rubles(self, value):
        self._emit_values(value)

    def set_dollars(self, value):
        self._emit_values(value * self.RUB_PER_USD)

    def set_euros(self, value):
        self._emit_values(value * self.RUB_PER_EUR)

    def _emit_values(self, rubles):
        dollars = rubles / self.RUB_PER_USD
        euros = rubles / self.RUB_PER_EUR
        self.valuesChanged.emit(rubles, dollars, euros)


class CurrencyConverter(QMainWindow):
    MAX_RUBLES = 1_000_000_000

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лабораторная работа 2 — сигналы и слоты")
        self.resize(420, 230)
        self._updating = False
        self.model = CurrencyModel()

        self.rub_input = self._make_input(self.MAX_RUBLES)
        self.usd_input = self._make_input(
            self.MAX_RUBLES / CurrencyModel.RUB_PER_USD
        )
        self.eur_input = self._make_input(
            self.MAX_RUBLES / CurrencyModel.RUB_PER_EUR
        )

        form = QFormLayout()
        form.addRow("Российские рубли (RUB):", self.rub_input)
        form.addRow("Доллары США (USD):", self.usd_input)
        form.addRow("Евро (EUR):", self.eur_input)

        rates_label = QLabel(
            "Учебные фиксированные курсы: "
            f"1 USD = {CurrencyModel.RUB_PER_USD:g} RUB; "
            f"1 EUR = {CurrencyModel.RUB_PER_EUR:g} RUB"
        )
        rates_label.setWordWrap(True)

        instructions = QLabel(
            "Измените любое поле — остальные значения пересчитаются."
        )
        instructions.setWordWrap(True)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(rates_label)
        layout.addWidget(instructions)
        layout.addStretch()

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        self.rub_input.valueChanged.connect(self._on_rubles_changed)
        self.usd_input.valueChanged.connect(self._on_dollars_changed)
        self.eur_input.valueChanged.connect(self._on_euros_changed)
        self.model.valuesChanged.connect(self._display_values)

    @staticmethod
    def _make_input(maximum):
        field = QDoubleSpinBox()
        field.setRange(0, maximum)
        field.setDecimals(2)
        field.setSingleStep(1)
        field.setKeyboardTracking(False)
        return field

    def _on_rubles_changed(self, value):
        if self._updating:
            return
        self.model.set_rubles(value)

    def _on_dollars_changed(self, value):
        if self._updating:
            return
        self.model.set_dollars(value)

    def _on_euros_changed(self, value):
        if self._updating:
            return
        self.model.set_euros(value)

    def _display_values(self, rubles, dollars, euros):
        self._updating = True
        try:
            self.rub_input.setValue(rubles)
            self.usd_input.setValue(dollars)
            self.eur_input.setValue(euros)
        finally:
            self._updating = False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CurrencyConverter()
    window.show()
    sys.exit(app.exec_())
