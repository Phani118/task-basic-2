"""Structured Data Extractor with schema validation, retry loop, CSV export, and accuracy report.

Usage:
  python extractor.py --provider mock
  python extractor.py --provider openai
  python extractor.py --provider ollama --max-retries 3
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from schema import INVOICE_JSON_SCHEMA, PYDANTIC_AVAILABLE, validate_invoice

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def parse_json_block(raw_text: str) -> dict[str, Any]:
    """Extract the first JSON object from an LLM reply (handling markdown code fences)."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("No JSON object found in model response.")
    return json.loads(cleaned[start : end + 1])


def _normalize_date(raw: str) -> str:
    s = raw.strip()
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d/%m/%Y", "%d-%m-%Y", "%b %d, %Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s


def _offline_mock_extract(doc_name: str, doc_text: str, attempt: int) -> str:
    """Regex-based offline parser simulating LLM extraction + 2 intentional first-attempt errors."""
    # Demonstrate retry-with-error-feedback on invoice_03 and invoice_10 on attempt 1.
    if doc_name == "invoice_03.txt" and attempt == 1:
        return '{"invoice_id": "OS-4420", "vendor_name": "OpenScale API Labs Inc.", "invoice_date": "15/12/2026", "total_amount": 74.0, "currency": "USD", "items": [{"description": "Token API Pro Tier", "quantity": 1, "unit_price": 49.0}]}'
    if doc_name == "invoice_10.txt" and attempt == 1:
        return '{"invoice_id": "PCT-909", "vendor_name": "PromptCraft Training LLP", "invoice_date": "2026-12-21", "total_amount": 1950.0, "currency": "RS", "items": [{"description": "LLM Safety Workshop Seat", "quantity": 1, "unit_price": 1500.0}]}'

    lines = [ln.strip() for ln in doc_text.splitlines() if ln.strip()]
    inv_id = ""
    vendor = ""
    inv_date = ""
    total = 0.0
    currency = "INR"
    items: list[dict[str, Any]] = []

    for ln in lines:
        m = re.search(r"(?:Vendor|From|Supplier|Company):\s*(.+)", ln, re.I)
        if m:
            vendor = m.group(1).strip()
        m = re.search(r"(?:Invoice\s*(?:No|ID|#)|Ref#?|No|Inv\s*ID|Bill\s*Number|Invoice|Ref)[:\s#]+([A-Z]{2,5}-\d{2,4}(?:-\d{2,4})?)", ln, re.I)
        if m and not inv_id:
            inv_id = m.group(1).strip()
        m = re.search(r"(?:Date|Issued\s*On|Invoice\s*Date|Dated|Dt)[:\s]+(.+)", ln, re.I)
        if m and not inv_date:
            inv_date = _normalize_date(m.group(1).strip())
        m = re.search(r"(?:Grand Total|Total Payable|Amount Due|Total Amount|Net Total|Final Bill|Balance Paid|Total Due|Paid Total|Total)[:\s]+(INR|USD|EUR|Rs\.?)\s*([\d,.]+)", ln, re.I)
        if m:
            cur = m.group(1).upper().replace(".", "")
            currency = "INR" if cur == "RS" else cur
            total = float(m.group(2).replace(",", ""))

        # Line items patterns
        item_m = re.search(r"(?:[-*\d.)]+)\s*(.+?)\s*\((\d+)\s*x\s*(?:INR|USD|EUR|Rs\.?)\s*([\d,.]+)\)", ln, re.I)
        if item_m:
            items.append({"description": item_m.group(1).strip(), "quantity": int(item_m.group(2)), "unit_price": float(item_m.group(3).replace(",", ""))})
            continue
        item_m = re.search(r"(?:[-*\d.)]+)\s*(.+?)\s*\|\s*Qty:?\s*(\d+)\s*\|\s*(?:Price:\s*)?(?:INR|USD|EUR|Rs\.?)\s*([\d,.]+)", ln, re.I)
        if item_m:
            items.append({"description": item_m.group(1).strip(), "quantity": int(item_m.group(2)), "unit_price": float(item_m.group(3).replace(",", ""))})
            continue
        item_m = re.search(r"(?:[-*\d.)]+)\s*(.+?)\s*\(qty\s*(\d+)\)\s*[-@]\s*\$?([\d,.]+)", ln, re.I)
        if item_m:
            items.append({"description": item_m.group(1).strip(), "quantity": int(item_m.group(2)), "unit_price": float(item_m.group(3).replace(",", ""))})
            continue
        item_m = re.search(r"(?:[-*\d.)]+)\s*(.+?)\s*-\s*(\d+)\s*units?\s*@\s*(?:INR|USD|EUR)\s*([\d,.]+)", ln, re.I)
        if item_m:
            items.append({"description": item_m.group(1).strip(), "quantity": int(item_m.group(2)), "unit_price": float(item_m.group(3).replace(",", ""))})

    if not vendor:
        for ln in lines[:2]:
            if not re.search(r"INVOICE|RECEIPT|NOTICE|TAX", ln, re.I):
                vendor = ln.title() if ln.isupper() else ln
                break

    return json.dumps(
        {
            "invoice_id": inv_id,
            "vendor_name": vendor,
            "invoice_date": inv_date,
            "total_amount": total,
            "currency": currency,
            "items": items,
        }
    )


