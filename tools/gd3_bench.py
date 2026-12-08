"""Đo OmniVoice từ lúc gọi worker đến khi có WAV ghép của 10 cảnh."""
import argparse
import subprocess
import threading
import time
from pathlib import Path

from pipeline import tts, validity


def memory_snapshot():
    """Lưu số liệu gốc macOS để đối chiếu áp lực bộ nhớ và swap theo thời gian."""
    data = {"timestamp": time.time()}
    for cmd in (("vm_stat",), ("memory_pressure", "-Q"), ("sysctl", "-n", "vm.swapusage")):
        result = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        data[" ".join(cmd)] = {"code": result.returncode, "output": result.stdout}
    return data


def sample_memory(stop, snapshots):
    while not stop.wait(5):
        snapshots.append(memory_snapshot())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--job", type=Path, default=tts.ROOT / "jobs/gd3-thu/bench")
    args = ap.parse_args()
    try:
        settings = tts.omnivoice_settings(args.voice)
    except (OSError, ValueError) as e:
        ap.error(str(e))
    fixture = (tts.ROOT / "tests/tts_cases.txt").read_text(encoding="utf-8").splitlines()[:12]
    texts = [" ".join((fixture[i], fixture[(i + 1) % 12], fixture[(i + 2) % 12])) for i in range(10)]
    items = [
        (args.job / f"canh-{i:02}.wav", args.voice,
         {**settings, "speed": 1.0, "pause": 0.25, "segments": tts.reading_segments(text, "omnivoice")})
        for i, text in enumerate(texts, 1)
    ]
    args.job.mkdir(parents=True, exist_ok=True)
    samples, stop = [memory_snapshot()], threading.Event()
    thread = threading.Thread(target=sample_memory, args=(stop, samples))
    thread.start()
    start = time.perf_counter()
    try:
        results, report = tts.omnivoice_batch(items)
    finally:
        total = time.perf_counter() - start
        stop.set()
        thread.join()
    samples.append(memory_snapshot())
    scenes = [{"wav": str(out), "text": text, "words": len(text.split()), **result}
              for (out, _, _), text, result in zip(items, texts, results)]
    path = args.job / "benchmark.json"
    validity.write_json(path, {"job_tts_seconds": total, "worker": report, "scenes": scenes, "memory": samples})
    print(f"Đã ghi số đo OmniVoice → {path}")
    if any("error" in result for result in results):
        raise SystemExit("Có cảnh bị lỗi, xem báo cáo số đo")


if __name__ == "__main__":
    main()
