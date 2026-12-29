import json
from datetime import date, timedelta

import pytest

from bluefish.postoffice import PostOffice


TODAY = date(2026, 12, 31)
NEXT_DAY = date(2027, 1, 1)


def test_one_letter_survives_restart_across_midnight():
    empty = PostOffice.loads(None)
    assert empty == PostOffice.loads("") == PostOffice()
    assert empty.send("unknown", TODAY) is empty
    sent = empty.send("moon", TODAY)
    assert not empty.pending
    assert sent.send("sea", TODAY) is sent
    assert sent.hint(TODAY) is sent
    assert sent.receive("moon", TODAY) is sent

    reopened = PostOffice.loads(sent.dumps())
    assert reopened.ready(NEXT_DAY)
    assert reopened.send("sea", NEXT_DAY) is reopened
    assert reopened.receive("sea", NEXT_DAY) is reopened
    hinted = PostOffice.loads(reopened.hint(NEXT_DAY).dumps())
    assert hinted.hinted and hinted.hint(NEXT_DAY) is hinted
    assert not hinted.ready(TODAY - timedelta(days=1))
    assert hinted.receive("moon", TODAY) is hinted
    assert hinted.receive("moon", NEXT_DAY) == PostOffice(received=frozenset({"moon"}))


@pytest.mark.parametrize("first,second", [("moon", "sea"), ("sea", "moon")])
def test_stale_clicks_and_long_absences_do_not_change_the_ending(first, second):
    later = TODAY + timedelta(days=10)
    pending = PostOffice().send(first, TODAY).hint(later)
    one = pending.receive(first, later)
    assert one.receive(first, later) is one
    assert one.send(first, later) is one
    assert one.received == {first} and not one.ready(TODAY)
    next_letter = PostOffice.loads(one.send(second, later).dumps())
    assert not next_letter.hinted and not next_letter.ready(later)
    arrival = later + timedelta(days=1)
    assert next_letter.receive(first, arrival) is next_letter
    both = PostOffice.loads(next_letter.receive(second, arrival).dumps())
    assert both.received == {"moon", "sea"} and not both.pending
    assert both.send(second, TODAY) is both


@pytest.mark.parametrize("raw", [
    "not JSON", "null", "{}", "[]", 0,
    '{"pending":null,"received":["unknown"]}',
    '{"pending":null,"received":["sea","sea"]}',
    '{"pending":null,"received":[{}]}',
    '{"pending":{"route":"moon"},"received":[]}',
])
def test_invalid_records_are_distinct_from_an_empty_mailbox(raw):
    with pytest.raises(ValueError):
        PostOffice.loads(raw)


@pytest.mark.parametrize("change", [
    {"route": "unknown"}, {"route": "sea"}, {"hinted": "false"}, {"sent_on": None},
    {"sent_on": "2026-02-29"},
])
def test_pending_letter_requires_a_valid_uncollected_destination_and_send_date(change):
    letter = {"route": "moon", "sent_on": TODAY.isoformat(), "hinted": False}
    with pytest.raises(ValueError):
        PostOffice.loads(json.dumps({"pending": letter | change, "received": ["sea"]}))
