from datetime import date, timedelta

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu, QPushButton

from bluefish.journal import Journal
from bluefish.knock import KNOWN
from bluefish.postoffice import PostOffice
from bluefish.starbook import STARBOOK, StarBook, StarCard
from bluefish.theater import Theater
from bluefish.tides import MAIL
from bluefish.voyage import Voyage

CARDS = (StarCard((3, 0, 2), date(2026, 12, 9), True), StarCard((4, 2, 0), date(2026, 12, 8), False))


def show(dialog):
    dialog.setAttribute(Qt.WA_DontShowOnScreen)
    dialog.show()


def arrive(play):
    show(play)
    for _ in range(3):
        assert not play.back.isVisible()
        play.next_button.click()
        play.stage.motion.setCurrentTime(play.stage.motion.duration())
    assert play.back.isVisible()


def test_both_journal_entries_open_fishing_without_a_key(fish, monkeypatch):
    starts = []

    def choose(book):
        show(book)
        assert book.next_button.text() == "去捞星星"
        QTest.keyClick(book, Qt.Key_Return)

    def fish_stars(play):
        show(play)
        starts.append(play.pool.isVisible())
        play.reject()

    monkeypatch.setattr(Journal, "exec", choose)
    monkeypatch.setattr(Theater, "exec", fish_stars)
    menu = QMenu()
    fish.tides.add_menu(menu)
    post = menu.actions()[0].menu()
    for source in (menu, post):
        next(a for a in source.actions() if a.text() == "潮汐手账").trigger()
    assert starts == [True, True] and not fish.settings.contains(STARBOOK)


@pytest.mark.parametrize("days,action,status", [(0, "按图出航", "明天"), (1, "拆开回信", "回信")])
def test_journal_suggests_one_action_without_hiding_other_stories(fish, qt, monkeypatch, days, action, status):
    fish.settings.setValue(KNOWN, True)
    fish.settings.setValue(fish.sprite.dive.DRAWING, "complete")
    mail = PostOffice(received=frozenset({"sea"})).send("moon", date.today() - timedelta(days=days))
    assert fish.tides._save(mail) and fish.tides.album.save(CARDS)

    def visit(book):
        book.resize(468, 340)
        show(book)
        qt.processEvents()
        assert book.findChildren(QPushButton, "primary") == [book.next_button]
        assert book.next_button.text() == action and status in book.note.text()
        assert not book.scroll.horizontalScrollBar().maximum()
        assert book.scroll.verticalScrollBar().maximum() > 0
        assert book.shades.buttons() and book.entries.count() == 4
        stories = [b for b in book.findChildren(QPushButton) if b.objectName() == "play" and b != book.hang]
        assert {b.text() for b in stories} == {"看看海底", "雾里那一盏", "捞星星", "星潮夜航"}
        for button in stories:
            book.scroll.ensureWidgetVisible(button)
            assert book.scroll.viewport().rect().contains(button.mapTo(book.scroll.viewport(), button.rect().center()))
        book.reject()

    monkeypatch.setattr(Journal, "exec", visit)
    fish.tides.journal()
    assert fish.tides.mail == mail and fish.tides.album.cards == CARDS


@pytest.mark.parametrize("latest", [False, True])
def test_voyage_returns_to_a_fresh_journal_only_on_request(fish, qt, monkeypatch, latest):
    assert fish.tides.album.save(CARDS)
    visits = []

    def visit(book):
        show(book)
        visits.append(book.next_button.text())
        if len(visits) > 1:
            book.reject()
        elif latest:
            book.next_button.click()
        else:
            next(b for b in book.findChildren(QPushButton) if b.text() == "星潮夜航").click()

    def sail(play):
        assert play.card == (CARDS[0] if latest else None)
        assert play.stage.hat == latest
        arrive(play)
        assert play.back.text() == "回到手账"
        assert fish.tides._save(PostOffice().send("sea", date.today() - timedelta(days=1)))
        QTest.keyClick(play.back, Qt.Key_Space)

    monkeypatch.setattr(Journal, "exec", visit)
    monkeypatch.setattr(Voyage, "exec", sail)
    fish.tides.journal()
    assert visits == ["按图出航"]
    qt.processEvents()
    assert visits == ["按图出航", "拆开回信"]
    assert fish.tides.album.cards == CARDS and not fish.chat.draft.toPlainText()
    qt.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not fish.sprite.findChildren(Journal) and not fish.sprite.findChildren(Voyage)


@pytest.mark.parametrize("exit_by", ["back", "esc", "close", "chat"])
def test_voyage_only_reopens_the_original_card_on_explicit_return(fish, qt, monkeypatch, exit_by):
    assert fish.tides.album.save(CARDS)
    raw = fish.settings.value(STARBOOK)
    opened = []

    def browse(book):
        show(book)
        opened.append(book.view.card)
        if len(opened) == 1:
            book.following.click()
            book.sail.click()
        else:
            book.reject()

    def sail(play):
        assert play.card == CARDS[1]
        arrive(play)
        assert play.back.text() == "回到原卡"
        if exit_by == "back":
            play.back.click()
        elif exit_by == "chat":
            play.to_chat.click()
        elif exit_by == "esc":
            QTest.keyClick(play, Qt.Key_Escape)
        else:
            play.close()

    monkeypatch.setattr(StarBook, "exec", browse)
    monkeypatch.setattr(Voyage, "exec", sail)
    fish.tides.starbook()
    assert opened == [CARDS[0]]
    qt.processEvents()
    assert opened == (list(CARDS) if exit_by == "back" else [CARDS[0]])
    assert fish.settings.value(STARBOOK) == raw and not fish.settings.contains(MAIL)
    assert fish.chat.draft.toPlainText().count("星潮夜航") == int(exit_by == "chat")
