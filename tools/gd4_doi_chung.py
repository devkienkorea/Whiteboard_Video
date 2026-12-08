"""Tạo WAV đối chứng GĐ4 và bảng nghe trên Mac có OmniVoice."""
import argparse
import json
import os
from pathlib import Path

from make_video import isolated
from pipeline import scene, tts, validity

FIXTURE = tts.ROOT / "tests/fixtures/gd4-tieng-han.json"


def raw_vieneu(text, out):
    """Tái hiện H4 bằng cách gửi lời trộn thẳng vào VieNeu."""
    clips, rate = tts._synth_vieneu([text], tts.DEFAULT_VOICE["vieneu"], 1.0)
    tts._join_clips(out, clips, rate, 0.25)


def build_voices(items, mode):
    # Tiến trình spawn nạp lại module, nên đặt cách đọc cả khi kiểm dấu WAV trong worker.
    tts.OMNIVOICE_MIXED_MODE = mode
    return scene.build_voices(items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", required=True, type=Path, help="WAV mẫu kèm transcript cùng tên")
    parser.add_argument("--job", type=Path, default=Path("jobs/gd4-doi-chung"))
    parser.add_argument("--tai-hien-h4", action="store_true", help="thêm WAV VieNeu đọc thẳng chữ Hàn")
    args = parser.parse_args()
    os.environ["OMNIVOICE_KO_VOICE"] = str(args.voice.resolve())
    scenes = json.loads(FIXTURE.read_text(encoding="utf-8"))["scenes"]
    args.job.mkdir(parents=True, exist_ok=True)
    modes = [("nguyen-vi", "omnivoice", "vi"), ("nguyen-auto", "omnivoice", "auto"),
             ("tach-omni", "omnivoice", "split"), ("tach-vieneu", "vieneu", "split")]
    for tag, engine, mode in modes:
        tts.OMNIVOICE_MIXED_MODE = mode
        items = []
        for i, fixture in enumerate(scenes, 1):
            folder = args.job / f"ca-{i:02}-{tag}"
            folder.mkdir(exist_ok=True)
            sc = {"narration": fixture["narration"], "tts": {"engine": engine}}
            if engine == "omnivoice":
                sc["tts"]["voice"] = str(args.voice.resolve())
            items.append((folder, sc, validity.voice_inputs(sc)))
        result = isolated(build_voices, items, mode)
        errors = [f"{name}: {row['error']}" for name, row in result.items() if "error" in row]
        if errors:
            raise RuntimeError("\n".join(errors))

    lines = ["# Nghe đối chứng GĐ4", "",
             "Nghe đủ âm Hàn, rồi ghi âm sắc, âm lượng, nhịp ở điểm nối và cách đọc ưu tiên.", ""]
    for i, fixture in enumerate(scenes, 1):
        lines += [f"## Ca {i:02}", "", fixture["narration"], "",
                  "| Cách đọc | WAV | Đủ tiếng Hàn? | Âm sắc / âm lượng / nhịp |",
                  "| --- | --- | --- | --- |"]
        for tag, _, _ in modes:
            link = f"ca-{i:02}-{tag}/voice.wav"
            lines.append(f"| {tag} | [Nghe]({link}) | | |")
        if args.tai_hien_h4:
            link = f"ca-{i:02}-h4.wav"
            try:
                isolated(raw_vieneu, fixture["narration"], args.job / link)
            except Exception as e:
                print(f"Ca {i:02} VieNeu đọc thẳng (H4): {e}")
                lines.append("| VieNeu đọc thẳng (H4) | Không tạo được WAV, xem log | | |")
            else:
                lines.append(f"| VieNeu đọc thẳng (H4) | [Nghe]({link}) | | |")
        lines.append("")
    (args.job / "nghe.md").write_text("\n".join(lines), encoding="utf-8")
    print(args.job / "nghe.md")


if __name__ == "__main__":
    main()
