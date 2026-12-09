"""Đọc kịch bản bằng giọng clone của người dùng (OmniVoice) → thư mục dùng cho Remotion/HyperFrames.

Chạy: .venv/bin/python tools/giong_toi.py kich-ban.txt --out <thư mục> [--voice assets/voices/giong-toi.wav]
Đầu ra trong <thư mục>:
  voice.wav      48 kHz mono, chuẩn -16 LUFS
  words.json     mốc từng từ theo lời gốc (khóa "words": [{word, start, end}] tính bằng giây)
  subs.srt       phụ đề
  captions.json  mảng Caption của @remotion/captions (text, startMs, endMs, timestampMs, confidence)
Giọng mẫu cần file âm thanh + transcript cùng tên đuôi .txt (xem assets/voices/).
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_VOICE = "assets/voices/giong-toi.wav"


def captions(words):
    """words.json → Caption của @remotion/captions: từ sau từ đầu có dấu cách đứng trước."""
    return [{"text": (" " if i else "") + w["word"], "startMs": round(w["start"] * 1000),
             "endMs": round(w["end"] * 1000), "timestampMs": round((w["start"] + w["end"]) * 500),
             "confidence": None} for i, w in enumerate(words)]


def read(text, out, voice=DEFAULT_VOICE, speed=1.0):
    """Đọc text bằng OmniVoice (một worker cho cả kịch bản), căn từng từ bằng whisper. Trả tỉ lệ khớp."""
    from pipeline import align, tts, validity

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    inputs = validity.voice_inputs({"narration": text, "tts": {"engine": "omnivoice", "voice": voice,
                                                               "speed": speed}})
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.wav"
        [result], _ = tts.omnivoice_batch([(raw, voice, {**inputs, "voice_path": voice})])
        if "error" in result:
            raise RuntimeError(f"OmniVoice lỗi: {result['error']}")
        words, ratio = align.align_segments(raw, inputs["segments"], out / "words.json", out / "subs.srt",
                                            segment_frames=result.get("segment_frames"))
        # loudnorm chỉ đổi âm lượng, không đổi thời gian → mốc từ vẫn đúng
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-ac", "1", str(out / "voice.wav")],
                       check=True)
    (out / "captions.json").write_text(json.dumps(captions(words), ensure_ascii=False, indent=1))
    return ratio


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", help="file .txt chứa lời đọc")
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--speed", type=float, default=1.0)
    args = ap.parse_args()
    ratio = read(Path(args.script).read_text(encoding="utf-8").strip(), args.out, args.voice, args.speed)
    print(f"whisper khớp {ratio:.0%} với kịch bản → {args.out}")
    if ratio < 0.9:
        print("Cảnh báo: khớp dưới 90%, nghe lại voice.wav xem có đọc sai/bỏ chữ không")


if __name__ == "__main__":
    main()
