import pytest


@pytest.fixture(scope="session")
def qt():
    from pet.chat.session_store import close_all_writers
    from PySide6.QtCore import QEvent, QTimer
    from PySide6.QtWidgets import QApplication

    from bluefish.windows import theme

    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(theme(False))
    yield app
    # QTest pumps events without exec(). Release windows before the Windows
    # style and run the decoder's aboutToQuit handler while Qt is still alive.
    app.sendPostedEvents(None, QEvent.DeferredDelete)
    QTimer.singleShot(0, app.quit)
    app.exec()
    assert close_all_writers()


@pytest.fixture
def fish(qt, tmp_path, monkeypatch):
    from PySide6.QtCore import QEvent, Qt

    from bluefish.app import Companion

    monkeypatch.setattr("bluefish.app.SecretStore.get", lambda *_: "")
    pet = Companion(tmp_path, tray=False)
    for widget in (pet.sprite, pet.chat, pet.sprite.bubble):
        widget.setAttribute(Qt.WA_DontShowOnScreen)
    pet.sprite.show()
    yield pet
    pet.chat.hide()
    pet.sprite.hide()
    pet.close()
    for obj in (pet.chat, pet.sprite.bubble, pet.sprite, pet.jobs):
        obj.deleteLater()
    qt.sendPostedEvents(None, QEvent.DeferredDelete)
    qt.processEvents()
