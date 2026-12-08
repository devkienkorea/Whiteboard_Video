"""Chạy trọn 1 cảnh: ảnh + lời thoại → video có giọng đọc, mỗi vật thể được vẽ đúng lúc được nhắc tới.

scene.json:
{
  "image": "sample.png",                      # đường dẫn tương đối theo file scene.json
  "narration": "Ngày xưa có một đám mây ...",
  "cues": ["đám mây", "mặt trời", "ngôi nhà"], # cụm từ kích hoạt từng vật thể, theo thứ tự trong strokes.json
  "regions": [[0.1, 0.0, 0.5, 0.3], null, ...], # (tuỳ chọn) khung từng vật thể [x0, y0, x1, y1] tỉ lệ theo ảnh,
                                              # song song với cues → tách nét theo vật thể; null = không định vị được
  "text": "Ngủ đủ 8 tiếng",                   # (tuỳ chọn) chữ viết tay đầu cảnh, hình thu nhỏ xuống nhường chỗ
  "tts": {"engine": "vieneu", "voice": "Ngọc Huyền", "speed": 1.0}
}

Chạy: python -m pipeline.scene jobs/demo/scene.json
Đầu ra cùng thư mục: voice.wav, words.json, subs.srt, scene.mp4
"""
import argparse
import json
import time
import wave
from tempfile import TemporaryDirectory
from pathlib import Path

import cv2

from pipeline import align, render, strokes, tts, validity

LEAD = validity.RENDER_LEAD  # mực bắt đầu chạm giấy sớm hơn lời nói một chút
BOX = (0.05, 0.10, 0.90, 0.62)            # vùng đặt hình (x, y, w, h theo tỉ lệ khung)
BOX_WITH_TEXT = (0.05, 0.22, 0.90, 0.50)  # có chữ on-screen: chữ ở 9–21%, hình thu xuống dưới


def build_voices(items):
    """Ghi các WAV của một engine trong cùng tiến trình con, trả kết quả từng cảnh."""
    results = {}
    if items and (items[0][2]["engine"] == "omnivoice" or "korean" in items[0][2]):
        return _build_omnivoice(items)
    if items and items[0][2]["engine"] == "piper":
        items = sorted(items, key=lambda item: item[2]["voice"])
    for d, sc, inputs in items:
        start = time.perf_counter()
        result = results[d.name] = {}
        try:
            with TemporaryDirectory(dir=d) as tmp:
                temp = Path(tmp) / "voice.wav"
                tts.synthesize(sc["narration"], temp, **tts.options(sc.get("tts", {})))
                _publish_voice(temp, d, sc, inputs)
        except Exception as e:
            result["error"] = str(e) or type(e).__name__
        result["seconds"] = time.perf_counter() - start
    return results


def _publish_voice(temp, d, sc, inputs, *, segment_frames=None):
    wav_duration(temp)
    if validity.voice_inputs(sc) != inputs:
        raise RuntimeError("Đầu vào giọng đã đổi trong lúc đọc")
    validity.publish(temp, d / "voice.wav", "voice.json", inputs, segment_frames=segment_frames)


def _build_omnivoice(items):
    """Chỉ đóng dấu các cảnh có đủ đoạn hợp lệ sau khi worker đã thoát."""
    with TemporaryDirectory(dir=items[0][0].parent) as tmp:
        batch = []
        for i, (_, sc, inputs) in enumerate(items):
            voice = tts.options(sc["tts"])["voice"]
            ref = tts.korean_voice(inputs["engine"], voice)
            batch.append((Path(tmp) / f"{i}.wav", ref, {**inputs, "voice_path": voice}))
        results, _ = tts.omnivoice_batch(batch)
        for (temp, _, _), (d, sc, inputs), result in zip(batch, items, results):
            if "error" not in result:
                try:
                    _publish_voice(temp, d, sc, inputs, segment_frames=result.pop("segment_frames", None))
                except (OSError, ValueError, RuntimeError, wave.Error, EOFError) as e:
                    result["error"] = str(e)
    return {d.name: result for (d, _, _), result in zip(items, results)}


def wav_duration(path):
    with wave.open(str(path), "rb") as wav:
        frames = wav.getnframes()
        if not frames or len(wav.readframes(frames)) != frames * wav.getnchannels() * wav.getsampwidth():
            raise ValueError(f"WAV thiếu dữ liệu: {path}")
        return frames / wav.getframerate()


def cue_rows(sc, meta, words, ink, labels):
    """Ghép vật thể gốc, token cue và nhóm nét mà renderer dùng."""
    elements = meta["elements"]
    counts = strokes.ink_counts(ink, labels) if elements else []
    boxes = sc.get("regions")
    objects = sc.get("objects", [])
    merged = {int(child): parent for child, parent in meta.get("merged_elements", {}).items()}
    rows, after, group = [], 0.0, 0
    for i, cue in enumerate(sc.get("cues", [])):
        obj = objects[i] if i < len(objects) else ""
        box = boxes[i] if boxes is not None and i < len(boxes) else None
        el = None
        if (boxes is None or box) and group < len(elements):
            el = elements[group]
            group += 1
        idx = align.find_cue_index(words, cue, after) if cue else None
        t = words[idx]["start"] if idx is not None else None
        if t is not None:
            after = t
        e = el["id"] if el else None
        pixels = int(counts[e]) if e is not None and e < len(counts) else 0
        warning = None
        if e in merged:
            warning = f"đã gộp nét liền vào nhóm {merged[e]}, cue này không có lượt vẽ riêng"
        elif cue and (el is None or not strokes.drawable_region(box, el, pixels, meta["canvas"])):
            warning = "thiếu nét (không có khung/đường vẽ hoặc vùng quá nhỏ)"
        rows.append({"cue": cue, "object": obj, "token": idx, "seconds": t, "element": e,
                     "ink_pixels": pixels, "warning": warning, "merged_into": merged.get(e)})
    return rows


