import os

from PySide6.QtWidgets import QApplication
from app.ui.window import Window


def test_desktop_controls(sim):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    window = Window(sim)
    window.show()
    app.processEvents()
    window.run.click()
    assert window.timer.isActive()
    window.run.click()
    assert not window.timer.isActive()
    window.step_button.click()
    assert sim.minute == 1
    for _ in range(9):
        window.step_button.click()
    assert window.order_status.text() == "Delivered"
    assert not window.run.isEnabled()
    window.reset.click()
    assert sim.minute == 0
    assert window.run.isEnabled()
    window.close()
