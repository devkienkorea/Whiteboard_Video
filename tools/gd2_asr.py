"""Đo tập câu GĐ2 bằng VieNeu hoặc OmniVoice và Whisper."""
import argparse
from difflib import SequenceMatcher
from pathlib import Path

from make_video import isolated
from pipeline import align, scene, tts, validity

ROOT = Path(__file__).resolve().parents[1]
SHORT_CASES = {"ca-13", "ca-14", "ca-15"}


def heard_counts(transcript, heard):
    """Đếm phần chèn và phần dư trong mỗi đoạn thay thế."""
    expected = [align.norm_word(word) for word in align.tokenize(transcript)]
    actual = [align.norm_word(word) for word in align.tokenize(heard)]
    opcodes = SequenceMatcher(None, expected, actual, autojunk=False).get_opcodes()
    extra = sum(max(0, (j2 - j1) - (i2 - i1)) for _, i1, i2, j1, j2 in opcodes)
    return len(actual), extra


def do_align(items):
    for folder, _, inputs in items:
        align.align_segments(folder / "voice.wav", inputs["segments"], folder / "words.json")


def write_report(job, items):
    total = matched = 0
    rows = ["| Ca | Câu gốc | Khớp/tổng | Token Whisper | Token thừa | Cảnh báo | Whisper |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for folder, sc, _ in items:
        data = validity.read_json(folder / "words.json")
        count = data["total_tokens"]
        good = data["matched_tokens"]
        if folder.name not in SHORT_CASES:
            total += count
            matched += good
        heard = " ".join(w["word"] for w in data["heard"])
        heard_count, extra = heard_counts(data["transcript"], heard)
        warning = "Có token thừa" if extra else ""
        rows.append(f"| {folder.name} | {sc['narration']} | {good}/{count} | {heard_count} | "
                    f"{extra} | {warning} | {heard} |")
    rows.extend(["", f"Việt/Anh {matched}/{total} ({matched/max(1,total):.1%}). "
                 "Ca 13–15 báo riêng, ngoài tỷ lệ này."])
    (job / "asr.md").write_text("\n".join(rows) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--asr-only", action="store_true", help="đo trên WAV hợp lệ đã có")
    mode.add_argument("--tts-only", action="store_true", help="chỉ bổ sung WAV còn thiếu hoặc cũ")
    parser.add_argument("--tts-engine", choices=("vieneu", "omnivoice"), default="vieneu")
    parser.add_argument("--voice", help="file giọng mẫu OmniVoice, kèm transcript cùng tên")
    args = parser.parse_args()
    job = ROOT / ("jobs/gd3-thu" if args.tts_engine == "omnivoice" else "jobs/gd2-thu")
    if args.tts_engine == "omnivoice":
        try:
            tts.omnivoice_settings(args.voice)
        except (OSError, ValueError) as e:
            parser.error(str(e))
    items = []
    for i, line in enumerate((ROOT / "tests/tts_cases.txt").read_text().splitlines(), 1):
        folder = job / f"ca-{i:02}"
        folder.mkdir(parents=True, exist_ok=True)
        sc = {"narration": line, "tts": {"engine": args.tts_engine, "voice": args.voice}}
        items.append((folder, sc, validity.voice_inputs(sc)))
    if args.tts_engine == "omnivoice":
        rows = [{"ca": folder.name, "segments": inputs["segments"]} for folder, _, inputs in items]
        validity.write_json(job / "chuoi-doc.json", {"cases": rows})
    missing = [item for item in items
               if not validity.valid(item[0] / "voice.wav", "voice.json", item[2])]
    if missing:
        if args.asr_only:
            parser.error("Thiếu WAV hợp lệ: " + ", ".join(folder.name for folder, _, _ in missing))
        results = isolated(scene.build_voices, missing)
        validity.write_json(job / "tts.json", {**validity.read_json(job / "tts.json"), **results})
        for name, result in results.items():
            if "error" in result:
                raise RuntimeError(f"{name}: {result['error']}")
    if not args.tts_only:
        isolated(do_align, items)
        write_report(job, items)


if __name__ == "__main__":
    main()
