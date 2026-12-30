"""An explicit hand-off from a story window to the editable chat draft."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QPushButton, QToolTip


class StoryButton(QPushButton):
    def __init__(self, dialog, text, *, result=QDialog.Rejected):
        super().__init__("带到聊天", dialog)
        self.setAutoDefault(False)
        self.set_story(text)
        self.result = result
        self.share = None
        self.clicked.connect(self.request)

    def set_story(self, text):
        self.story = text
        self.setToolTip("放进聊天草稿，编辑后再发送。\n" + text)
        self.setAccessibleDescription(self.toolTip())

    def request(self):
        if self.share:
            self.share(self)
        else:
            self.finish()

    def finish(self):
        self.window().done(self.result)

    def wait_for_chat(self):
        note = "请等录音、听写或回复结束后，再点一次。"
        QToolTip.showText(self.mapToGlobal(self.rect().topLeft()), note, self)
        self.setFocus(Qt.OtherFocusReason)
