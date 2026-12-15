"""Acceptance report helper.

The milestone report is intentionally reviewed and maintained as a checked-in document;
this command only points callers to it and never regenerates evidence from assumptions.
"""
from pathlib import Path


if __name__ == "__main__":
    report = Path(__file__).resolve().parents[1] / "docs" / "10-PHASE1_ACCEPTANCE_REPORT.md"
    print(f"Review report: {report}")
