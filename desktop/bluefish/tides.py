"""Offline stories shared by the pet and its tray menu."""

from datetime import date
from functools import partial

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox

from .actions import DIVE, IDLE, LOOK, MOON, PLANE, STAR
from .journal import Journal
from .knock import KNOWN, TAP, KnockCard
from .postcards import CAPTIONS, Postcard
from .postoffice import ROUTES, PostOffice
from .starbook import STARBOOK, StarAlbum, StarBook
from .story_store import store_setting, store_settings
from .theater import Theater
from .voyage import Voyage

MAIL = "stories/postoffice/v1"
HINTS = "stories/postoffice/hints"
EXTRAS = "stories/postoffice/extras"
STAR_HINTS = "stories/starbook/hints"
PENDING_STAR = "stories/starbook/pending"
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
        self.album = StarAlbum(settings.value(STARBOOK), self._store_album)
        sprite.dive.share_story = share_story
        try:
            self.mail = PostOffice.loads(settings.value(MAIL))
        except ValueError:
            self.mail = None  # Preserve the unknown record until the user explicitly clears it.
        sprite.looked_around.connect(self.hint)

    def _store(self, key, value):
        return store_setting(self.settings, key, value)

    def _store_album(self, cards, raw):
        # New cards are always prepended. Removing one must never rearm an older card.
        changes = {STARBOOK: raw}
        if cards[:1] != self.album.cards[:1]:
            newest = bool(cards) and self.album.find(cards[0].route) is None
            enabled = self.settings.value(STAR_HINTS, True, bool)
            changes[PENDING_STAR] = cards[0].route_id if newest and enabled else None
        if not store_settings(self.settings, changes):
            return False
        if self.sprite.star_hint and self.sprite.star_hint not in cards:
            self.sprite.clear_star_hint()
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
        if self.sprite.passthrough or not self.available():
            return
        if self.mail and self.settings.value(HINTS, True, bool):
            new = self.mail.hint(date.today())
            if new != self.mail:
                if self._save(new, silent=True):
                    self.sprite.envelope = True
                    self.sprite.update()
                return
        if not self.album.cards or not self.settings.value(STAR_HINTS, True, bool):
            return
        card = self.album.cards[0]
        if self.settings.value(PENDING_STAR) == card.route_id and self._store(PENDING_STAR, None):
            self.sprite.star_hint = card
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

    def theater(self, *, second=False, stars=False, from_journal=False):
        hint = (not self.sprite.passthrough and not self.sprite.calm and LOOK in self.sprite.paths
                and self.settings.value(STAR_HINTS, True, bool))
        play = Theater(self.received, self.settings.value(KNOWN, False, bool),
                       self.sprite.dive.saved, self.sprite, lamp=self.lamp, second=second,
                       stars=stars, album=self.album, hover_hint=hint)
        play.to_chat.share = self.share_story
        play.exec()
        card, sail = play.open_card, play.open_voyage
        play.deleteLater()
        if card:
            self.starbook(card)
        elif sail:
            self.voyage(from_journal=from_journal)

    def starbook(self, card=None):
        if not self.album.cards or (card and card not in self.album.cards):
            return
        book = StarBook(self.album, card, self.sprite)
        book.to_chat.share = self.share_story
        book.exec()
        selected = book.sail_card
        book.deleteLater()
        if selected:
            self.voyage(selected)

    def voyage(self, card=None, *, from_journal=False):
        back_title = "回到手账" if from_journal else "回到原卡" if card else ""
        play = Voyage(card, "sea" in self.received, self.sprite, back_title=back_title)
        play.to_chat.share = self.share_story
        play.exec()
        if back_title and play.result() == Voyage.Accepted:
            # Leave the modal call stack before revisiting the journal or the same card.
            revisit = self.journal if from_journal else partial(self.starbook, card)
            QTimer.singleShot(0, self.sprite, revisit)
        play.deleteLater()

    def journal(self):
        dive = self.sprite.dive
        book = Journal(self.sprite, "sea" in self.received, dive.saved, self.lamp, self.hang)
        ready = self.mail and self.mail.ready(date.today())
        if ready:
            book.suggest(f"{ADDRESSES[self.mail.pending]}给你回信了。", "拆开回信",
                         partial(self.read, self.mail.pending, opening=True))
        elif self.album.cards:
            latest = self.album.cards[0]
            book.suggest(f"沿着最近收藏的{latest.name}，再去看一次海。", "按图出航",
                         partial(self.voyage, latest, from_journal=True))
        else:
            book.suggest("和小鲸鱼捞三颗星，拼成一张星图。", "去捞星星",
                         partial(self.theater, stars=True, from_journal=True))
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
        book.add_action("看看海底", partial(self.theater, from_journal=True))
        book.add_action("雾里那一盏", partial(self.theater, second=True, from_journal=True))
        book.add_action("捞星星", partial(self.theater, stars=True, from_journal=True))
        book.add_action("星潮夜航", partial(self.voyage, from_journal=True))
        if not self.mail:
            book.mail_status("暂时读不懂信件，原信件已保留。")
        elif self.mail.pending:
            route = self.mail.pending
            if ready:
                book.mail_status("有一封回信，等你拆开。")
            else:
                book.mail_status(f"纸飞机正飞往{ADDRESSES[route]}，明天起可以拆信。")
        elif self.received != set(ROUTES):
            book.addresses([(label, partial(self.send, route))
                            for route, label in zip(ROUTES, ("寄给月亮", "寄到海底"))
                            if route not in self.received])
        else:
            book.mail_status("两封回信都收好了，翻到背面看看吧。")
        book.exec()
        choice = book.choice
        book.deleteLater()
        if choice:
            choice()

    def _option(self, menu, label, key):
        action = menu.addAction(label)
        action.setCheckable(True)
        action.setChecked(self.settings.value(key, True, bool))

        def change(enabled):
            changes = {key: enabled}
            if key == STAR_HINTS and not enabled:
                changes[PENDING_STAR] = None
            if not store_settings(self.settings, changes):
                action.blockSignals(True)
                action.setChecked(not enabled)
                action.blockSignals(False)
                QMessageBox.warning(self.sprite, "邮局设置", "设置没能保存，请检查设置文件是否可写后重试。")
                return
            if not enabled:
                if key == HINTS:
                    self.sprite.envelope = False
                elif key == STAR_HINTS:
                    self.sprite.clear_star_hint()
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
        self._option(options, "悬停时展示新星图", STAR_HINTS)
        self._option(options, "点播时显示彩蛋", EXTRAS)
        options.addAction("清空邮局…", self.clear).setEnabled(self.mail != PostOffice())
        menu.addAction("潮汐手账", self.journal)
        self.sprite.dive.add_menu(menu, self.sprite)
        menu.addAction("看看海底", self.theater)
