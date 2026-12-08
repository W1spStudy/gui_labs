import sys

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)


class ImageWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лабораторная работа 1 — QLabel и изображение")
        self.resize(560, 400)
        self._original_pixmap = None

        self.image_label = QLabel("Нажмите кнопку, чтобы показать изображение")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(320, 240)
        self.image_label.setStyleSheet("QLabel { border: 1px solid #999; }")

        self.show_button = QPushButton("Показать изображение")
        self.show_button.clicked.connect(self.show_demo_image)

        self.load_button = QPushButton("Загрузить PNG…")
        self.load_button.clicked.connect(self.load_png)

        self.clear_button = QPushButton("Очистить область")
        self.clear_button.clicked.connect(self.clear_display)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.show_button)
        button_layout.addWidget(self.load_button)
        button_layout.addWidget(self.clear_button)

        layout = QVBoxLayout()
        layout.addWidget(self.image_label, 1)
        layout.addLayout(button_layout)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

    def show_demo_image(self):
        pixmap = QPixmap(480, 270)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        sky = QLinearGradient(0, 0, 0, pixmap.height())
        sky.setColorAt(0, QColor("#83d5f2"))
        sky.setColorAt(1, QColor("#e6f8ff"))
        painter.fillRect(pixmap.rect(), sky)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#ffd45c"))
        painter.drawEllipse(QPointF(370, 75), 38, 38)

        painter.setBrush(QColor("#5eaa72"))
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(0, 235),
                    QPointF(125, 110),
                    QPointF(250, 235),
                ]
            )
        )
        painter.setBrush(QColor("#397d5c"))
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(145, 235),
                    QPointF(315, 95),
                    QPointF(480, 235),
                ]
            )
        )

        painter.setPen(QPen(QColor("#ffffff"), 3))
        painter.drawText(pixmap.rect(), Qt.AlignBottom | Qt.AlignHCenter, "Изображение создано в PyQt")
        painter.end()
        self._set_image(pixmap)

    def load_png(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите PNG-изображение",
            "",
            "PNG-изображения (*.png)",
        )
        if not file_path:
            return

        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            QMessageBox.warning(
                self,
                "Не удалось открыть изображение",
                "Выберите существующий PNG-файл с поддерживаемым изображением.",
            )
            return

        self._set_image(pixmap)

    def clear_display(self):
        self._original_pixmap = None
        self.image_label.setText("Нажмите кнопку или загрузите файл")

    def _set_image(self, pixmap):
        self._original_pixmap = pixmap
        self._update_image()

    def _update_image(self):
        if self._original_pixmap is None:
            return

        available_size = self.image_label.size()
        scaled = self._original_pixmap.scaled(
            available_size,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.image_label.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_image()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageWindow()
    window.show()
    sys.exit(app.exec_())
