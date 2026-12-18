from threading import Event, Thread

from PySide6.QtCore import QObject, Qt, Signal, Slot


class Jobs(QObject):
    """Deliver worker callbacks on the Qt thread, ignoring cancelled results."""

    delivered = Signal(object, object, object)

    def __init__(self):
        super().__init__()
        self.delivered.connect(self._deliver, Qt.QueuedConnection)
        self.active = {}

    @Slot(object, object, object)
    def _deliver(self, token, callback, value):
        if not token.is_set():
            callback(value)

    def cancel(self, name):
        token = self.active.pop(name, None)
        if token:
            token.set()

    def run(self, name, work, done, error, progress=None):
        self.cancel(name)
        token = self.active[name] = Event()

        def send(callback, value):
            if not token.is_set():
                self.delivered.emit(token, callback, value)

        def run():
            try:
                result = work(token, lambda value: send(progress, value))
            except Exception as exc:  # noqa: BLE001 - worker failures belong to the Qt error callback
                send(error, exc)
            else:
                send(done, result)

        Thread(target=run, name=name, daemon=True).start()

    def close(self):
        for name in list(self.active):
            self.cancel(name)
