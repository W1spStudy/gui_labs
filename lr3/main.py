import sqlite3
import sys
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QStandardItem, QStandardItemModel
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)


class DatabaseViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лабораторная работа 3 — просмотр SQLite")
        self.resize(1000, 650)

        self._connection = None
        self._database_path = None

        self.tabs = QTabWidget()
        self.master_view = self._make_view()
        self.names_view = self._make_view()
        self.column_view = self._make_view()
        self.table_view = self._make_view()
        self.schema_view = self._make_view()

        self.column_combo = QComboBox()
        self.column_combo.currentIndexChanged.connect(
            lambda _index: self._show_master_column()
        )

        self.table_data_combo = QComboBox()
        self.schema_combo = QComboBox()

        self._build_tabs()
        self._build_menu()
        self.setCentralWidget(self.tabs)
        self.tabs.setEnabled(False)
        self.statusBar().showMessage("Сначала установите соединение с базой данных.")

    @staticmethod
    def _make_view():
        view = QTableView()
        view.setAlternatingRowColors(True)
        view.setSortingEnabled(False)
        view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        view.horizontalHeader().setStretchLastSection(True)
        return view

    def _build_tabs(self):
        self.tabs.addTab(self.master_view, "Tab1 — sqlite_master")
        self.tabs.addTab(self._page_with_button(
            "bt1 — SELECT name FROM sqlite_master",
            self.names_view,
            self._show_names,
            "bt1",
        ), "Tab2 — имена")

        column_page = QWidget()
        column_layout = QVBoxLayout(column_page)
        column_controls = QHBoxLayout()
        column_controls.addWidget(QLabel("Колонка sqlite_master:"))
        column_controls.addWidget(self.column_combo, 1)
        column_layout.addLayout(column_controls)
        column_layout.addWidget(self.column_view, 1)
        self.tabs.addTab(column_page, "Tab3 — выбор колонки")

        self.table_page = QWidget()
        table_layout = QVBoxLayout(self.table_page)
        table_controls = QHBoxLayout()
        table_controls.addWidget(QLabel("Таблица:"))
        table_controls.addWidget(self.table_data_combo, 1)
        self.bt2 = QPushButton("bt2 — показать данные")
        self.bt2.setObjectName("bt2")
        self.bt2.clicked.connect(self._show_selected_table)
        table_controls.addWidget(self.bt2)
        table_layout.addLayout(table_controls)
        table_layout.addWidget(self.table_view, 1)
        self.tabs.addTab(self.table_page, "Tab4 — данные таблицы")

        self.schema_page = QWidget()
        schema_layout = QVBoxLayout(self.schema_page)
        schema_controls = QHBoxLayout()
        schema_controls.addWidget(QLabel("Таблица:"))
        schema_controls.addWidget(self.schema_combo, 1)
        self.bt3 = QPushButton("bt3 — показать структуру")
        self.bt3.setObjectName("bt3")
        self.bt3.clicked.connect(self._show_table_schema)
        schema_controls.addWidget(self.bt3)
        schema_layout.addLayout(schema_controls)
        schema_layout.addWidget(self.schema_view, 1)
        self.tabs.addTab(self.schema_page, "Tab5 — структура")

    @staticmethod
    def _page_with_button(button_text, view, handler, object_name):
        page = QWidget()
        layout = QVBoxLayout(page)
        button = QPushButton(button_text)
        button.setObjectName(object_name)
        button.clicked.connect(handler)
        layout.addWidget(button)
        layout.addWidget(view, 1)
        return page

    def _build_menu(self):
        database_menu = self.menuBar().addMenu("База данных")

        open_action = QAction("Set connection…", self)
        open_action.triggered.connect(
            lambda _checked=False: self._choose_database()
        )
        database_menu.addAction(open_action)

        close_action = QAction("Close connection", self)
        close_action.triggered.connect(
            lambda _checked=False: self._close_connection()
        )
        self._close_action = close_action
        database_menu.addAction(close_action)
        self._close_action.setEnabled(False)

    def _choose_database(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите SQLite-базу данных",
            "",
            "SQLite базы данных (*.db *.sqlite *.sqlite3);;Все файлы (*)",
        )
        if not file_path:
            return

        candidate = None
        try:
            path = Path(file_path).resolve()
            candidate = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
            cursor = candidate.execute("SELECT * FROM sqlite_master")
            master_rows = cursor.fetchall()
            master_columns = [item[0] for item in cursor.description]
            table_rows = candidate.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name"
            ).fetchall()
        except (sqlite3.Error, OSError, ValueError) as error:
            if candidate is not None:
                candidate.close()
            QMessageBox.critical(
                self,
                "Не удалось открыть базу данных",
                f"Проверьте выбранный файл и его доступность.\n\n{error}",
            )
            return

        self._close_connection(show_message=False)
        self._connection = candidate
        self._database_path = path
        self.tabs.setEnabled(True)
        self._close_action.setEnabled(True)

        self._set_table(self.master_view, master_columns, master_rows)
        self._populate_combos(master_columns, [row[0] for row in table_rows])
        self.statusBar().showMessage(f"Соединение: {path}", 5000)

    def _populate_combos(self, columns, table_names):
        self.column_combo.blockSignals(True)
        self.column_combo.clear()
        self.column_combo.addItems(columns)
        self.column_combo.setCurrentIndex(-1)
        self.column_combo.blockSignals(False)

        for combo in (self.table_data_combo, self.schema_combo):
            combo.clear()
            combo.addItems(table_names)

        self._clear_view(self.column_view)
        self._clear_view(self.table_view)
        self._clear_view(self.schema_view)

    def _show_names(self):
        if not self._require_connection():
            return
        try:
            cursor = self._connection.execute("SELECT name FROM sqlite_master")
            self._set_table(
                self.names_view,
                [item[0] for item in cursor.description],
                cursor.fetchall(),
            )
        except sqlite3.Error as error:
            self._show_query_error(error)

    def _show_master_column(self):
        if not self._require_connection():
            return
        column = self.column_combo.currentText()
        if not column:
            self._clear_view(self.column_view)
            return

        try:
            quoted_column = self._quote_identifier(column)
            cursor = self._connection.execute(
                f"SELECT {quoted_column} FROM sqlite_master"
            )
            self._set_table(
                self.column_view,
                [item[0] for item in cursor.description],
                cursor.fetchall(),
            )
        except sqlite3.Error as error:
            self._show_query_error(error)

    def _show_selected_table(self):
        if not self._require_connection():
            return
        table_name = self.table_data_combo.currentText()
        if not table_name:
            self._clear_view(self.table_view)
            QMessageBox.information(
                self,
                "Нет таблицы",
                "В базе нет доступных пользовательских таблиц для просмотра.",
            )
            return

        try:
            quoted_table = self._quote_identifier(table_name)
            cursor = self._connection.execute(f"SELECT * FROM {quoted_table}")
            self._set_table(
                self.table_view,
                [item[0] for item in cursor.description],
                cursor.fetchall(),
            )
            self.tabs.setCurrentWidget(self.table_page)
        except sqlite3.Error as error:
            self._show_query_error(error)

    def _show_table_schema(self):
        if not self._require_connection():
            return
        table_name = self.schema_combo.currentText()
        if not table_name:
            self._clear_view(self.schema_view)
            QMessageBox.information(
                self,
                "Нет таблицы",
                "В базе нет доступных пользовательских таблиц для просмотра.",
            )
            return

        try:
            quoted_table = self._quote_identifier(table_name)
            cursor = self._connection.execute(
                f"PRAGMA table_info({quoted_table})"
            )
            self._set_table(
                self.schema_view,
                [item[0] for item in cursor.description],
                cursor.fetchall(),
            )
            self.tabs.setCurrentWidget(self.schema_page)
        except sqlite3.Error as error:
            self._show_query_error(error)

    @staticmethod
    def _quote_identifier(identifier):
        return '"' + identifier.replace('"', '""') + '"'

    def _set_table(self, view, headers, rows):
        model = QStandardItemModel(len(rows), len(headers), view)
        model.setHorizontalHeaderLabels([str(header) for header in headers])

        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                text = "NULL" if value is None else str(value)
                item = QStandardItem(text)
                item.setEditable(False)
                model.setItem(row_index, column_index, item)

        self._replace_model(view, model)
        view.resizeColumnsToContents()

    def _clear_view(self, view):
        model = QStandardItemModel(0, 0, view)
        self._replace_model(view, model)

    @staticmethod
    def _replace_model(view, model):
        old_model = view.model()
        view.setModel(model)
        if old_model is not None:
            old_model.deleteLater()

    def _require_connection(self):
        if self._connection is not None:
            return True
        QMessageBox.information(
            self,
            "Нет соединения",
            "Сначала выберите файл базы данных через меню «База данных».",
        )
        return False

    def _show_query_error(self, error):
        QMessageBox.critical(
            self,
            "Ошибка запроса",
            f"Не удалось выполнить запрос к базе данных.\n\n{error}",
        )

    def _close_connection(self, show_message=True):
        if self._connection is not None:
            try:
                self._connection.close()
            except sqlite3.Error as error:
                QMessageBox.warning(
                    self,
                    "Ошибка закрытия соединения",
                    f"Не удалось корректно закрыть соединение.\n\n{error}",
                )
            self._connection = None

        self._database_path = None
        self.tabs.setEnabled(False)
        for view in (
            self.master_view,
            self.names_view,
            self.column_view,
            self.table_view,
            self.schema_view,
        ):
            self._clear_view(view)
        self.column_combo.clear()
        self.table_data_combo.clear()
        self.schema_combo.clear()
        self._close_action.setEnabled(False)

        if show_message:
            self.statusBar().showMessage("Соединение закрыто.", 5000)

    def closeEvent(self, event):
        self._close_connection(show_message=False)
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DatabaseViewer()
    window.show()
    sys.exit(app.exec_())