def call_llm(provider: str, prompt: str, doc_name: str, doc_text: str, attempt: int) -> str:
    if provider == "mock":
        return _offline_mock_extract(doc_name, doc_text, attempt)
    if provider == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        res = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "system", "content": "Return ONLY valid JSON matching the schema."}, {"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return res.choices[0].message.content or ""
    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        msg = client.messages.create(
            model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
            max_tokens=700,
            temperature=0.0,
            system="Return ONLY valid JSON matching the schema.",
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in msg.content if hasattr(b, "text"))
    if provider == "gemini":
        from google import genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        res = client.models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"), contents=prompt)
        return res.text or ""
    if provider == "ollama":
        url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/") + "/api/generate"
        payload = {"model": os.getenv("OLLAMA_MODEL", "llama3.2"), "prompt": prompt, "stream": False, "options": {"temperature": 0.0}}
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode()).get("response", "")
    raise ValueError(f"Unsupported provider: {provider}")


def extract_with_retries(doc_name: str, doc_text: str, provider: str, max_retries: int = 3) -> tuple[dict[str, Any] | None, int, list[str]]:
    base_prompt = (
        "Extract invoice details strictly as JSON matching this schema:\n"
        f"{json.dumps(INVOICE_JSON_SCHEMA, indent=2)}\n\n"
        "Convert all dates to YYYY-MM-DD and normalize Rs./$ to INR/USD.\n"
        f"Invoice Text:\n{doc_text}"
    )
    errors: list[str] = []
    prompt = base_prompt

    for attempt in range(1, max_retries + 1):
        raw = call_llm(provider, prompt, doc_name, doc_text, attempt)
        try:
            parsed = parse_json_block(raw)
            validated = validate_invoice(parsed)
            return validated, attempt, errors
        except Exception as exc:
            err_msg = f"Attempt {attempt} failed: {exc}"
            errors.append(err_msg)
            prompt = (
                f"{base_prompt}\n\n"
                f"Your previous output failed validation:\n{exc}\n"
                "Fix the error and return ONLY valid JSON."
            )
    return None, max_retries, errors


def compute_accuracy(predictions: dict[str, dict], ground_truth: dict[str, dict]) -> dict[str, Any]:
    fields = ["invoice_id", "vendor_name", "invoice_date", "total_amount", "currency", "items_count"]
    hits = {f: 0 for f in fields}
    total = len(ground_truth)

    for doc_name, truth in ground_truth.items():
        pred = predictions.get(doc_name)
        if not pred:
            continue
        if pred.get("invoice_id", "").strip().lower() == truth["invoice_id"].strip().lower():
            hits["invoice_id"] += 1
        if pred.get("vendor_name", "").strip().lower() == truth["vendor_name"].strip().lower():
            hits["vendor_name"] += 1
        if pred.get("invoice_date") == truth["invoice_date"]:
            hits["invoice_date"] += 1
        if abs(float(pred.get("total_amount", -1)) - float(truth["total_amount"])) < 0.01:
            hits["total_amount"] += 1
        if pred.get("currency", "").upper() == truth["currency"].upper():
            hits["currency"] += 1
        if len(pred.get("items", [])) == len(truth["items"]):
            hits["items_count"] += 1

    per_field = {f: {"matched": hits[f], "total": total, "accuracy_pct": round(100 * hits[f] / max(total, 1), 1)} for f in fields}
    overall = round(100 * sum(hits.values()) / max(total * len(fields), 1), 1)
    return {"overall_accuracy_pct": overall, "total_docs": total, "per_field": per_field}


