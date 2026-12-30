"""Commit related story choices together, restoring previous values on failure."""

from PySide6.QtCore import QSettings


def store_setting(settings: QSettings, key: str, value) -> bool:
    return store_settings(settings, {key: value})


def store_settings(settings: QSettings, changes: dict) -> bool:
    # QSettings keeps its first error for life. Use a fresh handle for each retry.
    store = QSettings(settings.fileName(), settings.format())
    previous = {key: store.value(key) for key in changes}

    def apply(values):
        for key, value in values.items():
            if value is None:
                store.remove(key)
            else:
                store.setValue(key, value)

    apply(changes)
    store.sync()
    if store.status() == QSettings.NoError:
        return True
    # Handles for the same file share unflushed values.
    apply(previous)
    return False
