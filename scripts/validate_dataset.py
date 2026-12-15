"""Validate the organizer-generated expanded dataset without modifying source files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_files(directory: Path, pattern: str) -> list[dict]:
    records = []
    for path in sorted(directory.glob(pattern)):
        if path.name == ".gitkeep":
            continue
        with path.open(encoding="utf-8") as handle:
            records.append(json.load(handle))
    return records


def duplicate_values(records: list[dict], key: str) -> list[str]:
    values = [record.get(key) for record in records]
    return sorted({value for value in values if value is not None and values.count(value) > 1})


def validate(out_dir: Path) -> dict:
    categories = load_files(out_dir / "categories", "*.json")
    merchants = load_files(out_dir / "merchants", "*.json")
    customers = load_files(out_dir / "customers", "*.json")
    triggers = load_files(out_dir / "triggers", "*.json")
    pairs_path = out_dir / "test_pairs.json"
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))["pairs"]

    category_ids = {record.get("slug") for record in categories}
    merchant_ids = {record.get("merchant_id") for record in merchants}
    customer_ids = {record.get("customer_id") for record in customers}
    trigger_ids = {record.get("id") for record in triggers}
    anomalies: list[str] = []
    if len(categories) != 5:
        anomalies.append(f"expected 5 categories, found {len(categories)}")
    if len(merchants) != 50:
        anomalies.append(f"expected 50 merchants, found {len(merchants)}")
    if len(customers) != 200:
        anomalies.append(f"expected 200 customers, found {len(customers)}")
    if len(triggers) != 100:
        anomalies.append(f"expected 100 triggers, found {len(triggers)}")
    if len(pairs) != 30:
        anomalies.append(f"expected 30 test pairs, found {len(pairs)}")
    for records, key in ((categories, "slug"), (merchants, "merchant_id"),
                         (customers, "customer_id"), (triggers, "id"), (pairs, "test_id")):
        duplicates = duplicate_values(records, key)
        if duplicates:
            anomalies.append(f"duplicate {key}: {duplicates}")
    for merchant in merchants:
        if merchant.get("category_slug") not in category_ids:
            anomalies.append(f"merchant {merchant.get('merchant_id')} references unknown category")
    for customer in customers:
        if customer.get("merchant_id") not in merchant_ids:
            anomalies.append(f"customer {customer.get('customer_id')} references unknown merchant")
    for trigger in triggers:
        if trigger.get("merchant_id") not in merchant_ids:
            anomalies.append(f"trigger {trigger.get('id')} references unknown merchant")
        customer_id = trigger.get("customer_id")
        if customer_id is not None and customer_id not in customer_ids:
            anomalies.append(f"trigger {trigger.get('id')} references unknown customer")
        if customer_id is not None:
            owners = {c.get("merchant_id") for c in customers if c.get("customer_id") == customer_id}
            if trigger.get("merchant_id") not in owners:
                anomalies.append(f"trigger {trigger.get('id')} crosses merchant/customer ownership")
    for pair in pairs:
        if pair.get("trigger_id") not in trigger_ids:
            anomalies.append(f"pair {pair.get('test_id')} references unknown trigger")
        if pair.get("merchant_id") not in merchant_ids:
            anomalies.append(f"pair {pair.get('test_id')} references unknown merchant")
        if pair.get("customer_id") is not None and pair.get("customer_id") not in customer_ids:
            anomalies.append(f"pair {pair.get('test_id')} references unknown customer")
    return {
        "counts": {"categories": len(categories), "merchants": len(merchants),
                   "customers": len(customers), "triggers": len(triggers),
                   "canonical_test_pairs": len(pairs)},
        "unique_identifiers": not any(duplicate_values(records, key) for records, key in (
            (categories, "slug"), (merchants, "merchant_id"), (customers, "customer_id"),
            (triggers, "id"), (pairs, "test_id"))),
        "anomalies": anomalies,
        "valid": not anomalies,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="dataset/expanded")
    parser.add_argument("--json-out")
    args = parser.parse_args()
    result = validate(Path(args.out))
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.json_out:
        Path(args.json_out).write_text(rendered + "\n", encoding="utf-8")
    raise SystemExit(0 if result["valid"] else 1)
