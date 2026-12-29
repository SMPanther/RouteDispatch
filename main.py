import logging
import sqlite3
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app.ui.booking import Login
from app.ui.window import Window
from app.utils.config import database_path
from seed import seed_demo


def main():
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
    path = database_path()
    try:
        seed_demo(path)
        login = Login(path)
        if not login.exec():
            return 0
        window = Window(login.session)
    except (OSError, ValueError, sqlite3.Error) as exc:
        logging.exception("Could not open RouteDispatch")
        QMessageBox.critical(
            None, "RouteDispatch", f"Could not open the local demo.\n{exc}"
        )
        return 1
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
