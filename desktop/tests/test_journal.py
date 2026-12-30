from datetime import date, timedelta

import pytest
from PySide6.QtCore import QEvent, QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu, QMessageBox, QPushButton, QSystemTrayIcon

from bluefish.actions import IDLE, STAR
from bluefish.diving import Drawing
from bluefish.journal import Journal
from bluefish.knock import KNOWN, KnockCard
from bluefish.postoffice import PostOffice
from bluefish.starbook import STARBOOK, StarBook, StarCard
from bluefish.theater import Theater
from bluefish.tides import EXTRAS, LAMP, MAIL, Tides
from bluefish.voyage import Voyage


def button(dialog, title):
    return next(b for b in dialog.findChildren(QPushButton) if b.text() == title)


@pytest.fixture
def visit(fish, monkeypatch):
    def open_book(choose=None):
        def view(book):
            book.setAttribute(Qt.WA_DontShowOnScreen)
            book.show()
            opened.append(book)
            if choose:
                choose(book)
            book.close()

        opened = []
        monkeypatch.setattr(Journal, "exec", view)
        menu = QMenu()
        fish.tides.add_menu(menu)
        post = menu.actions()[0].menu()
        next(a for a in post.actions() if a.text() == "潮汐手账").trigger()
        return opened[0]

    return open_book


def test_first_visit_post_and_pending_mail_do_not_reveal_the_reply(fish, visit):
    def send(book):
        assert book.entries.count() == 0 and button(book, "看看海底").isVisible()
        button(book, "寄一封信").menu().actions()[0].trigger()

    visit(send)
    assert fish.tides.mail.pending == "moon"
    book = visit()
    assert book.entries.count() == 0 and "明天" in book.note.text()
    assert fish.tides._save(PostOffice().send("moon", date.today() - timedelta(days=1)))
    book = visit()
    assert not book.entries.count() and button(book, "拆开回信")
    assert not fish.tides.received and not fish.conversation.session.messages


def test_journal_follows_original_collections_and_read_actions(fish, visit, monkeypatch):
    fish.settings.setValue(KNOWN, True)
    fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
    assert fish.tides._save(PostOffice(received=frozenset({"moon"})))
    assert visit().entries.count() == 3
    assert fish.tides._save(PostOffice(received=frozenset({"moon", "sea"})))
    assert visit().entries.count() == 4
    opened = []
    monkeypatch.setattr(KnockCard, "exec", lambda card: opened.append(card.water.hat))
    monkeypatch.setattr(Drawing, "exec", lambda panel: opened.append(panel.to_chat.story))
    visit(lambda book: QTest.keyClick(button(book, "再敲敲海面"), Qt.Key_Space))
    fish.settings.setValue(fish.sprite.dive.DRAWING, "complete")
    visit(lambda book: button(book, "珊瑚尾小鱼").click())
    assert opened[0] is True and "珊瑚色" in opened[1]
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.Yes)
    fish.tides.clear()
    assert visit().entries.count() == 2 and not fish.settings.contains(MAIL)


@pytest.mark.parametrize("record,entries", [
    ('{"received":["sea"],"pending":null}', 3),
    ('{"unknown":1}', 2),
])
def test_reopen_original_mail_without_rewriting_it(fish, visit, record, entries):
    fish.settings.setValue(MAIL, record)
    fish.settings.setValue(KNOWN, True)
    fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
    fish.settings.sync()
    settings = QSettings(fish.settings.fileName(), QSettings.IniFormat)
    fish.tides = Tides(settings, fish.sprite, fish.story_available, fish.play_show, fish.share_story)
    book = visit()
    assert book.entries.count() == entries and settings.value(MAIL) == record
    assert button(book, "缺尾巴的小鱼")


