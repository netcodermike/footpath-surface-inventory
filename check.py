"""Exercise the bundled input and edge cases."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def invoke(*arguments, success=True):
    result = subprocess.run(
        [sys.executable, "app.py", *arguments],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    if success:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode == 2 and "error" in result.stderr.lower(), result


def rejects(payload, filename):
    with TemporaryDirectory() as directory:
        path = Path(directory) / filename
        path.write_text(payload, encoding="utf-8")
        invoke(str(path), "--json", success=False)

report = invoke("sample.json", "--json")
assert report["totals"] == {
    "measured_cm": 48015, "inspected_cm": 25125, "remaining_cm": 22890, "unrecorded_segments": 2,
}
assert report["by_surface"]["gravel"]["measured_cm"] == 27715
assert report["by_route"]["Creek loop"]["remaining_cm"] == 10650
assert [row["id"] for row in report["inspection_queue"]] == ["C-02", "N-02", "C-03", "N-01", "N-03"]
assert report["inspection_queue"][-1]["inspection"] == "open"
from app import inventory

assert inventory([])["totals"]["measured_cm"] == 0
sample = json.loads((ROOT / "sample.json").read_text(encoding="utf-8"))
rejects(json.dumps(sample + [sample[0]]), "duplicate.json")
rejects(json.dumps([{**sample[0], "inspected_m": 125.51}]), "overrun.json")
rejects(json.dumps([{**sample[0], "length_m": "125.5000000000000000000001"}]), "resolution.json")

print("Sample and edge cases passed.")
