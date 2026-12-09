from tools.giong_toi import captions


def test_captions_dang_remotion():
    words = [{"word": "Xin", "start": 0.15, "end": 0.4}, {"word": "chào", "start": 0.4, "end": 0.725}]
    assert captions(words) == [
        {"text": "Xin", "startMs": 150, "endMs": 400, "timestampMs": 275, "confidence": None},
        {"text": " chào", "startMs": 400, "endMs": 725, "timestampMs": 562, "confidence": None},
    ]