@pytest.mark.parametrize("returning", [False, True])
def test_passthrough_tray_to_fog_drafts_only_once_without_a_key(fish, qt, monkeypatch, returning):
    if returning:
        assert fish.tides._save(PostOffice(received=frozenset({"sea"})))
        fish.settings.setValue(KNOWN, True)
        fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
        assert fish.tides.hang("partial")
    record = fish.settings.value(MAIL)
    fish.sprite.set_passthrough(True)

    class Tray(QMenu):
        def exec(self, point):
            post = next(a.menu() for a in self.actions() if a.text() == "潮汐邮局")
            next(a for a in post.actions() if a.text() == "潮汐手账").trigger()

    def choose(book):
        book.setAttribute(Qt.WA_DontShowOnScreen)
        book.show()
        button(book, "雾里那一盏").click()

    def perform(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        assert "雾里那一盏" in play.windowTitle()
        play.next_button.click()
        if returning:
            play.knock.click()
            play.knock.click()
        else:
            play.next_button.click()
        play.next_button.click()
        if share:
            play.stage.motion.setCurrentTime(play.stage.motion.duration())
            play.to_chat.click()
        else:
            play.reject()

    monkeypatch.setattr("bluefish.app.QMenu", Tray)
    monkeypatch.setattr(Journal, "exec", choose)
    monkeypatch.setattr(Theater, "exec", perform)
    monkeypatch.setattr(fish, "request", lambda *_: pytest.fail("只应打开草稿"))
    monkeypatch.setattr(fish, "preferences", lambda *_: pytest.fail("无需设置 Key"))
    for share in (False, True, False):
        fish.on_tray(QSystemTrayIcon.Context)
        qt.sendPostedEvents(None, QEvent.DeferredDelete)
        assert not fish.sprite.findChildren(Journal) and not fish.sprite.findChildren(Theater)
    draft = fish.chat.draft.toPlainText()
    assert draft.count("雾里那一盏") == 1 and not fish.conversation.session.messages
    if returning:
        assert "暗号" in draft and "还没画完尾巴" in draft
    else:
        assert "纸星灯" in draft and "暗号" not in draft
    assert fish.settings.value(MAIL) == record and fish.sprite.passthrough
    assert not fish.conversation.memory.load() and not fish.recent_shows


def test_try_hang_replace_and_put_away(fish, visit):
    fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
    book = visit(lambda panel: button(panel, "小鱼").click())
    assert book.preview.kind == "partial" and not fish.settings.contains(LAMP)
    assert not any(b.text() == "纸帽" for b in book.shades.buttons())
    visit(lambda panel: panel.hang.click())
    assert fish.tides.lamp == "star"

    def replace(book):
        button(book, "小鱼").click()
        assert book.hang.text() == "换这盏" and fish.tides.lamp == "star"
        assert "纸星灯" in book.feedback.text() and "试灯" in book.preview.accessibleName()
        assert not book.remove.isVisible()
        book.hang.click()
        assert book.hang.isHidden() and book.remove.isVisible()
        assert "已挂起" in book.preview.accessibleName()

    visit(replace)
    fish.settings.sync()
    assert QSettings(fish.settings.fileName(), QSettings.IniFormat).value(LAMP) == "fish"
    assert visit().preview.kind == "partial"
    fish.settings.setValue(fish.sprite.dive.DRAWING, "complete")
    assert visit().preview.kind == "complete"
    visit(lambda panel: panel.remove.click())
    assert not fish.settings.contains(LAMP) and fish.sprite.dive.saved == "complete"


def test_journal_fishing_only_shares_the_finished_route_on_request(fish, visit, monkeypatch):
    draft = fish.chat.draft
    draft.setPlainText("等一颗星")
    fish.sprite.set_passthrough(True)
    assert fish.tides._save(PostOffice(received=frozenset({"sea"})))
    record = fish.settings.value(MAIL)

    def perform(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        pool = play.pool
        assert pool.isVisible() and pool.hat
        pool.setFixedSize(640, 360)
        for p in (QPoint(552, 179), QPoint(198, 82), QPoint(443, 81)):
            QTest.mouseClick(pool, Qt.LeftButton, pos=p)
            pool.motion.setCurrentTime(pool.motion.duration())
        assert draft.toPlainText() == "等一颗星" and not fish.chat.isVisible()
        assert play.to_chat.isVisible()
        fish.busy = True
        play.to_chat.click()
        assert play.isVisible() and draft.toPlainText() == "等一颗星"
        fish.busy = False
        play.to_chat.click()
        assert not play.isVisible()

    monkeypatch.setattr(Theater, "exec", perform)
    visit(lambda book: button(book, "捞星星").click())
    assert draft.toPlainText().startswith("等一颗星\n")
    assert "浪花星、蜜糖星、丁香星" in draft.toPlainText() and "贝壳座" in draft.toPlainText()
    draft.undo()
    assert draft.toPlainText() == "等一颗星"
    assert fish.settings.value(MAIL) == record and fish.sprite.passthrough
    assert not fish.conversation.session.messages and not fish.conversation.memory.load()


def test_mail_status_is_visible_alongside_existing_keepsakes(fish, visit, qt):
    fish.settings.setValue(KNOWN, True)
    assert fish.tides._save(PostOffice().send("sea", date.today() - timedelta(days=1)))

    def inspect(book):
        qt.processEvents()
        assert book.entries.count() == 1 and book.note.isVisible() and "回信" in book.note.text()
        assert button(book, "拆开回信").isVisible()
        assert book.note.geometry().bottom() < button(book, "再敲敲海面").geometry().top()

    visit(inspect)
    assert fish.tides.mail.pending == "sea"


def test_journal_starbook_turns_and_drafts_only_the_current_page(fish, qt, visit, monkeypatch):
    fish.settings.setValue(KNOWN, True)
    fish.settings.setValue(fish.sprite.dive.DRAWING, "complete")
    assert fish.tides._save(PostOffice(received=frozenset({"sea", "moon"})))
    cards = (StarCard((0, 2, 4), date.today(), False), StarCard((4, 1, 3), date.today(), True))
    assert fish.tides.album.save(cards)
    raw = fish.settings.value(STARBOOK)
    draft = fish.chat.draft
    draft.setPlainText("来看这张")
    draft.selectAll()

    def choose(journal):
        qt.processEvents()
        entry = button(journal, "星图册 · 2 张")
        assert journal.entries.count() == 5 and entry.isVisible()
        assert entry.geometry().bottom() < button(journal, "捞星星").geometry().top()
        entry.click()

    def browse(book):
        book.setAttribute(Qt.WA_DontShowOnScreen)
        book.show()
        assert book.view.card == cards[0] and "小鱼座" in book.to_chat.story
        book.previous.click()
        assert "贝壳座" in book.view.accessibleName()
        book.following.click()
        assert book.page.text() == "1 / 2"
        QTest.keyClick(book.following, Qt.Key_Space)
        assert book.page.text() == "2 / 2" and book.view.card == cards[1]
        assert not book.view.grab().isNull() and draft.toPlainText() == "来看这张"
        book.to_chat.click()

    monkeypatch.setattr(StarBook, "exec", browse)
    visit(choose)
    assert draft.toPlainText().startswith("来看这张\n")
    assert "浪花星、蜜糖星、丁香星" in draft.toPlainText() and "小鱼座" not in draft.toPlainText()
    draft.undo()
    assert draft.toPlainText() == "来看这张" and fish.settings.value(STARBOOK) == raw
    assert not fish.conversation.session.messages and not fish.conversation.memory.load()


def test_journal_voyage_needs_no_album_and_can_follow_the_fog(fish, visit, monkeypatch):
    opened = []

    def watch(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        opened.append(play.stage.hat)
        assert play.switch.isVisible()
        play.switch.click()
        assert "风帆座" in play.act.text()
        play.reject()

    def after_fog(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        for _ in range(3):
            play.next_button.click()
        assert not play.sail.isVisible()
        play.stage.motion.setCurrentTime(play.stage.motion.duration())
        assert play.sail.isVisible()
        play.bonus.click()
        assert not play.sail.isVisible()
        play.bonus.click()
        assert not play.sail.isVisible()
        for _ in range(3):
            play.next_button.click()
        play.stage.motion.setCurrentTime(play.stage.motion.duration())
        QTest.keyClick(play.sail, Qt.Key_Space)
        assert not play.isVisible()

    monkeypatch.setattr(Voyage, "exec", watch)
    monkeypatch.setattr(Theater, "exec", after_fog)
    visit(lambda book: button(book, "星潮夜航").click())
    assert fish.tides._save(PostOffice(received=frozenset({"sea"})))
    visit(lambda book: button(book, "雾里那一盏").click())
    assert opened == [False, True] and not fish.settings.contains(STARBOOK)
    assert not fish.chat.draft.toPlainText()


def test_hat_loses_its_source_after_clearing_the_mail(fish, visit, monkeypatch):
    assert fish.tides._save(PostOffice(received=frozenset({"sea"})))

    def choose(book):
        button(book, "纸帽").click()
        book.hang.click()

    visit(choose)
    assert fish.tides.lamp == "hat"
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.Yes)
    fish.tides.clear()
    assert fish.tides.lamp == "star" and not fish.settings.contains(MAIL)
    assert visit().preview.kind == "star"


def test_failed_lamp_write_does_not_claim_success(fish, visit, tmp_path):
    blocked = tmp_path / "blocked"
    blocked.touch()
    fish.tides.settings = QSettings(str(blocked / "settings.ini"), QSettings.IniFormat)
    book = visit(lambda panel: panel.hang.click())
    assert "没能保存" in book.feedback.text() and not fish.tides.lamp
    assert not book.hung


def test_three_lamps_paint_distinct_shades_in_the_same_glass(fish, visit):
    assert fish.tides._save(PostOffice(received=frozenset({"sea"})))
    fish.settings.setValue(fish.sprite.dive.DRAWING, "partial")
    pictures = []

    def preview(book):
        for title in ("纸星", "纸帽", "小鱼"):
            button(book, title).click()
            lamp = book.preview.grab().toImage()
            scale = lamp.devicePixelRatio()
            pictures.append(lamp.copy(round(lamp.width() - 116 * scale), round(42 * scale),
                                      round(60 * scale), round(54 * scale)))

    visit(preview)
    assert all(not image.isNull() for image in pictures)
    assert all(image not in pictures[:i] for i, image in enumerate(pictures))
    assert not fish.tides.lamp


def test_only_an_explicit_show_can_light_the_lamp(fish):
    sprite = fish.sprite
    fish.play_show(STAR)
    assert not sprite.keepsake
    assert fish.tides.hang("star")
    sprite.play(STAR)
    assert not sprite.keepsake
    fish.play_show(STAR)
    assert sprite.keepsake == "star"
    fish.set_focus(True)
    assert not sprite.keepsake
    fish.play_show(STAR)
    assert not sprite.keepsake
    fish.set_focus(False)
    fish.set_quiet(True)
    fish.play_show(STAR)
    assert not sprite.keepsake
    fish.set_quiet(False)
    fish.settings.setValue(EXTRAS, False)
    fish.play_show(STAR)
    assert not sprite.keepsake


@pytest.mark.parametrize("interrupt", ["idle", "drag", "hide", "sleep", "lock", "remove"])
def test_interrupting_a_lit_show_leaves_no_lamp(fish, interrupt):
    sprite = fish.sprite
    assert fish.tides.hang("star")
    fish.play_show(STAR)
    assert sprite.keepsake == "star"
    if interrupt == "idle":
        sprite.play(IDLE)
    elif interrupt == "drag":
        QTest.mousePress(sprite, Qt.LeftButton, pos=QPoint(165, 90))
        QTest.mouseMove(sprite, QPoint(95, 50))
        assert sprite.dragging and not sprite.keepsake
        QTest.mouseRelease(sprite, Qt.LeftButton, pos=QPoint(95, 50))
    elif interrupt == "hide":
        sprite.hide()
        sprite.show()
    elif interrupt == "sleep":
        sprite.sleep(True)
        sprite.sleep(False)
    elif interrupt == "lock":
        fish.suspend(True, "session_lock")
        fish.suspend(False, "session_unlock")
    else:
        fish.tides.hang("")
    assert not sprite.keepsake
