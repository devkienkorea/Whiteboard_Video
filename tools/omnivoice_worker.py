"""Đọc một lô đoạn bằng venv OmniVoice. JSON vào stdin, kết quả vào file chỉ định."""
import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory


def clone_prompt(model, reference, cache, prompt_type):
    key = hashlib.sha256(json.dumps(reference["prompt_key"], sort_keys=True).encode()).hexdigest()
    path = cache / f"{key}.pt"
    if path.is_file():
        return prompt_type.load(str(path))
    data = Path(reference["audio"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != reference["prompt_key"]["sha256"]:
        raise ValueError("Nội dung giọng mẫu đã đổi trước khi tạo prompt")
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as tmp:
        # Dùng đúng nội dung đã kiểm hash, kể cả khi file nguồn bị ghi đè lúc encode.
        audio = Path(tmp) / Path(reference["audio"]).name
        audio.write_bytes(data)
        prompt = model.create_voice_clone_prompt(
            str(audio), ref_text=reference["prompt_key"]["ref_text"],
            preprocess_prompt=reference["prompt_key"]["preprocess_prompt"],
        )
        saved = Path(tmp) / path.name
        prompt.save(str(saved))
        saved.replace(path)
    return prompt


def run(request):
    start = time.perf_counter()
    import soundfile
    import torch
    from omnivoice import OmniVoice, VoiceClonePrompt

    backend = "mps" if request["device"] == "auto" and torch.backends.mps.is_available() else "cpu"
    model = OmniVoice.from_pretrained(
        request["weights"], device_map=backend,
        dtype=torch.float16 if backend == "mps" else torch.float32,
        local_files_only=True,
    )
    report = {"backend": str(model.device), "sample_rate": model.sampling_rate,
              "load_seconds": time.perf_counter() - start, "results": {}}
    prompts, prompt_errors = {}, {}
    prompt_start = time.perf_counter()
    for key, reference in request["references"].items():
        try:
            prompts[key] = clone_prompt(model, reference, Path(request["cache"]), VoiceClonePrompt)
        except Exception as e:
            prompt_errors[key] = f"Không tạo được prompt giọng mẫu: {e}"
    report["prompt_seconds"] = time.perf_counter() - prompt_start

    synth_start = time.perf_counter()
    for segment in request["segments"]:
        begin = time.perf_counter()
        row = report["results"][segment["id"]] = {}
        key = segment["reference"]
        try:
            if key in prompt_errors:
                raise ValueError(prompt_errors[key])
            [audio] = model.generate(
                segment["text"], voice_clone_prompt=prompts[key], **segment["generation"]
            )
            soundfile.write(segment["out"], audio.reshape(-1), model.sampling_rate, subtype="PCM_16")
        except Exception as e:
            row["error"] = f"Không tổng hợp được đoạn: {e}"
        row["seconds"] = time.perf_counter() - begin
    report["synth_seconds"] = time.perf_counter() - synth_start
    report["worker_seconds"] = time.perf_counter() - start
    # macOS trả byte; ru_maxrss trên Linux trả KiB.
    report["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )
    return report


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    request = json.load(sys.stdin)
    try:
        report = run(request)
    except Exception as e:
        report = {"error": f"Không nạp được OmniVoice: {e}"}
    Path(sys.argv[1]).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
