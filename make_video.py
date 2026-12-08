"""Chạy trọn: 1 chủ đề → video TikTok whiteboard có giọng đọc.

  1. LLM (Qwen3.6-35B-A3B) viết kịch bản      → jobs/<slug>/script.json
  2. Sinh ảnh từng cảnh (FLUX.2 Klein)         → jobs/<slug>/scene_XX/image.png
  3. Định vị từng vật thể trong ảnh (Qwen3.6 nhìn ảnh)  → scene_XX/regions.json
     Mỗi cảnh: tách nét theo vật thể → giọng đọc → whisper → render (vật nào được nhắc thì vẽ lúc đó) → scene_XX/scene.mp4
  4. Ghép các cảnh (chuyển cảnh trượt giấy 0.4s) + nhạc nền (tự giảm khi có lời) + chuẩn âm lượng -14 LUFS → jobs/<slug>/final.mp4
     + ảnh bìa tiêu đề + hình cảnh 1 (nếu chưa có)                            → jobs/<slug>/cover.jpg

Kịch bản và ảnh đã có được giữ lại. WAV, video cảnh và final được tái sử dụng khi dấu còn khớp.
Mỗi bước nặng (LLM, sinh ảnh, giọng + whisper) chạy trong 1 tiến trình con riêng: xong là thoát,
macOS thu hồi hết bộ nhớ → các model không bao giờ nằm cùng lúc trong RAM (vừa 32GB).

Chạy: python make_video.py "Tại sao nên uống nước buổi sáng" [--seeds 2] [--tts-engine vieneu] [--voice "Ngọc Huyền"] [--music nhac.mp3]
      [--style ink]   (color = nét đen + tô màu, ink = chỉ nét đen như whiteboard cổ điển)
      --voice assets/voices/giong-cua-toi.wav → clone giọng từ file ghi âm
"""
import argparse
import filecmp
import json
import multiprocessing
import re
import shutil
import subprocess
import time
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import cover, image_gen, validity
from pipeline.validity import (TRANSITION, TRANSITION_SECONDS, elements, load_script, regions, scene_dir)

ROOT = Path(__file__).resolve().parent


def slugify(text):
    text = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "video"


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(path)], capture_output=True, text=True, check=True).stdout)


def concat(clips, out, transition=TRANSITION, d=TRANSITION_SECONDS):
    """Ghép các cảnh. Có transition: hình 2 cảnh chồng nhau d giây; tiếng không crossfade mà cắt d giây
    cuối mỗi cảnh trước (đoạn giữ khung cuối, vốn im lặng) → lời đọc không bị nhỏ đi hay lệch."""
    if not transition or len(clips) < 2:
        lst = out.parent / "concat.txt"
        lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
        lst.unlink()
        return "copy"
    durs = [duration(c) for c in clips]
    graph, prev, offset = [], "[0:v]", 0.0
    for i in range(1, len(clips)):
        offset += durs[i - 1] - d
        graph.append(f"{prev}[{i}:v]xfade=transition={transition}:duration={d}:offset={offset:.3f}[v{i}]")
        prev = f"[v{i}]"
    graph += [f"[{i}:a]atrim=0:{durs[i] - d:.3f},asetpts=PTS-STARTPTS[a{i}]" for i in range(len(clips) - 1)]
    last = len(clips) - 1
    graph.append("".join(f"[a{i}]" for i in range(last)) + f"[{last}:a]concat=n={len(clips)}:v=0:a=1[a]")
    inputs = [x for c in clips for x in ("-i", str(c))]
    backend = "h264_videotoolbox"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(graph),
           "-map", prev, "-map", "[a]", "-c:v", backend, "-b:v", "10M", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    try:
        subprocess.run(cmd, check=True, stderr=subprocess.PIPE, text=True)
    except subprocess.CalledProcessError as exc:
        if not _videotoolbox_error(exc.stderr or ""):
            if exc.stderr:
                print(exc.stderr, flush=True)
            raise
        print(f"  VideoToolbox lỗi: {exc.stderr.strip()} — thử lại bằng libx264", flush=True)
        cmd[cmd.index("-c:v") + 1] = backend = "libx264"
        subprocess.run(cmd, check=True)
    return backend


def _videotoolbox_error(stderr):
    for line in stderr.lower().splitlines():
        if re.search(r"unknown encoder ['\"]h264_videotoolbox['\"]", line):
            return True
        if "[h264_videotoolbox @" in line and any(
            msg in line for msg in ("-12908", "cannot create compression session", "error creating compression session",
                                    "error while opening encoder")
        ):
            return True
    return False


