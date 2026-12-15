"""Validate canonical JSONL records against the generated organizer dataset."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

VALID_CTA = {"open_ended", "yes_no", "none"}
VALID_SEND_AS = {"vera", "merchant_on_behalf"}
FIELDS = {"test_id", "body", "cta", "send_as", "suppression_key", "rationale"}


def load(directory: Path, key: str) -> dict[str, dict]:
    result = {}
    for path in directory.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if key in data:
            result[data[key]] = data
    return result


def validate(submission: Path, dataset: Path) -> list[str]:
    merchants = load(dataset / "merchants", "merchant_id")
    customers = load(dataset / "customers", "customer_id")
    triggers = load(dataset / "triggers", "id")
    pairs = json.loads((dataset / "test_pairs.json").read_text(encoding="utf-8"))["pairs"]
    expected = {pair["test_id"]: pair for pair in pairs}
    errors: list[str] = []
    records = []
    for line_number, line in enumerate(submission.read_text(encoding="utf-8").splitlines(), 1):
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            errors.append(f"line {line_number}: invalid JSON ({error.msg})")
            continue
        records.append(record)
        if set(record) != FIELDS:
            errors.append(f"line {line_number}: fields must be exactly {sorted(FIELDS)}")
        test_id = record.get("test_id")
        pair = expected.get(test_id)
        if not pair:
            errors.append(f"line {line_number}: unknown test_id {test_id}")
            continue
        trigger = triggers.get(pair["trigger_id"])
        merchant = merchants.get(pair["merchant_id"])
        if not trigger or not merchant:
            errors.append(f"line {line_number}: pair references missing dataset record")
            continue
        customer_id = pair.get("customer_id")
        customer = customers.get(customer_id) if customer_id else None
        if customer_id and (not customer or customer.get("merchant_id") != merchant.get("merchant_id")):
            errors.append(f"line {line_number}: customer ownership mismatch")
        expected_sender = "merchant_on_behalf" if customer_id else "vera"
        if record.get("send_as") != expected_sender:
            errors.append(f"line {line_number}: incorrect send_as")
        if record.get("cta") not in VALID_CTA:
            errors.append(f"line {line_number}: invalid cta")
        if not str(record.get("body", "")).strip():
            errors.append(f"line {line_number}: empty body")
        if not str(record.get("suppression_key", "")).strip():
            errors.append(f"line {line_number}: empty suppression_key")
        elif record.get("suppression_key") != trigger.get("suppression_key"):
            errors.append(f"line {line_number}: incorrect suppression_key")
        if not str(record.get("rationale", "")).strip():
            errors.append(f"line {line_number}: empty rationale")
    if len(records) != 30:
        errors.append(f"expected exactly 30 records, found {len(records)}")
    ids = [record.get("test_id") for record in records]
    if len(set(ids)) != len(ids):
        errors.append("duplicate test_id")
    if set(ids) != set(expected):
        errors.append("submission test IDs do not match canonical test IDs")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("submission")
    parser.add_argument("--dataset-dir", default="dataset/expanded")
    args = parser.parse_args()
    failures = validate(Path(args.submission), Path(args.dataset_dir))
    if failures:
        print("\n".join(failures))
        raise SystemExit(1)
    print("Submission valid: 30 unique canonical records")
