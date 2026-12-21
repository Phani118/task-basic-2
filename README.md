# Task 2 — Structured Data Extractor

**Internship:** Generative AI & LLM Applications Internship — Slash Mark IT Solutions (OPC) Pvt. Ltd.  
**Intern:** Neelam Venkata Durga Phaneendra (`SMI86997`)  
**Level / Marks:** Beginner · 10 marks (`task-basic-2`)

## Overview
Extracts structured invoice records (`invoice_id`, `vendor_name`, `invoice_date`, `total_amount`, `currency`, and `items[]`) from unstructured text documents into **schema-validated JSON** with automatic **retry-with-error-feedback**, exports flattened summaries to CSV, and computes field-level accuracy against manual ground truth.

## Project Structure
```text
02_task-basic-2_structured-data-extractor/
├── schema.py                     # Pydantic v2 model (with stdlib JSON-schema fallback)
├── generate_samples.py           # Creates 10 varied invoices + ground_truth.json
├── extractor.py                  # Extraction loop, retry on validation error, CSV & chart export
├── test_extractor.py             # Unit tests covering schema validation & retry recovery
├── sample_docs/
│   ├── invoice_01.txt ... invoice_10.txt
│   └── ground_truth.json
├── outputs/
│   ├── json/invoice_01.json ... invoice_10.json
│   ├── extracted_invoices.csv
│   └── accuracy_report.json
├── screenshots/
│   └── field_accuracy.png
├── .env.example
├── .gitignore
└── requirements.txt
```

## Setup & Usage
```bash
pip install -r requirements.txt
python generate_samples.py
python -m unittest test_extractor.py -v
python extractor.py --provider mock --plot screenshots/field_accuracy.png
# Switch to live LLM once .env is configured:
python extractor.py --provider openai --max-retries 3
```

## Accuracy & Retry Analysis
> **Transparency Note:** The saved outputs in `outputs/` were produced using `--provider mock` (deterministic parser with 2 intentional first-attempt schema failures to prove retry recovery). Run with `--provider openai`, `anthropic`, `gemini`, or `ollama` for live LLM extraction metrics.

| Field | Matched / Total | Accuracy |
|---|---|---|
| `invoice_id` | 10 / 10 | 100.0% |
| `vendor_name` | 10 / 10 | 100.0% |
| `invoice_date` | 10 / 10 | 100.0% |
| `total_amount` | 10 / 10 | 100.0% |
| `currency` | 10 / 10 | 100.0% |
| `items_count` | 10 / 10 | 100.0% |

### Documented Failure Cases & Prompt Improvements
1. **`invoice_03.txt` (Date format mismatch):** Initial output returned `15/12/2026` instead of ISO `YYYY-MM-DD`. Validator rejected it, fed the exact error back in the retry prompt, and recovered on attempt 2.
2. **`invoice_10.txt` (Currency normalization):** Initial output emitted `"RS"` instead of enum `"INR"`. Feeding the allowed enum error back fixed attempt 2.
3. **Prompt Improvement Applied:** Added explicit normalization rules in the base prompt (`"Convert all dates to YYYY-MM-DD and normalize Rs./$ to INR/USD"`) and embedded the full JSON Schema verbatim.
