import sys
from pathlib import Path

from PyQt5.QtCore import QObject, QPointF, QRect, QUrl, QTimer, pyqtProperty, pyqtSignal
from PyQt5.QtQml import QQmlApplicationEngine
from PyQt5.QtQuick import QQuickItem, QQuickWindow
from PyQt5.QtWidgets import QApplication


class Interface(QObject):
    statusChanged = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._status = "Автосохранение будет выполняться каждые 5 секунд."
        self._window = None
        self._canvas = None
        self._save_path = Path(__file__).resolve().parent / "autosave" / "drawing.png"

        self._timer = QTimer(self)
        self._timer.setInterval(5000)
        self._timer.timeout.connect(self._save_canvas)

    @pyqtProperty(str, notify=statusChanged)
    def status(self):
        return self._status

    def _set_status(self, message):
        if message != self._status:
            self._status = message
            self.statusChanged.emit(message)

    def start_auto_save(self, window):
        if not isinstance(window, QQuickWindow):
            raise TypeError("Корневой QML-объект должен быть окном QQuickWindow.")

        canvas = window.findChild(QQuickItem, "paintCanvas")
        if canvas is None:
            raise RuntimeError("В QML не найден Canvas с objectName 'paintCanvas'.")

        self._window = window
        self._canvas = canvas
        self._timer.start()
        self._set_status(
            f"Автосохранение каждые 5 секунд: {self._save_path}"
        )

    def _save_canvas(self):
        if self._window is None or self._canvas is None:
            return

        if not self._window.isExposed():
            self._set_status("Окно не отображается; автосохранение пропущено.")
            return

        image = self._window.grabWindow()
        if image.isNull():
            self._set_status("Не удалось получить изображение окна для сохранения.")
            return

        origin = self._canvas.mapToItem(
            self._window.contentItem(),
            QPointF(0, 0),
        )
        ratio = image.devicePixelRatio()
        canvas_rect = QRect(
            round(origin.x() * ratio),
            round(origin.y() * ratio),
            round(self._canvas.width() * ratio),
            round(self._canvas.height() * ratio),
        ).intersected(image.rect())

        if canvas_rect.isEmpty():
            self._set_status("Область Canvas не попала в снимок окна.")
            return

        canvas_image = image.copy(canvas_rect)
        try:
            self._save_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self._set_status(f"Не удалось создать папку автосохранения: {error}")
            return

        if not canvas_image.save(str(self._save_path), "PNG"):
            self._set_status(f"Не удалось записать файл: {self._save_path}")
            return

        self._set_status(f"Сохранено: {self._save_path}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    interface = Interface()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("_backend", interface)

    qml_path = Path(__file__).resolve().with_name("mainWindow.qml")
    engine.load(QUrl.fromLocalFile(str(qml_path)))

    root_objects = engine.rootObjects()
    if not root_objects:
        print(f"Ошибка: не удалось загрузить QML-файл {qml_path}")
        sys.exit(1)

    root_window = root_objects[0]
    try:
        interface.start_auto_save(root_window)
    except (RuntimeError, TypeError) as error:
        print(f"Ошибка запуска автосохранения: {error}")
        sys.exit(1)

    root_window.show()
    sys.exit(app.exec_())
