import pytest

from tools.gd2_asr import heard_counts


@pytest.mark.parametrize(("transcript", "heard", "counts"), [
    ("Đi thôi.", "Đi thôi, đi thôi.", (4, 2)),
    ("Đúng.", "Đúng. Đúng ha.", (3, 2)),
    ("Chào bạn.", "Chào em. …", (2, 0)),
    ("Một hai ba.", "Một này kia ba.", (4, 1)),
    ("Một hai ba bốn.", "Một một hai bốn.", (4, 1)),
    ("Chào bạn.", "", (0, 0)),
])
def test_dem_token_thua(transcript, heard, counts):
    assert heard_counts(transcript, heard) == counts
