import json
import sys
from pathlib import Path

from reconcile.engine import reconcile_fills


def run_pipeline(input_path: Path, output_path: Path, manifest_path: Path) -> None:
    records = [json.loads(line) for line in input_path.read_text().splitlines() if line.strip()]
    summary = reconcile_fills(records)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    # TODO: update manifest_path for v2 handoff


if __name__ == "__main__":
    run_pipeline(Path("data/fills.jsonl"), Path("out/books.json"), Path("state/handoff_manifest.json"))
