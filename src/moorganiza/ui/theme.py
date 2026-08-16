"""Shared visual language for the local desktop application."""

APP_STYLESHEET = """
QWidget { background: #fbfaff; color: #29243a; font-family: "Segoe UI"; font-size: 10.5pt; }
QMainWindow { background: #f6f3ff; }
QFrame#surface, QFrame#operationCard { background: white; border: 1px solid #e8e1f6; border-radius: 14px; }
QFrame#operationCard:hover { border: 2px solid #7445d8; background: #fcfaff; }
QLabel#title { color: #35156f; font-size: 22pt; font-weight: 700; }
QLabel#subtitle { color: #665f75; }
QLabel#warning { color: #9a4e00; background: #fff5df; border: 1px solid #f2ce8d; border-radius: 7px; padding: 7px; }
QPushButton { background: #eee8fa; color: #4a258e; border: 0; border-radius: 8px; padding: 8px 13px; font-weight: 600; }
QPushButton:hover { background: #e2d6f8; }
QPushButton#primaryButton { background: #6d37cf; color: white; }
QPushButton#primaryButton:hover { background: #5727b2; }
QPushButton:disabled { background: #e5e1e9; color: #918a99; }
QLineEdit, QSpinBox, QComboBox, QListWidget { background: white; border: 1px solid #d9d1e7; border-radius: 7px; padding: 6px; }
QListWidget::item { padding: 7px; border-bottom: 1px solid #f0edf5; }
QProgressBar { border: 1px solid #d9d1e7; border-radius: 7px; text-align: center; background: white; }
QProgressBar::chunk { background: #7542d6; border-radius: 6px; }
QTableWidget { background: white; border: 1px solid #e4ddef; border-radius: 8px; gridline-color: #eeeaf4; }
QHeaderView::section { background: #f1ecfb; color: #4b2b8e; border: 0; padding: 7px; font-weight: 600; }
"""
