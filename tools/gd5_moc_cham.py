"""Đo mốc cue và khung chạm theo lịch dựng đã lưu của một job GĐ5."""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2
import numpy as np

from pipeline import render, scene, validity
from pipeline.script_llm import CUE_GAP

FPS = 30


def first_contacts(steps):
    """Khung đầu tiên có nét vẽ theo cùng cách làm tròn của renderer."""
    first, t = {}, 0.0
    for kind, duration, data in steps:
        if kind == "draw":
            first.setdefault(data[0], round(t * FPS) / FPS)
        t += duration
    return first


def close_cues(rows):
    tokens = [r["token"] for r in rows if r["token"] is not None]
    return any(b - a < CUE_GAP for a, b in zip(tokens, tokens[1:]))


def export_frames(d, out, rows):
    video = d / "scene.mp4"
    last = int(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
        "-of", "csv=p=0", str(video)
    ], text=True).strip()) - 1
    frames = {"dau": 0, "cuoi": last}
    frames.update({f"cue_{i}": min(last, round(r["seconds"] * FPS))
                   for i, r in enumerate(rows, 1) if r["seconds"] is not None})
    out.mkdir(parents=True, exist_ok=True)
    for label, n in frames.items():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"select=eq(n\\,{n})",
                        "-frames:v", "1", str(out / f"{d.name}_{label}.png")], check=True)


def split_ink_stats(ink, labels):
    """Đếm mảng mực liên thông 8 hướng có nhiều nhãn và tổng số nhãn vượt quá một."""
    _, components = cv2.connectedComponents((ink > 0).astype(np.uint8), connectivity=8)
    valid = (components > 0) & (labels > 0)
    pairs = np.unique(np.column_stack((components[valid], labels[valid])), axis=0)
    counts = np.bincount(pairs[:, 0])
    return int(np.count_nonzero(counts >= 2)), int(np.maximum(counts - 1, 0).sum())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job", type=Path)
    ap.add_argument("--frames", type=Path, help="thư mục lưu PNG đầu cảnh, tại cue và cuối cảnh")
    ap.add_argument("--legacy-render", type=Path, help="render.py của bản đã dựng, dùng khi đo video cũ")
    args = ap.parse_args()
    legacy = None
    if args.legacy_render:
        spec = importlib.util.spec_from_file_location("legacy_render", args.legacy_render)
        legacy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(legacy)
    scheduler = legacy if legacy else render
    hand = "bật" if getattr(scheduler, "SHOW_HAND", True) else "tắt"
    print(f"Lịch đo · bàn tay {hand}")
    print("Cảnh | Vật thể | Cue | Mốc cue | Mốc chạm | Chạm − cue | Kết quả")
    dirs = sorted(args.job.glob("scene_*"))
    if not dirs:
        ap.error("Không tìm thấy cảnh trong job")
    split_counts = []
    for d in dirs:
        sc = validity.read_json(d / "scene.json")
        meta = validity.read_json(d / "strokes.json")
        words = validity.read_json(d / "words.json")
        if isinstance(words, dict):
            words = words["words"]
        ink = cv2.imread(str(d / "ink.png"), cv2.IMREAD_GRAYSCALE)
        labels = cv2.imread(str(d / "labels.png"), cv2.IMREAD_UNCHANGED)
        split_counts.append((d.name, *split_ink_stats(ink, labels)))
        rows = scene.cue_rows(sc, meta, words, ink, labels)
        starts = scene.cue_starts(meta, rows, validity.RENDER_LEAD)
        text = sc.get("text", "").strip()
        lines = render.text_layer(text, *meta["canvas"])[1] if text else []
        duration = scene.wav_duration(d / "voice.wav") + 0.8
        if not hasattr(scheduler, "drawing_steps"):
            groups, outro = legacy.build_timeline(meta, 1800, 3000, 0.6, *meta["canvas"], lines)
            steps = legacy.schedule(groups, ([0.0] + starts) if text else starts, end=duration - 1.0 - outro[1])
        else:
            steps = scheduler.drawing_steps(meta, lines, starts, duration)
        contacts = first_contacts(steps)
        gap = close_cues(rows)
        for row in rows:
            cue, touch = row["seconds"], contacts.get(row["merged_into"] or row["element"])
            delta = touch - cue if cue is not None and touch is not None else None
            if row["merged_into"]:
                result = f"GỘP (chạm theo nhóm {row['merged_into']})"
            elif cue is None:
                result = "KHÔNG TÌM THẤY CUE"
            elif delta is None:
                result = "LỖI L3 · không chạm"
            elif gap:
                result = "GHI RIÊNG (CUE_GAP)"
            else:
                result = "ĐẠT" if abs(delta) <= 0.300000001 else "LỖI L1"
            if row["warning"]:
                result += f" · L3 {row['warning']} ({row['ink_pixels']} px)"
            times = ["—" if t is None else f"{t:.3f}" for t in (cue, touch, delta)]
            print(" | ".join([d.name, row["object"] or "—", row["cue"], *times, result]))
        if args.frames:
            export_frames(d, args.frames, rows)

    print("Cảnh | Mảng mực bị chia | Nhãn vượt quá một trên các mảng")
    for name, count, extra in split_counts:
        print(f"{name} | {count} | {extra}")


if __name__ == "__main__":
    main()