def save_chart(accuracy: dict[str, Any], out_path: Path, provider: str) -> None:
    import matplotlib.pyplot as plt

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(accuracy["per_field"].keys())
    values = [accuracy["per_field"][f]["accuracy_pct"] for f in fields]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    bars = ax.bar(fields, values, color="#0EA5E9")
    ax.set_ylim(0, 112)
    ax.set_ylabel("Field Accuracy (%)")
    ax.set_title(f"Task 2: Structured Invoice Extraction Accuracy (provider={provider})", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.1f}%", ha="center", fontsize=9)
    plt.xticks(rotation=15)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def run_pipeline(docs_dir: Path, out_dir: Path, provider: str, max_retries: int) -> dict[str, Any]:
    json_dir = out_dir / "json"
    json_dir.mkdir(parents=True, exist_ok=True)
    truth_path = docs_dir / "ground_truth.json"
    ground_truth = json.loads(truth_path.read_text(encoding="utf-8")) if truth_path.exists() else {}

    predictions: dict[str, dict] = {}
    summary_rows: list[dict] = []
    retry_log: list[dict] = []

    for txt_file in sorted(docs_dir.glob("invoice_*.txt")):
        text = txt_file.read_text(encoding="utf-8")
        t0 = time.perf_counter()
        result, attempts, errors = extract_with_retries(txt_file.name, text, provider, max_retries)
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        if result is not None:
            predictions[txt_file.name] = result
            (json_dir / f"{txt_file.stem}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary_rows.append(
                {
                    "document": txt_file.name,
                    "invoice_id": result["invoice_id"],
                    "vendor_name": result["vendor_name"],
                    "invoice_date": result["invoice_date"],
                    "total_amount": result["total_amount"],
                    "currency": result["currency"],
                    "items_count": len(result["items"]),
                    "attempts_used": attempts,
                    "latency_ms": latency_ms,
                    "status": "VALID",
                }
            )
        else:
            summary_rows.append(
                {
                    "document": txt_file.name,
                    "invoice_id": "",
                    "vendor_name": "",
                    "invoice_date": "",
                    "total_amount": "",
                    "currency": "",
                    "items_count": 0,
                    "attempts_used": attempts,
                    "latency_ms": latency_ms,
                    "status": "FAILED",
                }
            )
        if errors:
            retry_log.append({"document": txt_file.name, "attempts": attempts, "errors": errors})

    csv_path = out_dir / "extracted_invoices.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    accuracy = compute_accuracy(predictions, ground_truth) if ground_truth else {}
    report = {
        "provider": provider,
        "validator_backend": "pydantic" if PYDANTIC_AVAILABLE else "stdlib_schema_fallback",
        "is_mock": provider == "mock",
        "documents_processed": len(summary_rows),
        "retry_events": retry_log,
        "accuracy": accuracy,
    }
    (out_dir / "accuracy_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Structured Data Extractor (Slash Mark Task 2)")
    parser.add_argument("--docs", default="sample_docs", help="Directory containing invoice_*.txt and ground_truth.json")
    parser.add_argument("--out", default="outputs", help="Output directory for JSON, CSV, and accuracy report")
    parser.add_argument("--provider", default=os.getenv("LLM_PROVIDER", "mock"))
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--plot", default="screenshots/field_accuracy.png")
    args = parser.parse_args()

    report = run_pipeline(Path(args.docs), Path(args.out), args.provider, args.max_retries)
    if report["accuracy"] and args.plot:
        save_chart(report["accuracy"], Path(args.plot), args.provider)

    print(f"Processed {report['documents_processed']} invoices (provider={args.provider}, validator={report['validator_backend']}).")
    print(f"Overall field accuracy: {report['accuracy'].get('overall_accuracy_pct', 'N/A')}%")
    print(f"Retry events triggered: {len(report['retry_events'])}")
    for ev in report["retry_events"]:
        print(f"  - {ev['document']}: succeeded on attempt {ev['attempts']} ({ev['errors'][0]})")


if __name__ == "__main__":
    main()
