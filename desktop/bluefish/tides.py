"""Offline stories shared by the pet and its tray menu."""

from datetime import date
from functools import partial

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QMessageBox

from .actions import DIVE, IDLE, LOOK, MOON, PLANE, STAR
from .journal import Journal
from .knock import KNOWN, TAP, KnockCard
from .postcards import CAPTIONS, Postcard
from .postoffice import ROUTES, PostOffice
from .starbook import STARBOOK, StarAlbum, StarBook
from .theater import Theater
from .voyage import Voyage

MAIL = "stories/postoffice/v1"
HINTS = "stories/postoffice/hints"
EXTRAS = "stories/postoffice/extras"
LAMP = "stories/lantern"
ADDRESSES = {"moon": "月亮", "sea": "海底"}
SHOWS = {"moon": MOON, "sea": DIVE}


class Tides:
    def __init__(self, settings, sprite, available, play_show, share_story):
        self.settings = settings
        self.sprite = sprite
        self.available = available
        self.play_show = play_show
        self.share_story = share_story
        self.album = StarAlbum(settings.value(STARBOOK), self._store)
        sprite.dive.share_story = share_story
        try:
            self.mail = PostOffice.loads(settings.value(MAIL))
        except ValueError:
            self.mail = None  # Preserve the unknown record until the user explicitly clears it.
        sprite.looked_around.connect(self.hint)

    def _store(self, key, value):
        # QSettings remembers the first error for the lifetime of the instance.
        store = QSettings(self.settings.fileName(), self.settings.format())
        previous = store.value(key)
        if value is None:
            store.remove(key)
        else:
            store.setValue(key, value)
        store.sync()
        if store.status() != QSettings.NoError:
            if previous is None:
                store.remove(key)
            else:
                store.setValue(key, previous)
            return False
        return True

    def _save(self, new, *, silent=False):
        if not self._store(MAIL, None if new == PostOffice() else new.dumps()):
            if not silent:
                QMessageBox.warning(self.sprite, "潮汐邮局", "进度没能保存。请检查设置文件是否可写，再试一次。")
            return False
        self.mail = new
        return True

    @property
    def received(self):
        return self.mail.received if self.mail else frozenset()

    @property
    def lamp(self):
        choice = self.settings.value(LAMP, "")
        if choice == "hat":
            return "hat" if "sea" in self.received else "star"
        if choice == "fish":
            return self.sprite.dive.saved or "star"
        return "star" if choice == "star" else ""

    def hang(self, kind):
        choice = "fish" if kind in ("partial", "complete") else kind
        if not self._store(LAMP, choice or None):
            return False
        if self.sprite.action == STAR:
            self.sprite.keepsake = ""
            self.sprite.update()
        return True

    def hint(self):
        if not self.mail or not self.settings.value(HINTS, True, bool) or self.sprite.passthrough:
            return
        new = self.mail.hint(date.today())
        if new != self.mail and self.available() and self._save(new, silent=True):
            self.sprite.envelope = True
            self.sprite.update()

    def send(self, route):
        if not self.mail:
            return
        new = self.mail.send(route, date.today())
        if new == self.mail or not self._save(new):
            return
        # Popups keep focus while their triggered callback is running.
        QTimer.singleShot(0, self.sprite, partial(self._fly, new))

    def _fly(self, letter):
        if self.mail != letter or not self.available():
            return
        sprite = self.sprite
        sprite.play(PLANE if PLANE in sprite.paths else IDLE)
        sprite.mailing = True
        sprite.say("地址就写……抬头？" if letter.pending == "moon" else "飞机会游泳吗？……先寄了再说。")

    def keepsake(self, name):
        if self.settings.value(EXTRAS, True, bool):
            if name == STAR and not self.sprite.calm:
                return self.lamp
            for route in self.received:
                if SHOWS[route] == name:
                    return route
        return ""

    def read(self, route, *, opening=False):
        QTimer.singleShot(0, self.sprite, partial(self._open, route, opening))

    def _open(self, route, opening):
        if not self.mail:
            return
        after = self.mail.receive(route, date.today()) if opening else self.mail
        if route not in after.received or (opening and after == self.mail):
            return
        name = SHOWS[route]
        can_play = (self.settings.value(EXTRAS, True, bool) and name in self.sprite.paths
                    and self.available())
        card = Postcard(route, len(after.received) == 2, can_play, self.sprite)
        card.to_chat.share = self.share_story
        card.finished.connect(card.deleteLater)
        card.play_requested.connect(lambda: QTimer.singleShot(0, self.sprite, partial(self._revisit, route)))
        card.open()
        if opening:
            self.sprite.envelope = False
            self.sprite.update()
            if not self._save(after):
                card.close()

    def _revisit(self, route):
        if route in self.received and self.available():
            self.play_show(SHOWS[route])

    def clear(self):
        answer = QMessageBox.question(
            self.sprite, "清空潮汐邮局", "删除在途信和收好的回信？以后可以重新寄。"
            "\n聊天、记忆、暗号和小画都会保留。", QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes and self._save(PostOffice()):
            self.sprite.envelope = False
            self.sprite.keepsake = ""
            self.sprite.update()

    def knock(self, *, card=False):
        hat = "sea" in self.received
        if (not card and not self.sprite.passthrough and self.available()
                and {TAP, LOOK}.issubset(self.sprite.paths)):
            self.sprite.knock.start(hat)
        else:
            panel = KnockCard(self.settings, hat, self.sprite)
            panel.to_chat.share = self.share_story
            panel.exec()
            panel.deleteLater()

    def theater(self, *, second=False, stars=False):
        play = Theater(self.received, self.settings.value(KNOWN, False, bool),
                       self.sprite.dive.saved, self.sprite, lamp=self.lamp, second=second,
                       stars=stars, album=self.album)
        play.to_chat.share = self.share_story
        play.exec()
        card = play.open_card
        play.deleteLater()
        if card:
            self.starbook(card)
        elif play.open_voyage:
            self.voyage()

    def starbook(self, card=None):
        book = StarBook(self.album, card, self.sprite)
        book.to_chat.share = self.share_story
        book.exec()
        selected = book.sail_card
        book.deleteLater()
        if selected:
            self.voyage(selected)

    def voyage(self, card=None):
        play = Voyage(card, "sea" in self.received, self.sprite)
        play.to_chat.share = self.share_story
        play.exec()
        play.deleteLater()

    def journal(self):
        dive = self.sprite.dive
        book = Journal(self.sprite, "sea" in self.received, dive.saved, self.lamp, self.hang)
        for route in ROUTES:
            if route in self.received:
                book.add_entry(route, CAPTIONS[route][0], partial(self.read, route))
        if self.settings.value(KNOWN, False, bool):
            book.add_entry("whale", "再敲敲海面", partial(self.knock, card=True))
        if dive.saved:
            title = "缺尾巴的小鱼" if dive.saved == "partial" else "珊瑚尾小鱼"
            book.add_entry(dive.saved, title, partial(dive.review, self.sprite))
        if self.album.cards:
            book.add_entry("stars", f"星图册 · {len(self.album.cards)} 张", self.starbook)
        book.add_action("看看海底", self.theater)
        book.add_action("雾里那一盏", partial(self.theater, second=True))
        book.add_action("捞星星", partial(self.theater, stars=True))
        book.add_action("星潮夜航", self.voyage, primary=True)
        if not self.mail:
            book.mail_status("暂时读不懂信件，原信件已保留。")
        elif self.mail.pending:
            route = self.mail.pending
            if self.mail.ready(date.today()):
                book.mail_status("有一封回信，等你拆开。", partial(self.read, route, opening=True))
            else:
                book.mail_status(f"纸飞机正飞往{ADDRESSES[route]}，明天起可以拆信。")
        elif self.received != set(ROUTES):
            book.addresses([(label, partial(self.send, route))
                            for route, label in zip(ROUTES, ("寄给月亮", "寄到海底"))
                            if route not in self.received])
        book.exec()
        book.deleteLater()
        if book.choice:
            book.choice()

    def _option(self, menu, label, key):
        action = menu.addAction(label)
        action.setCheckable(True)
        action.setChecked(self.settings.value(key, True, bool))

        def change(enabled):
            self.settings.setValue(key, enabled)
            if not enabled:
                if key == HINTS:
                    self.sprite.envelope = False
                else:
                    self.sprite.keepsake = ""
                self.sprite.update()

        action.toggled.connect(change)

    def add_menu(self, menu):
        ready = self.mail and self.mail.ready(date.today())
        post = menu.addMenu("潮汐邮局 · 有回信" if ready else "潮汐邮局")
        if not self.mail:
            post.addAction("暂时读不懂这份存档，原信件已保留").setEnabled(False)
        elif self.mail.pending:
            route = self.mail.pending
            if ready:
                post.addAction("拆开回信 · " + ADDRESSES[route], partial(self.read, route, opening=True))
            else:
                post.addAction(f"飞往{ADDRESSES[route]}，明天起可拆信").setEnabled(False)
        else:
            for route, label in zip(ROUTES, ("寄给月亮", "寄到海底")):
                if route not in self.received:
                    post.addAction(label, partial(self.send, route))
        if self.received:
            saved = post.addMenu("收好的信")
            for route in ROUTES:
                if route in self.received:
                    saved.addAction(CAPTIONS[route][0], partial(self.read, route))
        post.addAction("潮汐手账", self.journal)
        post.addSeparator()
        post.addAction("敲敲海面 · 移开再靠近两次", lambda: QTimer.singleShot(0, self.sprite, self.knock))
        if self.settings.value(KNOWN, False, bool):
            post.addAction("这次我来敲", partial(self.knock, card=True))
        post.addSeparator()
        options = post.addMenu("邮局设置")
        self._option(options, "来信时露出信角", HINTS)
        self._option(options, "点播时显示彩蛋", EXTRAS)
        options.addAction("清空邮局…", self.clear).setEnabled(self.mail != PostOffice())
        self.sprite.dive.add_menu(menu, self.sprite)
        menu.addAction("看看海底", self.theater)
