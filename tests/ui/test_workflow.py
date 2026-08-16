import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")

from PySide6.QtWidgets import QPushButton
from moconverte.models import Operation
from moconverte.ui.main_window import MainWindow
from moconverte.ui.workflow import WorkflowPage


def test_home_has_six_operations_and_no_account_controls(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.operation_card_count == 6
    assert window.findChild(QPushButton, "loginButton") is None


def test_low_quality_configuration_shows_warning_without_disabling_start(qtbot):
    workflow = WorkflowPage(Operation.COMPRESS_IMAGE)
    qtbot.addWidget(workflow)
    workflow.show()
    workflow.quality_spinbox.setValue(25)
    assert workflow.warning_label.isVisible()
    assert workflow.start_button.isEnabled()
