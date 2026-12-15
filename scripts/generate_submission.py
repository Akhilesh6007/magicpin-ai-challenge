"""Generate canonical mock-mode JSONL records from the organizer test pairs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot import compose


def load_directory(directory: Path, key: str) -> dict[str, dict]:
    result = {}
    for path in directory.glob("*.json"):
        value = json.loads(path.read_text(encoding="utf-8"))
        if key in value:
            result[value[key]] = value
    return result


def generate(dataset_dir: Path, output: Path) -> int:
    categories = load_directory(dataset_dir / "categories", "slug")
    merchants = load_directory(dataset_dir / "merchants", "merchant_id")
    customers = load_directory(dataset_dir / "customers", "customer_id")
    triggers = load_directory(dataset_dir / "triggers", "id")
    pairs = json.loads((dataset_dir / "test_pairs.json").read_text(encoding="utf-8"))["pairs"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for pair in pairs:
            trigger = triggers[pair["trigger_id"]]
            merchant = merchants[pair["merchant_id"]]
            category = categories[merchant["category_slug"]]
            customer = customers.get(pair.get("customer_id"))
            result = compose(category, merchant, trigger, customer)
            record = {"test_id": pair["test_id"], **{
                field: result[field] for field in
                ("body", "cta", "send_as", "suppression_key", "rationale")
            }}
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return len(pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", default="dataset/expanded")
    parser.add_argument("--out", default="results/mock_submission.jsonl")
    args = parser.parse_args()
    count = generate(Path(args.dataset_dir), Path(args.out))
    print(f"Generated {count} deterministic mock records at {args.out}")
