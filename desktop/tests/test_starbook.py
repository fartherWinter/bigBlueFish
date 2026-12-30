from datetime import date
from itertools import permutations

import pytest
from PySide6.QtCore import QAbstractAnimation, QSettings, QSize, Qt, QTimeLine
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox

from bluefish.postoffice import PostOffice
from bluefish.starbook import STARBOOK, StarBook, StarCard
from bluefish.starindex import StarIndex
from bluefish.starreplay import StarReplay
from bluefish.theater import Theater
from bluefish.tides import Tides

FISH = StarCard((1, 2, 3), date(2026, 12, 1), True)
SAIL = StarCard((1, 4, 0), date(2026, 12, 2), False)


@pytest.mark.parametrize("card", [FISH, SAIL])
def test_starbook_replay_seeks_pauses_and_returns_to_original_card(fish, monkeypatch, card):
    assert fish.tides.album.save((FISH, SAIL))
    book = StarBook(fish.tides.album, card, fish.sprite)
    book.setAttribute(Qt.WA_DontShowOnScreen)
    book.show()
    raw = fish.settings.value(STARBOOK)

    def watch(replay):
        replay.setAttribute(Qt.WA_DontShowOnScreen)
        replay.show()
        scene = replay.scene
        assert scene.hat == card.hat and scene.selected == card.route[0]
        assert replay.clock.state() == QAbstractAnimation.Running
        replay.timeline.setValue(3100)
        QTest.keyClick(replay.play, Qt.Key_Space)
        assert replay.clock.state() == QAbstractAnimation.Paused
        assert scene.caught == [card.route[0]] and scene.selected == card.route[1]
        pose = scene.grab().toImage()
        replay.timeline.setValue(6500)
        assert scene.selected == card.route[2] and scene.grab().toImage() != pose
        replay.timeline.setValue(3100)
        assert scene.grab().toImage() == pose and replay.play.text() == "继续"
        replay.hide()
        replay.show()
        assert replay.clock.state() == QAbstractAnimation.Paused
        replay.play.click()
        replay.hide()
        assert replay.clock.state() == QAbstractAnimation.Paused
        replay.show()
        assert replay.clock.state() == QAbstractAnimation.Running
        replay.timeline.setValue(replay.timeline.maximum())
        assert replay.play.text() == "再看一次" and tuple(scene.caught) == card.route
        assert scene.complete and not scene.grab().isNull()
        replay.play.click()
        assert not scene.caught and replay.timeline.value() == 0
        QTest.keyClick(replay, Qt.Key_Escape)
        assert not replay.isVisible() and replay.clock.state() != QAbstractAnimation.Running

    monkeypatch.setattr(StarReplay, "exec", watch)
    book.open_replay()
    assert book.view.card == card and book.view.drift.state() == QTimeLine.Running
    assert fish.settings.value(STARBOOK) == raw and not fish.chat.draft.toPlainText()
    book.close()


@pytest.mark.parametrize("action", ["click", "enter", "escape"])
def test_starbook_index_keeps_original_page_numbers_and_draft(fish, qt, monkeypatch, action):
    other = StarCard((4, 2, 0), date(2026, 12, 3), False)
    assert fish.tides.album.save((FISH, SAIL, other))
    record = fish.settings.value(STARBOOK)
    book = StarBook(fish.tides.album, SAIL, fish.sprite)
    book.setAttribute(Qt.WA_DontShowOnScreen)
    book.show()

    def choose(panel):
        panel.setAttribute(Qt.WA_DontShowOnScreen)
        panel.show()
        grid = panel.grid
        assert book.view.drift.state() == QTimeLine.Paused
        assert grid.currentRow() == 1 and not panel.group.button(3).isEnabled()
        panel.group.button(1).click()
        qt.processEvents()
        assert grid.item(1).isHidden() and grid.currentRow() == 0
        assert "浪花星、薄荷星、珊瑚星" in grid.item(2).toolTip()
        if action == "click":
            QTest.mouseClick(grid.viewport(), Qt.LeftButton, pos=grid.visualItemRect(grid.item(2)).center())
        else:
            QTest.keyClick(grid, Qt.Key_Right)
            assert grid.currentRow() == 2
            QTest.keyClick(grid, Qt.Key_Return if action == "enter" else Qt.Key_Escape)
        assert not panel.isVisible()
        return panel.result()

    monkeypatch.setattr(StarIndex, "exec", choose)
    book.open_index()
    assert book.view.drift.state() == QTimeLine.Running
    if action == "escape":
        assert book.view.card == SAIL and book.page.text() == "2 / 3"
    else:
        assert book.view.card == other and book.page.text() == "3 / 3"
        assert "浪花星、薄荷星、珊瑚星" in book.to_chat.story
        book.following.click()
        assert book.view.card == FISH
    assert fish.settings.value(STARBOOK) == record and not fish.chat.draft.toPlainText()
    book.close()


