import os
import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / ".cache/upstream"))

import keyring
from keyring.backends.Windows import WinVaultKeyring
from PySide6.QtCore import QLockFile, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from bluefish.app import Companion
from bluefish.paths import ICON
from bluefish.windows import theme


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("BigBlueFish")
    app.setWindowIcon(QIcon(str(ICON)))
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(theme(app.styleHints().colorScheme() == Qt.ColorScheme.Dark))
    keyring.set_keyring(WinVaultKeyring())
    if "--self-test" in sys.argv:
        from bluefish.selftest import verify
        return verify(app)
    root = Path(os.environ["LOCALAPPDATA"]) / "BigBlueFish"
    root.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(root / "active.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, "蓝色大肥鱼", "深深已经在运行，请从系统托盘打开。")
        return 0
    fish = Companion(root)
    app.aboutToQuit.connect(fish.close)
    fish.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
