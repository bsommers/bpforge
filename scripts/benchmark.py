"""Run a local development benchmark in isolated temporary workspaces."""

import json
import platform
import resource
import sys
import tempfile
import time
from contextlib import chdir
from pathlib import Path
from statistics import median

from bpforge.domain import Conversion
from bpforge.imaging import convert
from bpforge.storage import decode, digest, read_input


def measure(name, preset):
    raw = read_input("input://local/" + name)
    im = decode(raw)
    im.thumbnail((1920, 1080))
    times = []
    for _ in range(21):
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            Path("inputs").mkdir()
            im.save("inputs/test.png")
            req = Conversion(
                schema_version=1, input_uri="input://local/test.png", preset=preset
            )
            start = time.perf_counter()
            convert(req)
            times.append(time.perf_counter() - start)
    return {
        "digest": digest(raw),
        "preset": preset,
        "size": im.size,
        "cold_s": times[0],
        "median_s": median(times[1:]),
        "p95_s": sorted(times[1:])[18],
        "times": times,
    }


if __name__ == "__main__":
    results = [
        measure(f"prompt{i}-gemini-input.jpeg", preset)
        for i, preset in [(1, "clean_facade"), (2, "aerial_monument")]
    ]
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "lock": digest(Path("uv.lock").read_bytes()),
        "peak_mib": rss / (1024**2 if sys.platform == "darwin" else 1024),
        "cases": results,
    }
    Path(".artifacts").mkdir(exist_ok=True)
    Path(".artifacts/benchmark.json").write_text(json.dumps(report, indent=2))
    print([(r["median_s"], r["p95_s"]) for r in results], report["peak_mib"])