def fishing(fish):
    play = Theater(fish.tides.received, False, "", fish.sprite, stars=True, album=fish.tides.album)
    play.setAttribute(Qt.WA_DontShowOnScreen)
    play.show()
    return play


def finish(play):
    for _ in range(3):
        play.next_button.click()
        assert not play.keep.isVisible()
        play.pool.motion.setCurrentTime(play.pool.motion.duration())


def test_starbook_guide_finds_the_last_missing_order_without_auto_saving(fish, qt):
    missing = (4, 1, 2)
    cards = tuple(StarCard(r, FISH.day, False) for r in permutations(range(5), 3) if r != missing)
    assert fish.tides.album.save(cards)
    play = fishing(fish)
    play.resize(play.minimumSizeHint())
    qt.processEvents()
    original = play.pool.geometry()
    play.fill_trails()
    available = [a for a in play.hunt.menu().actions() if a.isEnabled()]
    assert len(available) == 1 and available[0].text() == "贝壳座 · 还有 1 张"
    available[0].trigger()
    for name in ("浪花星", "蜜糖星", "薄荷星"):
        assert name in play.next_button.text() and name in play.line.text()
        assert not play.pool.grab().isNull()
        QTest.keyClick(play.pool, Qt.Key_Return)
        play.pool.motion.setCurrentTime(play.pool.motion.duration())
        qt.processEvents()
        assert original == play.pool.geometry()
    assert "贝壳座" in play.to_chat.story and fish.tides.album.cards == cards
    play.keep.click()
    assert fish.tides.album.cards[0].route == missing
    play.next_button.click()
    play.fill_trails()
    assert not any(a.isEnabled() for a in play.hunt.menu().actions())
    assert not fish.chat.draft.toPlainText()
    play.close()


@pytest.mark.parametrize("exit_by", ["button", "another_star", "switch"])
def test_starbook_guide_is_optional_and_local_to_one_run(fish, exit_by):
    play = fishing(fish)
    play.fill_trails()
    play.trails.actions()[0].trigger()
    pool = play.pool
    assert pool.guide and pool.selected == pool.guide[0]
    play.next_button.click()
    pool.motion.setCurrentTime(pool.motion.duration())
    first = pool.caught[0]
    if exit_by == "button":
        play.hunt.click()
        assert pool.caught == [first]
    elif exit_by == "another_star":
        QTest.keyClick(pool, Qt.Key_Left)
        second = pool.selected
        QTest.keyClick(pool, Qt.Key_Return)
        pool.motion.setCurrentTime(pool.motion.duration())
        assert pool.caught == [first, second]
    else:
        play.bonus.click()
        assert not play.hunt.isVisible()
        play.bonus.click()
        assert not pool.caught
    assert not pool.guide and not fish.settings.contains(STARBOOK)
    play.close()


def test_starbook_only_saves_on_request_and_keeps_other_orders_of_the_same_shape(fish, qt):
    play = fishing(fish)
    play.resize(play.minimumSizeHint())
    qt.processEvents()
    original = play.pool.geometry()
    finish(play)
    qt.processEvents()
    assert play.keep.isVisible() and play.pool.geometry() == original
    play.bonus.click()
    assert not play.keep.isVisible()
    play.bonus.click()
    finish(play)
    play.next_button.click()
    assert not play.keep.isVisible() and not fish.settings.contains(STARBOOK)
    finish(play)
    play.keep.click()
    assert play.keep.text() == "翻开图册" and play.isVisible()
    play.next_button.click()
    QTest.keyClick(play.pool, Qt.Key_Left)
    finish(play)
    assert play.keep.text() == "收进图册"
    play.keep.click()
    play.close()
    store = QSettings(fish.settings.fileName(), QSettings.IniFormat)
    tides = Tides(store, fish.sprite, fish.story_available, fish.play_show, fish.share_story)
    assert tides.album.cards == (StarCard((0, 1, 2), date.today(), False),
                                 StarCard((1, 2, 3), date.today(), False))
    assert not fish.chat.draft.toPlainText()


