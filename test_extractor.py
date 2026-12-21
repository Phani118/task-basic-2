"""Verification tests for Task 2: Structured Data Extractor."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from extractor import extract_with_retries, run_pipeline
from generate_samples import write_samples
from schema import validate_invoice


class TestStructuredExtractor(unittest.TestCase):
    def test_schema_rejects_bad_date_and_currency(self) -> None:
        bad = {
            "invoice_id": "X-1",
            "vendor_name": "Acme",
            "invoice_date": "15/12/2026",
            "total_amount": 100.0,
            "currency": "RS",
            "items": [{"description": "Item", "quantity": 1, "unit_price": 100.0}],
        }
        with self.assertRaises(ValueError):
            validate_invoice(bad)

    def test_retry_recovers_on_invoice_03(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            write_samples(docs)
            txt = (docs / "invoice_03.txt").read_text(encoding="utf-8")
            result, attempts, errors = extract_with_retries("invoice_03.txt", txt, "mock", max_retries=3)
            self.assertIsNotNone(result)
            self.assertEqual(attempts, 2)
            self.assertEqual(len(errors), 1)

    def test_full_10_document_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            out = Path(tmp) / "out"
            write_samples(docs)
            report = run_pipeline(docs, out, "mock", max_retries=3)
            self.assertEqual(report["documents_processed"], 10)
            self.assertEqual(len(list((out / "json").glob("*.json"))), 10)
            self.assertEqual(report["accuracy"]["overall_accuracy_pct"], 100.0)
            self.assertTrue((out / "extracted_invoices.csv").exists())
            parsed = json.loads((out / "accuracy_report.json").read_text(encoding="utf-8"))
            self.assertEqual(len(parsed["retry_events"]), 2)


if __name__ == "__main__":
    unittest.main()
