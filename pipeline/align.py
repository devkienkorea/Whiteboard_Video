"""Bước 3: lấy mốc thời gian từng từ của lời đọc bằng whisper (mlx-whisper, chạy trên GPU Mac).

Vì đã biết trước lời thoại, ta khớp từ whisper nghe được với từ trong kịch bản
(difflib) → mỗi từ của kịch bản có start/end, kể cả khi whisper nghe sai chính tả.

Chạy: python -m pipeline.align voice.wav --text "lời thoại" --out words.json [--srt subs.srt]
"""
import argparse
import difflib
import json
import re
import unicodedata
from bisect import bisect_right
import tempfile
import wave
from pathlib import Path

WHISPER_MODEL = "mlx-community/whisper-large-v3-turbo"


def norm_word(w):
    w = unicodedata.normalize("NFC", w.lower())
    return re.sub(r"[^\w]", "", w)


def tokenize(text):
    """Tách kịch bản thành từ (giữ nguyên dấu câu để hiển thị phụ đề)."""
    return [w for w in text.split() if norm_word(w)]


def transcribe(audio, prompt=None, model=WHISPER_MODEL):
    import mlx_whisper

    result = mlx_whisper.transcribe(str(audio), path_or_hf_repo=model, language="vi",
                                    word_timestamps=True, initial_prompt=prompt)
    words = []
    for seg in result["segments"]:
        for w in seg.get("words", []):
            words.append({"word": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])})
    return words


def align_to_script(script_text, heard):
    """Gán thời gian cho từng từ kịch bản theo các từ whisper nghe được."""
    tokens = tokenize(script_text)
    a = [norm_word(t) for t in tokens]
    b = [norm_word(h["word"]) for h in heard]
    times = [None] * len(tokens)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k]["start"], heard[j1 + k]["end"])
        elif tag == "replace" and j2 > j1:
            # nghe sai chữ: chia đều khoảng thời gian của đoạn whisper cho các từ kịch bản
            t0, t1 = heard[j1]["start"], heard[j2 - 1]["end"]
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
    # từ không khớp được: nội suy giữa hai từ lân cận
    for i, t in enumerate(times):
        if t is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev + 0.3)
            times[i] = (prev, max(prev, nxt))
    matched = sum(1 for tag, i1, i2, *_ in sm.get_opcodes() if tag == "equal" for _ in range(i2 - i1))
    words = [{"word": w, "start": round(s, 3), "end": round(e, 3)} for w, (s, e) in zip(tokens, times)]
    return words, matched / max(1, len(tokens))


def find_cue_index(words, phrase, after=0.0):
    """Chỉ số token đầu của cue, dùng cùng quy tắc khớp với find_cue."""
    target = [norm_word(w) for w in phrase.split() if norm_word(w)]
    if not target:
        return None
    seq = [norm_word(w["word"]) for w in words]
    for i in range(len(seq) - len(target) + 1):
        if seq[i:i + len(target)] == target and words[i]["start"] >= after:
            return i
    return None


def find_cue(words, phrase, after=0.0):
    """Thời điểm bắt đầu nói cụm từ `phrase` (lần đầu sau `after` giây). None nếu không thấy."""
    i = find_cue_index(words, phrase, after)
    return words[i]["start"] if i is not None else None


def chunk_words(words, max_words=6):
    """Chia lời thành cụm để hiện phụ đề: tối đa max_words từ, ngắt ở dấu câu."""
    lines, chunk = [], []
    for w in words:
        chunk.append(w)
        if len(chunk) >= max_words or re.search(r"[.!?,…:]$", w["word"]):
            lines.append(chunk)
            chunk = []
    if chunk:
        lines.append(chunk)
    return lines