def finish_audio(video, out, music=None, music_volume=validity.MUSIC_VOLUME):
    """Trộn nhạc nền (lặp cho đủ dài, nhỏ lại khi có giọng nói, fade-out 2s cuối) rồi chuẩn loudness TikTok."""
    dur = duration(video)
    loud = "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000"
    if music:
        inputs = ["-i", str(video), "-stream_loop", "-1", "-i", str(music)]
        graph = (f"[0:a]asplit[voice][key];[1:a]volume={music_volume}[bg];"
                 "[bg][key]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=500[duck];"
                 f"[voice][duck]amix=inputs=2:duration=first:normalize=0,"
                 f"afade=t=out:st={max(0.0, dur - 2):.2f}:d=2,{loud}[a]")
    else:
        inputs, graph = ["-i", str(video)], f"[0:a]{loud}[a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", graph,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(out)], check=True)


def isolated(fn, *args):
    """Chạy fn trong tiến trình con mới; trả kết quả khi tiến trình đã thoát (bộ nhớ đã được trả lại).
    Lý do: giải phóng model trong cùng tiến trình không trả hết RAM (đo được: còn ~10GB sau khi xoá LLM)."""
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as ex:
        return ex.submit(fn, *args).result()


# --- các bước chạy trong tiến trình con (phải là hàm cấp module để truyền sang được) ---

def _write_script(topic, seconds, path):
    from pipeline import script_llm

    script = script_llm.ScriptWriter().write(topic, seconds)
    Path(path).write_text(json.dumps(script, ensure_ascii=False, indent=1))


def _fill_script(script):
    from pipeline.script_llm import ScriptWriter

    return ScriptWriter().fill(script)


def _gen_images(items, seeds, model, style):
    gen = image_gen.Generator(model)
    for subject, d, objects in items:
        print(f"  {Path(d).name}: {subject}", flush=True)
        image_gen.generate_candidates(gen, subject, Path(d) / "gen", style, seeds, objects=objects)


def _score_candidates(items):
    import cv2
    from pipeline import locate, scene, strokes

    locator = locate.Locator()
    for _, folder, objects, has_text in items:
        d = Path(folder) / "gen"
        scores = d / "scores.json"
        data = validity.read_json(scores)
        box = scene.BOX_WITH_TEXT if has_text else scene.BOX
        for row in data["results"]:
            path = d / row["path"]
            sha = validity.digest(path)
            if row.get("location_inputs") == [sha, objects, list(box)]:
                continue
            boxes = locator.find(path, objects)
            found = [b for b in boxes if b]
            row.update(boxes=boxes, coverage=0, location_inputs=[sha, objects, list(box)])
            if found:
                _, ink, labels, meta = strokes.extract(cv2.imread(str(path), cv2.IMREAD_UNCHANGED),
                                                       box=box, regions=found)
                counts = strokes.ink_counts(ink, labels)
                row["coverage"] = sum(
                    strokes.drawable_region(region, el, int(counts[el["id"]]) if el["id"] < len(counts) else 0,
                                            meta["canvas"])
                    for region, el in zip(found, meta["elements"]))
            print(f"  {d.parent.name}, seed {row['seed']}: đủ nét {row['coverage']}/{len(objects)} vật thể", flush=True)
        validity.write_json(scores, data)


def _locate(items):
    from pipeline import locate

    loc = locate.Locator()
    results = {}
    for image, objects, out, image_sha256 in items:
        start = time.perf_counter()
        boxes = loc.find(image, objects)
        print(f"  {Path(out).parent.name}: " + ", ".join(f"{o} {'✓' if b else '✗'}" for o, b in zip(objects, boxes)),
              flush=True)
        if validity.digest(image) != image_sha256:
            raise RuntimeError(f"Ảnh đã đổi trong lúc định vị: {image}")
        validity.write_json(Path(out), {"objects": objects, "boxes": boxes, "image_sha256": image_sha256})
        results[Path(out).parent.name] = time.perf_counter() - start
    return results


def _build_scenes(scene_files):
    from pipeline import scene

    results = {}
    for f in scene_files:
        name = f.parent.name
        print(f"  {name}", flush=True)
        start = time.perf_counter()
        row = results[name] = {}
        try:
            scene.run(f, timings=row)
        except Exception as e:
            row["error"] = str(e) or type(e).__name__
        row["seconds"] = time.perf_counter() - start
    return results