def test_starbook_duplicate_reopens_original_card_after_clearing_mail(fish, monkeypatch):
    assert fish.tides._save(PostOffice(received=frozenset({"sea"})))
    assert fish.tides.album.save((SAIL, FISH))
    raw = fish.settings.value(STARBOOK)
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.Yes)
    fish.tides.clear()
    opened = []

    def replay(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        finish(play)
        assert not play.pool.hat and play.keep.text() == "翻开图册"
        play.keep.click()
        assert not play.isVisible()

    monkeypatch.setattr(Theater, "exec", replay)
    monkeypatch.setattr(StarBook, "exec", lambda book: opened.append(book.view.card))
    fish.tides.theater(stars=True)
    assert opened == [FISH] and fish.settings.value(STARBOOK) == raw


@pytest.mark.parametrize("raw", [
    "?", '{"new":[]}', '[[[1,1,0],"2026-12-01",false]]', '[[[0,1,5],"2026-12-01",false]]',
    '[[[0,1,2],"2026-02-30",true]]', '[[[true,2,3],"2026-12-01",true]]',
    '[[[1,2,3],"2026-12-01",false],[[1,2,3],"2026-12-02",true]]',
])
def test_unreadable_starbook_keeps_record_and_playable_ending(fish, raw):
    fish.settings.setValue(STARBOOK, raw)
    fish.tides = Tides(fish.settings, fish.sprite, fish.story_available, fish.play_show, fish.share_story)
    play = fishing(fish)
    finish(play)
    assert not play.keep.isVisible() and "已保留" in play.line.text()
    assert play.to_chat.isVisible() and "小鱼座" in play.to_chat.story
    play.close()
    assert fish.settings.value(STARBOOK) == raw


def test_starbook_failed_writes_allow_retry_and_last_removal_stops_animation(fish, tmp_path, monkeypatch):
    blocked = tmp_path / "blocked"
    blocked.touch()
    unavailable = QSettings(str(blocked / "settings.ini"), QSettings.IniFormat)
    fish.tides.settings = unavailable
    play = fishing(fish)
    finish(play)
    play.keep.click()
    assert not fish.tides.album.cards and "没能" in play.line.text()
    fish.tides.settings = fish.settings
    play.keep.click()
    play.close()
    kept, = fish.tides.album.cards
    assert fish.tides.album.save((SAIL, kept))
    book = StarBook(fish.tides.album, parent=fish.sprite)
    book.setAttribute(Qt.WA_DontShowOnScreen)
    book.show()
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.No)
    book.remove()
    assert book.isVisible() and fish.settings.contains(STARBOOK)
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.Yes)
    fish.tides.settings = unavailable
    book.remove()
    assert book.isVisible() and "未能移出" in book.note.text() and book.view.card == SAIL
    fish.tides.settings = fish.settings
    book.remove()
    assert book.view.card == kept and not book.previous.isEnabled() and not book.following.isEnabled()
    book.remove()
    assert not fish.settings.contains(STARBOOK) and not book.isVisible()
    assert book.view.drift.state() == QTimeLine.NotRunning


def test_starbook_saves_the_selected_card_as_png_and_leaves_it_after_removal(fish, tmp_path, monkeypatch):
    assert fish.tides.album.save((SAIL, FISH))
    book = StarBook(fish.tides.album, parent=fish.sprite)
    book.setAttribute(Qt.WA_DontShowOnScreen)
    book.show()
    book.following.click()
    path = tmp_path / "第一颗星.png"
    monkeypatch.setattr(QFileDialog, "exec", lambda _: False)
    book.export.click()
    assert not path.exists()
    monkeypatch.setattr(QFileDialog, "exec", lambda _: True)
    for target, message in ((tmp_path / "星图.jpg", ".png"), (tmp_path / "missing" / "星图.png", "没能"),
                            (path, "已保存")):
        monkeypatch.setattr(QFileDialog, "selectedFiles", lambda _, dest=target: [str(dest)])
        book.export.click()
        assert message in book.note.text() and target.exists() == (target == path)
    assert QImageReader.imageFormat(str(path)) == b"png"
    saved = QImage(str(path))
    assert saved.size() == QSize(2160, 1440)
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.Yes)
    book.remove()
    assert book.view.card == SAIL and not book.note.toolTip() and QImage(str(path)) == saved
    second = tmp_path / "风帆.png"
    assert SAIL.export(second)
    assert saved.pixelColor(0, 0) != QImage(str(second)).pixelColor(0, 0)
    reverse = StarCard((3, 2, 1), FISH.day, FISH.hat)
    assert reverse.export(second)
    other = QImage(str(second))
    assert other.copy(0, 0, 710, 630) == saved.copy(0, 0, 710, 630)
    assert other.copy(0, 1220, 1440, 200) != saved.copy(0, 1220, 1440, 200)
    book.close()
