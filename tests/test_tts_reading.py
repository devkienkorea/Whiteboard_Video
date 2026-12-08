from pathlib import Path

import pytest

from pipeline import align, tts

CASES = Path(__file__).with_name("tts_cases.txt").read_text().splitlines()
TRANSCRIPTS = [
    "lịch hẹn vào ngày tám tháng mười hai năm hai nghìn không trăm hai mươi sáu.",
    "hẹn gặp bạn lúc tám giờ ba mươi phút sáng mai.",
    "giá chiếc bánh là mười nghìn đồng mỗi cái.",
    "chi phí giao hàng hôm nay là mười hai đô la mỹ.",
    "bình này chứa một phẩy năm lít nước.",
    "nhiệt độ giảm xuống còn năm độ xê.",
    "xe chạy với tốc độ sáu mươi ki lô mét trên giờ.",
    "mẫu i phone mười bảy đã có mặt tại cửa hàng.",
    "báo cáo quý ba năm hai nghìn không trăm hai mươi sáu sẽ được công bố.",
    "bạn nên ngủ đủ tám tiếng mỗi đêm.",
    "hãy xem video về a i và cách dùng u s b.",
    "khối lượng là hai ki lô gam và mức tăng là năm phần trăm.",
    "chào bạn.",
    "đi thôi.",
    "đúng.",
    "uống hai ly, năm trăm mi li lít.",
    "từ hai đến năm ly.",
]


def test_chuoi_doc_vieneu():
    segments = [tts.reading_segments(case, "vieneu")[0] for case in CASES]
    assert [s["text_goc"] for s in segments] == CASES
    assert [tts.vieneu_transcript(s["text_doc"]) for s in segments] == TRANSCRIPTS
    assert [i for i, s in enumerate(segments, 1) if s["text_goc"] != s["text_doc"]] == [4, 5, 9, 16]


def test_chuoi_doc_omnivoice():
    segments = [tts.reading_segments(case, "omnivoice")[0] for case in CASES]
    assert [s["text_goc"] for s in segments] == CASES
    assert [s["text_doc"] for s in segments] == TRANSCRIPTS


@pytest.mark.parametrize("engine", ["piper", "say"])
def test_engine_cu_van_chuan_hoa(engine):
    segments = tts.reading_segments("  Ngủ 8 tiếng.  Giá 10.000 đồng.  ", engine)
    assert "".join(s["text_goc"] for s in segments) == "  Ngủ 8 tiếng.  Giá 10.000 đồng.  "
    assert [s["text_doc"] for s in segments] == ["Ngủ tám tiếng.", "Giá mười nghìn đồng."]


@pytest.mark.parametrize("engine", ["vieneu", "omnivoice"])
@pytest.mark.parametrize(("index", "original", "spoken", "stop"), [
    (0, "8/12/2026.", "tám", None),
    (1, "08:30", "tám", "sáng"),
    (2, "10.000đ", "mười", "mỗi"),
    (3, "$12.", "mười", None),
    (4, "1.5", "một", "lít"),
    (7, "iPhone", "i", "mười"),
    (8, "Q3/2026", "quý", "sẽ"),
    (9, "8", "tám", "tiếng"),
    (10, "AI", "a", "và"),
])
def test_anh_xa_token_goc(tmp_path, monkeypatch, engine, index, original, spoken, stop):
    transcript = TRANSCRIPTS[index]
    tokens = transcript.split()

    def transcribe(audio, prompt):
        assert prompt == transcript
        return [{"word": token, "start": i, "end": i + 0.5} for i, token in enumerate(tokens)]

    monkeypatch.setattr(align, "transcribe", transcribe)
    words, ratio = align.align_segments("voice.wav", tts.reading_segments(CASES[index], engine),
                                       tmp_path / "words.json")
    assert [w["word"] for w in words] == CASES[index].split()
    assert ratio == 1
    mapped = next(w for w in words if w["word"] == original)
    assert mapped["start"] == tokens.index(spoken)
    assert mapped["end"] == (tokens.index(stop) if stop else len(tokens)) - 0.5
    if index == 0:
        ngay = next(w for w in words if w["word"] == "ngày")
        assert (ngay["start"], ngay["end"]) == (tokens.index("ngày"), tokens.index("ngày") + 0.5)
    if original == "8":
        assert align.find_cue(words, "8 tiếng") == mapped["start"]