# --- 4 bước trên 1 thư mục job (dùng chung cho make() và ui.py); i = chỉ số cảnh từ 0 ---

def write_script(job, topic, seconds=(45, 70)):
    Path(job).mkdir(parents=True, exist_ok=True)
    isolated(_write_script, topic, seconds, str(Path(job) / "script.json"))


def _check_omnivoice(job, scenes, voice, tts_engine):
    checked = set()
    for i, scene in enumerate(scenes):
        saved = validity.read_json(scene_dir(job, i) / "scene.json")
        opts = validity.scene_tts(saved, voice, tts_engine)
        has_korean = validity.tts.HANGUL.search(scene.get("narration", ""))
        if opts["engine"] != "omnivoice" and not has_korean:
            continue
        ref = validity.tts.korean_voice(opts["engine"], opts["voice"])
        if ref not in checked:
            try:
                validity.tts.omnivoice_settings(ref)
            except (OSError, ValueError) as e:
                if has_korean:
                    raise ValueError(f"Cảnh {i + 1}: lời có Hangul cần OmniVoice: {e}") from e
                raise
            checked.add(ref)


def import_script(raw, job=None, *, voice=None, tts_engine=None):
    """Nhập JSON đã duyệt vào job và trả thư mục cùng cảnh báo."""
    from pipeline import script_llm

    script = script_llm.parse_import(raw)
    job = Path(job) if job else ROOT / "jobs" / slugify(script["title"])
    _check_omnivoice(job, script["scenes"], voice, tts_engine)
    original = [sc["narration"] for sc in script["scenes"]]
    if any(key not in sc for sc in script["scenes"] for key in script_llm.OPTIONAL_FIELDS):
        filled = isolated(_fill_script, script)
        for i, sc in enumerate(filled["scenes"], 1):
            if sc["narration"] != original[i - 1]:
                raise ValueError(f"Cảnh {i}: lời gốc đã đổi sau khi điền trường thiếu.")
        script = script_llm.parse_import(json.dumps(filled, ensure_ascii=False))
    errors = script_llm.validate(script, imported=True)
    hard_errors = [error for error in errors if not script_llm.only_soft([error])]
    if hard_errors:
        raise ValueError("\n".join(hard_errors))
    warnings = errors
    for i, sc in enumerate(script["scenes"], 1):
        words = len(sc["narration"].split())
        if words > 45:
            warnings.append(f"Cảnh {i}: lời thoại có {words} từ, có thể quá dài.")
        sc["subtitle_source"] = "original"
    script["topic"] = script["title"]
    job.mkdir(parents=True, exist_ok=True)
    validity.write_json(job / "script.json", script)
    return job, warnings


def gen_images(job, scenes, seeds=2, model="flux2-klein-4b", style="color"):
    """Sinh thêm seed, ưu tiên đủ vật thể và lưu ảnh thắng cùng khung định vị."""
    script = load_script(job)
    items = []
    for i in scenes:
        sc = script["scenes"][i]
        objects = [e["object"] for e in elements(sc)]
        items.append((sc["image_subject"], str(scene_dir(job, i)), objects if all(objects) else [],
                      bool(sc.get("on_screen_text", "").strip())))
    if not items:
        return
    isolated(_gen_images, [(subject, d, objects) for subject, d, objects, _ in items], seeds, model, style)
    to_score = [item for item in items if item[2]]
    if to_score:
        isolated(_score_candidates, to_score)
    for _, folder, objects, _ in items:
        d = Path(folder)
        data = validity.read_json(d / "gen" / "scores.json")
        best, row = image_gen.select_best(d / "gen", data, coverage=bool(objects))
        dst = d / "image.png"
        if not (dst.exists() and filecmp.cmp(best, dst, shallow=False)):
            with TemporaryDirectory(dir=d) as tmp:
                staged = Path(tmp) / dst.name
                shutil.copy(best, staged)
                staged.replace(dst)
        if objects:
            validity.write_json(d / "regions.json", {"objects": objects, "boxes": row["boxes"],
                                                     "image_sha256": validity.digest(best)})