def cue_starts(meta, rows, lead):
    times = {row["element"]: max(0.0, row["seconds"] - lead)
             for row in rows if row["seconds"] is not None and not row.get("merged_into")}
    return [times.get(el["id"]) for el in meta["elements"]]


def run(scene_path, lead=LEAD, *, timings=None):
    scene_path = Path(scene_path)
    job = scene_path.parent
    sc = json.loads(scene_path.read_text())
    voice_wav = job / "voice.wav"
    voice = validity.valid(voice_wav, "voice.json", validity.voice_inputs(sc))
    if not voice:
        raise RuntimeError(f"{job.name}: chưa có WAV hợp lệ")
    image_sha256 = validity.digest(job / sc["image"])
    secs = wav_duration(voice_wav)
    clock = time.perf_counter()

    def step(name, msg):
        nonlocal clock
        now = time.perf_counter()
        elapsed = now - clock
        if timings is not None:
            timings[name] = elapsed
        print(f"  [{elapsed:5.1f}s] {msg}")
        clock = now

    # 1. tách nét (bỏ qua nếu ảnh, vùng đặt hình và khung vật thể chưa đổi → giữ được thứ tự vẽ đã sửa tay)
    image = (job / sc["image"]).resolve()
    meta_path = job / "strokes.json"
    text = sc.get("text", "").strip()
    box = list(BOX_WITH_TEXT if text else BOX)
    cues = sc.get("cues", [])
    found = [(c, r) for c, r in zip(cues, sc.get("regions") or []) if r]
    regions = [r for _, r in found] or None
    old = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    if (old.get("extraction_version") != strokes.EXTRACTION_VERSION
            or old.get("image_sha256") != image_sha256
            or old.get("box", list(BOX)) != box or old.get("regions") != regions):
        color, ink, labels, meta = strokes.extract(cv2.imread(str(image), cv2.IMREAD_UNCHANGED), box=box,
                                                   regions=regions)
        meta["extraction_version"] = strokes.EXTRACTION_VERSION
        meta["regions"] = regions
        meta["image_sha256"] = image_sha256
        cv2.imwrite(str(job / "color.png"), color)
        cv2.imwrite(str(job / "ink.png"), ink)
        cv2.imwrite(str(job / "labels.png"), labels)
        cv2.imwrite(str(job / "preview.png"), strokes.draw_preview(color, meta))
        validity.write_json(meta_path, meta)
    inputs = validity.scene_inputs(job, sc, voice, lead)
    if inputs["image_sha256"] != image_sha256:
        raise RuntimeError(f"{job.name}: ảnh đã đổi trong lúc tách nét")
    meta = json.loads(meta_path.read_text())
    n_elem = len(meta["elements"])
    step("strokes_seconds", f"tách nét: {n_elem} vật thể")

    # 2. Căn theo chuỗi đọc rồi trả mốc về đúng chữ kịch bản.
    words, ratio = align.align_segments(voice_wav, voice["inputs"]["segments"],
                                       job / "words.json", job / "subs.srt",
                                       **({"segment_frames": voice["segment_frames"]}
                                          if "segment_frames" in voice else {}))
    step("align_seconds", f"whisper: khớp {ratio:.0%} kịch bản")

    # 3. mốc bắt đầu vẽ từng vật thể
    rows = cue_rows(sc, meta, words, cv2.imread(str(job / "ink.png"), cv2.IMREAD_GRAYSCALE),
                    cv2.imread(str(job / "labels.png"), cv2.IMREAD_UNCHANGED))
    starts = cue_starts(meta, rows, lead)
    warnings = []
    for row in rows:
        cue, t = row["cue"], row["seconds"]
        if row["warning"]:
            msg = f"{job.name}: {row['object'] or cue} (cue '{cue}', {row['ink_pixels']} px mực): {row['warning']}"
            warnings.append(msg)
            print(f"  ! {msg}")
        if cue and t is None:
            print(f"  ! không tìm thấy cụm '{cue}' trong lời đọc → vẽ ngay sau vật trước")
        if row["merged_into"]:
            continue
        print(f"    vật thể {row['object'] or '-'}: {cue or '-'} → "
              f"{'%.2fs' % max(0.0, t - lead) if t is not None else 'nối tiếp'}")
    if timings is not None and warnings:
        timings["warnings"] = warnings

    step("cue_seconds", "đặt mốc vẽ")

    # 4. render + ghép giọng
    out = job / "scene.mp4"
    with TemporaryDirectory(dir=job) as tmp:
        temp = Path(tmp) / out.name
        render.render(job, temp, duration=secs + 0.8, starts=starts, audio=voice_wav, words=words, text=text)
        validity.video_duration(temp)
        current_voice = validity.valid(voice_wav, "voice.json", validity.voice_inputs(sc))
        if validity.scene_inputs(job, sc, current_voice, lead) != inputs:
            raise RuntimeError(f"{job.name}: đầu vào cảnh đã đổi trong lúc dựng")
        validity.publish(temp, out, "build.json", inputs)
    step("encode_seconds", f"render xong → {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene", help="file scene.json")
    args = ap.parse_args()
    from make_video import isolated
    from pipeline import scene

    path = Path(args.scene)
    sc = json.loads(path.read_text())
    inputs = validity.voice_inputs(sc)
    if not validity.valid(path.parent / "voice.wav", "voice.json", inputs):
        result = isolated(scene.build_voices, [(path.parent, sc, inputs)])[path.parent.name]
        if "error" in result:
            raise RuntimeError(f"{path.parent.name}: {result['error']}")
    isolated(scene.run, path)


if __name__ == "__main__":
    main()
