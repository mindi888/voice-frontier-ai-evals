# /// script
# requires-python = ">=3.10"
# ///
"""Dataset score: the average critical-span accuracy across tasks."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("-i", "--input-path", required=True)
parser.add_argument("-o", "--output-path", required=True)
args = parser.parse_args()

rows = [json.loads(line) for line in Path(args.input_path).read_text().splitlines() if line.strip()]
total = sum((row or {}).get("reward", 0) for row in rows)
Path(args.output_path).write_text(json.dumps({"reward": total / len(rows) if rows else 0}))