def build_scenes(job, scenes, voice=None, style=None, *, force=False, report=None, tts_engine=None):
    from pipeline import scene

    job = Path(job)
    standalone = report is None
    if standalone:
        report = {}
    script = load_script(job)
    rows = report["scenes"] = {}
    steps = report.setdefault("steps", {})
    steps.update(tts=0.0, locate=0.0, render=0.0)
    configs, voices = {}, {}
    try:
        for i in scenes:
            d = scene_dir(job, i)
            sc = validity.scene_config(d, script["scenes"][i], voice, style, tts_engine=tts_engine)
            configs[d] = (i, sc)
            row = rows[d.name] = {"tts": {"seconds": 0.0, "reason": "WAV hợp lệ"},
                                  "render": {"seconds": 0.0, "reason": "Chưa kiểm tra cảnh"},
                                  "locate": {"seconds": 0.0, "reason": "Có khung hoặc không cần định vị"}}
            start = time.perf_counter()
            try:
                inputs = validity.voice_inputs(sc)
                if not validity.valid(d / "voice.wav", "voice.json", inputs):
                    group = "omnivoice" if "korean" in inputs else inputs["engine"]
                    voices.setdefault(group, []).append((d, sc, inputs))
                    row["tts"]["reason"] = "WAV thiếu hoặc cũ"
            except (OSError, KeyError, TypeError, ValueError) as e:
                row["tts"]["error"] = str(e)
                raise RuntimeError(f"{d.name}: {e}") from e
            finally:
                row["check_voice_seconds"] = time.perf_counter() - start

        errors, failed_omnivoice = [], set()
        for engine, items in voices.items():
            start = time.perf_counter()
            results = isolated(scene.build_voices, items)
            steps["tts"] += time.perf_counter() - start
            for name, result in results.items():
                rows[name]["tts"].update(result)
                if "error" in result:
                    errors.append(f"{name}: {result['error']}")
                    if engine == "omnivoice":
                        failed_omnivoice.add(name)
        if len(errors) > len(failed_omnivoice):
            raise RuntimeError("Lỗi TTS — " + "; ".join(errors))
        configs = {d: config for d, config in configs.items() if d.name not in failed_omnivoice}

        locate_items = [(str(d / "image.png"), sc["objects"], str(d / "regions.json"), validity.digest(d / "image.png"))
                        for d, (_, sc) in configs.items() if all(sc["objects"]) and sc["regions"] is None]
        if locate_items:
            start = time.perf_counter()
            located = isolated(_locate, locate_items)
            steps["locate"] = time.perf_counter() - start
            for d, (i, sc) in configs.items():
                if d.name in located:
                    sc["regions"] = regions(d, script["scenes"][i])
                    rows[d.name]["locate"] = {"seconds": located[d.name], "reason": "Khung thiếu hoặc cũ"}
                    if sc["regions"] is None:
                        raise RuntimeError(f"{d.name}: chưa có khung hợp lệ sau định vị")

        files = []
        for d, (_, sc) in configs.items():
            start = time.perf_counter()
            stamp = validity.scene_mark(d, sc)
            if force or not stamp:
                rows[d.name]["render"]["reason"] = "Yêu cầu dựng lại" if force else "Cảnh thiếu hoặc cũ"
                path = d / "scene.json"
                validity.write_json(path, sc)
                files.append(path)
            else:
                rows[d.name]["render"]["reason"] = "Cảnh hợp lệ"
            rows[d.name]["check_scene_seconds"] = time.perf_counter() - start
        if files:
            start = time.perf_counter()
            results = isolated(_build_scenes, files)
            steps["render"] = time.perf_counter() - start
            for name, result in results.items():
                rows[name]["render"].update(result)
                if "error" in result:
                    errors.append(f"{name}: {result['error']}")
        if errors:
            stage = "TTS/dựng" if failed_omnivoice else "dựng"
            raise RuntimeError(f"Lỗi {stage} — " + "; ".join(errors))
    finally:
        if standalone:
            validity.write_json(job / "timings.json", report)