def to_srt(words, max_words=6):
    def ts(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    lines = chunk_words(words, max_words)
    return "\n".join(f"{i}\n{ts(c[0]['start'])} --> {ts(c[-1]['end'])}\n{' '.join(w['word'] for w in c)}\n"
                     for i, c in enumerate(lines, 1))


def _save_alignment(out, srt, words, heard, ratio, **metrics):
    Path(out).write_text(json.dumps({"words": words, "heard": heard, "match_ratio": ratio, **metrics},
                                    ensure_ascii=False, indent=1))
    if srt:
        Path(srt).write_text(to_srt(words))
    return words, ratio


def align(audio, script_text, out, srt=None):
    heard = transcribe(audio, prompt=script_text)
    words, ratio = align_to_script(script_text, heard)
    return _save_alignment(out, srt, words, heard, ratio)


def _align_vietnamese(audio, segments):
    """Khớp chuỗi đọc với WAV, rồi gom thời gian về token gốc."""
    from pipeline import tts

    transcript = " ".join(tts.vieneu_transcript(s["text_doc"]) if s["engine"] == "vieneu" else s["text_doc"]
                          for s in segments)
    heard = transcribe(audio, prompt=transcript)
    spoken, ratio = align_to_script(transcript, heard)
    original, guide, ranges = [], [], []
    for segment in segments:
        engine = segment["engine"]
        previous = None
        for token in tokenize(segment["text_goc"]):
            doc = tts.reading_segments(token, engine)[0]["text_doc"]
            reading = tts.vieneu_transcript(doc) if engine == "vieneu" else doc
            candidates = tokenize(reading)
            # Ngày đứng riêng có thể được normalizer thêm tiền tố "ngày".
            # Dùng ngữ cảnh trái nếu tiền tố đó trùng ngay từ gốc trước.
            if (engine in ("vieneu", "omnivoice") and previous and len(candidates) > 1
                    and norm_word(candidates[0]) == norm_word(previous)):
                context = (tts.vieneu_transcript(f"{previous} {doc}") if engine == "vieneu"
                           else tts.reading_segments(f"{previous} {token}", engine)[0]["text_doc"])
                pair = tokenize(context)
                if pair and norm_word(pair[0]) == norm_word(previous):
                    candidates = pair[1:]
            start = len(guide)
            guide.extend(candidates or [token])
            previous = token
            original.append(token)
            ranges.append((start, len(guide)))
    # Cách đọc riêng của từng token là gợi ý. So lại với toàn câu để tính
    # các biến thể theo ngữ cảnh, ví dụ ngày đã có chữ "ngày" đứng trước.
    timed, _ = align_to_script(" ".join(guide), spoken)
    words = [{"word": token, "start": timed[a]["start"], "end": timed[b - 1]["end"]}
             for token, (a, b) in zip(original, ranges)]
    return words, heard, transcript, round(ratio * len(spoken)), len(spoken)


def _estimate(tokens, start, end):
    end = max(start, end)
    step = (end - start) / len(tokens) if tokens else 0
    return [{"word": word, "start": start + i * step, "end": start + (i + 1) * step,
             "uoc_luong": True} for i, word in enumerate(tokens)]


def _align_mixed(audio, segment):
    from pipeline.tts import HANGUL

    tokens = tokenize(segment["text_goc"])
    vietnamese = [token for token in tokens if not HANGUL.search(token)]
    transcript = " ".join(vietnamese)
    heard = transcribe(audio, prompt=transcript) if vietnamese else []
    aligned, ratio = align_to_script(transcript, heard)
    with wave.open(str(audio), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
    if not heard:
        return _estimate(tokens, 0, duration), heard, transcript, 0, len(vietnamese)
    words, start, vi = [], 0.0, 0
    pending = []
    for token in tokens:
        if HANGUL.search(token):
            pending.append(token)
            continue
        word = aligned[vi]
        words.extend(_estimate(pending, start, word["start"]))
        pending.clear()
        words.append(word)
        start = word["end"]
        vi += 1
    words.extend(_estimate(pending, start, duration))
    return words, heard, transcript, round(ratio * len(vietnamese)), len(vietnamese)


def _align_joined(audio, segments, frames):
    """Căn từng clip trong WAV, rồi gộp lại theo vị trí ký tự của token gốc."""
    from pipeline.tts import HANGUL

    text = "".join(s["text_goc"] for s in segments)
    tokens = [m for m in re.finditer(r"\S+", text) if norm_word(m[0])]
    starts = [m.start() for m in tokens]
    mapped = [{} for _ in tokens]
    offset = matched = total = 0
    heard, transcripts = [], []
    with wave.open(str(audio), "rb") as source, tempfile.TemporaryDirectory() as tmp:
        sr = source.getframerate()
        clip = Path(tmp) / "segment.wav"
        if len(frames) != len(segments):
            raise ValueError("Thiếu khoảng mẫu của đoạn thoại")
        for segment, (a, b) in zip(segments, frames):
            if not 0 <= a <= b <= source.getnframes():
                raise ValueError("Khoảng mẫu của đoạn thoại nằm ngoài WAV")
            original = segment["text_goc"]
            pieces = [m for m in re.finditer(r"\S+", original) if norm_word(m[0])]
            if segment["lang"] == "ko" or a == b:
                timed = _estimate([m[0] for m in pieces], 0, (b - a) / sr)
            else:
                source.setpos(a)
                with wave.open(str(clip), "wb") as wav:
                    wav.setparams(source.getparams())
                    wav.writeframes(source.readframes(b - a))
                run = _align_mixed(clip, segment) if segment["lang"] == "mixed" else _align_vietnamese(clip, [segment])
                timed, local_heard, transcript, hits, count = run
                heard.extend({**w, "start": w["start"] + a / sr, "end": w["end"] + a / sr} for w in local_heard)
                transcripts.append(transcript)
                matched += hits
                total += count
            for piece, word in zip(pieces, timed):
                index = bisect_right(starts, offset + piece.start()) - 1
                row = mapped[index]
                start = round(a / sr + min(word["start"], (b - a) / sr), 3)
                end = round(a / sr + min(word["end"], (b - a) / sr), 3)
                row.update(word=tokens[index][0], start=row.get("start", start), end=end)
                if word.get("uoc_luong") or HANGUL.search(piece[0]):
                    row["uoc_luong"] = True
            offset += len(original)
    return mapped, heard, " ".join(transcripts), matched, total


def align_segments(audio, segments, out, srt=None, *, segment_frames=None):
    """Căn lời Việt/Anh và ước lượng mốc Hàn, luôn trả token gốc."""
    if any(s["lang"] != "vi" for s in segments):
        if segment_frames is None:
            raise ValueError("Thiếu khoảng mẫu để căn lời có Hangul")
        result = _align_joined(audio, segments, segment_frames)
    else:
        result = _align_vietnamese(audio, segments)
    words, heard, transcript, matched, total = result
    return _save_alignment(out, srt, words, heard, matched / max(1, total), transcript=transcript,
                           matched_tokens=matched, total_tokens=total)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--text", required=True, help="lời thoại gốc, hoặc @file.txt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--srt")
    args = ap.parse_args()
    text = Path(args.text[1:]).read_text() if args.text.startswith("@") else args.text
    words, ratio = align(args.audio, text, args.out, args.srt)
    print(f"{len(words)} từ, khớp {ratio:.0%} với kịch bản → {args.out}")


if __name__ == "__main__":
    main()
