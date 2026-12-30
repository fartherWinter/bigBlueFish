from datetime import date, timedelta
from itertools import permutations

import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QMenu

from bluefish.actions import IDLE, LOOK
from bluefish.postoffice import PostOffice
from bluefish.starbook import STARBOOK, StarCard
from bluefish.stars import paint_star_hint
from bluefish.theater import Theater
from bluefish.tides import HINTS, PENDING_STAR, STAR_HINTS

FISH = StarCard((0, 2, 4), date(2026, 12, 28), False)
SHELL = StarCard((3, 0, 2), date(2026, 12, 29), True)


@pytest.fixture
def hover(fish, monkeypatch):
    monkeypatch.setattr("bluefish.app.desktop_busy", lambda: False)
    sprite = fish.sprite

    def visit():
        sprite.play(IDLE)
        point = sprite.geometry().center()
        sprite.sense_cursor(point - QPoint(900, 0))
        sprite.sense_cursor(point)
        if sprite.hover_since is not None:
            sprite.hover_since -= 2
        sprite.sense_cursor(point)
        return sprite.star_hint

    return visit


def test_new_card_follows_mail_once_and_reopening_it_does_not_rearm(fish, hover, monkeypatch):
    tides = fish.tides
    assert tides._save(PostOffice().send("sea", date.today() - timedelta(days=1)))

    def collect(play):
        play.setAttribute(Qt.WA_DontShowOnScreen)
        play.show()
        for index in SHELL.route:
            play.pool.selected = index
            play.next_button.click()
            play.pool.motion.setCurrentTime(play.pool.motion.duration())
        play.keep.click()
        if not play.open_card:
            assert "鼠标" in play.line.text()
        play.close()

    opened = []
    monkeypatch.setattr(Theater, "exec", collect)
    monkeypatch.setattr(tides, "starbook", opened.append)
    tides.theater(stars=True)
    card, = tides.album.cards
    assert card.route == SHELL.route and not opened
    raw = fish.settings.value(STARBOOK)
    assert hover() is None and fish.sprite.envelope
    assert hover() == card and not fish.sprite.envelope
    assert fish.block_care() and fish.sprite.action == LOOK
    assert not fish.settings.contains(PENDING_STAR)
    assert hover() is None
    tides.theater(stars=True)
    assert opened == [card] and hover() is None
    assert fish.settings.value(STARBOOK) == raw
    assert not fish.conversation.session.messages and not fish.recent_shows


def test_latest_only_survives_restart_and_removal_does_not_promote_previous(fish, hover):
    album = fish.tides.album
    assert album.save((FISH,))
    assert album.save((SHELL, FISH))
    settings = QSettings(fish.settings.fileName(), QSettings.IniFormat)
    assert settings.value(PENDING_STAR) == SHELL.route_id
    assert album.save((FISH,))
    assert hover() is None
    assert album.save((SHELL, FISH))
    assert album.save((SHELL,))
    assert hover() == SHELL
    assert album.save(())
    assert fish.sprite.star_hint is None and not fish.settings.contains(PENDING_STAR)


def test_opt_out_clears_both_playback_and_pending_without_changing_mail(fish, hover):
    menu = QMenu()
    fish.tides.add_menu(menu)
    post = menu.actions()[0].menu()
    options = next(a.menu() for a in post.actions() if a.text() == "邮局设置")
    hint = next(a for a in options.actions() if "新星图" in a.text())
    album = fish.tides.album
    assert album.save((FISH,)) and hover() == FISH
    hint.trigger()
    assert not fish.sprite.star_hint and not fish.settings.value(STAR_HINTS, True, bool)
    assert fish.settings.value(HINTS, True, bool)
    assert album.save((SHELL, FISH))
    hint.trigger()
    assert hover() is None
    assert album.save((FISH,)) and album.save((SHELL, FISH))
    hint.trigger()
    hint.trigger()
    assert hover() is None


@pytest.mark.parametrize("mode", ["focus", "quiet", "passthrough", "sleep", "lock", "dive", "chat", "mic"])
def test_defer_while_busy_and_do_not_repeat_interrupted_stars(fish, hover, mode, monkeypatch):
    sprite = fish.sprite

    def change(active):
        if mode == "lock":
            fish.suspend(active, "session_lock" if active else "session_unlock")
        elif mode == "chat":
            fish.open_chat() if active else fish.chat.hide()
        elif mode == "mic":
            monkeypatch.setattr(fish.mic, "source", object() if active else None)
        elif mode == "dive":
            sprite.dive.start(15) if active else sprite.dive.finish()
        else:
            {"focus": fish.set_focus, "quiet": fish.set_quiet, "sleep": sprite.sleep,
             "passthrough": sprite.set_passthrough}[mode](active)

    assert fish.tides.album.save((FISH,))
    change(True)
    assert hover() is None and fish.settings.contains(PENDING_STAR)
    change(False)
    assert hover() == FISH
    if mode != "mic":  # Real recording is only available through the chat window.
        change(True)
        assert not sprite.star_hint
        change(False)
    assert hover() is None and not fish.settings.contains(PENDING_STAR)


def test_failed_album_save_does_not_replace_original_hint(fish, hover, tmp_path):
    album = fish.tides.album
    assert album.save((FISH,))
    blocked = tmp_path / "blocked"
    blocked.touch()
    fish.tides.settings = QSettings(str(blocked / "bad.ini"), QSettings.IniFormat)
    assert not album.save((SHELL, FISH))
    fish.tides.settings = fish.settings
    assert album.cards == (FISH,) and hover() == FISH


def test_every_route_has_a_distinct_desktop_echo_and_fades_away(qt):
    def rendered(card, frame):
        image = QImage(360, 203, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        with QPainter(image) as painter:
            painter.scale(360 / 640, 203 / 360)
            paint_star_hint(painter, card, frame)
        return image

    blank = rendered(FISH, 0)
    assert rendered(FISH, 64) == blank
    frames = [rendered(FISH, i) for i in (9, 18, 27, 40)]
    assert all(a != b for a, b in zip([blank, *frames], frames))
    shapes = set()
    for route in permutations(range(5), 3):
        card = StarCard(route, FISH.day, False)
        frame = rendered(card, 40)
        assert frame.copy(117, 0, 243, 203) == blank.copy(117, 0, 243, 203)
        crop = frame.copy(0, 0, 117, 135)
        shapes.add(bytes(crop.constBits()))
    assert len(shapes) == 60