def finish(job, music=None, *, report=None):
    """Ghép cảnh hợp lệ, chuẩn âm lượng và tạo bìa khi chưa có."""
    job = Path(job)
    final = job / "final.mp4"
    standalone = report is None
    if standalone:
        report = validity.read_json(job / "timings.json")
    result = report["final"] = {"reason": "Đang kiểm tra", "backend": None, "concat_seconds": 0.0,
                                "audio_seconds": 0.0, "cover_seconds": 0.0}
    start = time.perf_counter()
    try:
        inputs = validity.final_inputs(job, music)
        if not inputs or not inputs["scenes"]:
            raise RuntimeError("Cần dựng đủ cảnh hợp lệ trước khi xuất video")
        if validity.valid(final, "final.json", inputs):
            result["reason"] = "Final hợp lệ"
        else:
            result["reason"] = "Final thiếu hoặc cũ"
            with TemporaryDirectory(dir=job) as tmp:
                joined, temp = Path(tmp) / "joined.mp4", Path(tmp) / final.name
                clips = [scene_dir(job, i) / "scene.mp4" for i in range(len(inputs["scenes"]))]
                stage = time.perf_counter()
                result["backend"] = concat(clips, joined, inputs["transition"], inputs["transition_seconds"])
                result["concat_seconds"] = time.perf_counter() - stage
                stage = time.perf_counter()
                finish_audio(joined, temp, music)
                validity.video_duration(temp)
                result["audio_seconds"] = time.perf_counter() - stage
                if validity.final_inputs(job, music) != inputs:
                    raise RuntimeError("Đầu vào đã đổi trong lúc xuất video")
                validity.publish(temp, final, "final.json", inputs)
        if not (job / "cover.jpg").exists():
            stage = time.perf_counter()
            cover.make(job)
            result["cover_seconds"] = time.perf_counter() - stage
        return final
    except Exception as e:
        result["error"] = str(e)
        raise
    finally:
        result["seconds"] = time.perf_counter() - start
        if standalone:
            validity.write_json(job / "timings.json", report)


def make(topic=None, seeds=2, voice=None, seconds=(45, 70), image_model="flux2-klein-4b", job=None,
         music=None, style="color", *, script_path=None, tts_engine=None):
    t_all = time.perf_counter()
    steps = {"script": 0.0, "images": 0.0}
    report = {"steps": steps}
    if script_path is not None:
        job, warnings = import_script(Path(script_path).read_text(encoding="utf-8"), job,
                                      voice=voice, tts_engine=tts_engine)
        steps["script"] = time.perf_counter() - t_all
        for warning in warnings:
            print(f"  ! {warning}")
    else:
        job = Path(job) if job else ROOT / "jobs" / slugify(topic)
    try:
        if not (job / "script.json").exists():
            _check_omnivoice(job, [{}], voice, tts_engine)
            print("① Viết kịch bản...")
            start = time.perf_counter()
            write_script(job, topic, seconds)
            steps["script"] = time.perf_counter() - start
        script = load_script(job)
        n = len(script["scenes"])
        if script_path is None:
            _check_omnivoice(job, script["scenes"], voice, tts_engine)
        print(f"   {script.get('title', topic)} — {n} cảnh")

        todo = [i for i in range(n) if not (scene_dir(job, i) / "image.png").exists()]
        if todo:
            print(f"② Sinh ảnh {len(todo)} cảnh × {seeds} seed...")
            start = time.perf_counter()
            gen_images(job, todo, seeds, image_model, style)
            steps["images"] = time.perf_counter() - start

        print("③ Kiểm tra và dựng cảnh...")
        build_scenes(job, range(n), voice, style, report=report, tts_engine=tts_engine)
        final = finish(job, music, report=report)
        print(f"④ Xong: {final}  (tổng {time.perf_counter() - t_all:.0f}s)")
        return final
    finally:
        report["seconds"] = time.perf_counter() - t_all
        if job.is_dir():
            validity.write_json(job / "timings.json", report)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("topic", nargs="?")
    source.add_argument("--script", type=Path, help="file JSON kịch bản đã duyệt")
    ap.add_argument("--seeds", type=int, default=2, help="số ảnh thử mỗi cảnh, giữ ảnh điểm cao nhất")
    ap.add_argument("--tts-engine", choices=list(validity.tts.DEFAULT_VOICE))
    ap.add_argument("--voice")
    ap.add_argument("--seconds", default="45,70")
    ap.add_argument("--image-model", choices=image_gen.MODELS, default="flux2-klein-4b")
    ap.add_argument("--job", help="thư mục job (mặc định jobs/<slug chủ đề>)")
    ap.add_argument("--music", help="file nhạc nền không bản quyền (mp3/wav...), bỏ trống = không nhạc")
    ap.add_argument("--style", choices=list(image_gen.STYLES), default="color", help="kiểu hình vẽ")
    args = ap.parse_args()
    try:
        seconds = (45, 70) if args.script else tuple(int(x) for x in args.seconds.split(","))
        make(args.topic, args.seeds, args.voice, seconds, args.image_model, args.job,
             args.music, args.style, script_path=args.script, tts_engine=args.tts_engine)
    except (OSError, ValueError) as e:
        if not args.script and args.tts_engine != "omnivoice":
            raise
        ap.error(str(e))


if __name__ == "__main__":
    main()
