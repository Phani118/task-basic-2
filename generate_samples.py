"""Sample generator for 10 invoice text files + manual ground truth JSON."""

from __future__ import annotations

import json
from pathlib import Path

SAMPLE_INVOICES: list[tuple[str, str, dict]] = [
    (
        "invoice_01.txt",
        """TAX INVOICE
Vendor: Vijayawada Cloud Systems Pvt Ltd
Invoice No: INV-2026-101
Date: 12 Dec 2026
Bill To: DVR & Dr. HS MIC College of Technology
Items:
  1. GPU Compute Instance (2 x INR 4500.00)
  2. Vector Storage Add-on (1 x INR 1200.00)
Grand Total: INR 10200.00
Thank you for your business!""",
        {
            "invoice_id": "INV-2026-101",
            "vendor_name": "Vijayawada Cloud Systems Pvt Ltd",
            "invoice_date": "2026-12-12",
            "total_amount": 10200.0,
            "currency": "INR",
            "items": [
                {"description": "GPU Compute Instance", "quantity": 2, "unit_price": 4500.0},
                {"description": "Vector Storage Add-on", "quantity": 1, "unit_price": 1200.0},
            ],
        },
    ),
    (
        "invoice_02.txt",
        """BILL RECEIPT
From: TechBooks India
Ref#: TB-8841
Issued On: 2026-12-14
Purchased Items:
- Designing Data-Intensive Apps | Qty: 3 | Price: Rs. 1500
- Hands-On LLM Engineering | Qty: 2 | Price: Rs. 1100
Total Payable: Rs. 6700""",
        {
            "invoice_id": "TB-8841",
            "vendor_name": "TechBooks India",
            "invoice_date": "2026-12-14",
            "total_amount": 6700.0,
            "currency": "INR",
            "items": [
                {"description": "Designing Data-Intensive Apps", "quantity": 3, "unit_price": 1500.0},
                {"description": "Hands-On LLM Engineering", "quantity": 2, "unit_price": 1100.0},
            ],
        },
    ),
    (
        "invoice_03.txt",
        """INVOICE #OS-4420
Supplier: OpenScale API Labs Inc.
Date: 15/12/2026
Line Items:
  * Token API Pro Tier (qty 1) - $49.00
  * Dedicated Support Plan (qty 1) - $25.00
Amount Due: USD 74.00""",
        {
            "invoice_id": "OS-4420",
            "vendor_name": "OpenScale API Labs Inc.",
            "invoice_date": "2026-12-15",
            "total_amount": 74.0,
            "currency": "USD",
            "items": [
                {"description": "Token API Pro Tier", "quantity": 1, "unit_price": 49.0},
                {"description": "Dedicated Support Plan", "quantity": 1, "unit_price": 25.0},
            ],
        },
    ),
    (
        "invoice_04.txt",
        """Sri Venkateswara Stationery Mart
Invoice ID: SVS-0903 | Date: 16 Dec 2026
Items:
1. A4 Printing Paper Ream - 5 units @ INR 320.00
2. Whiteboard Markers Pack - 4 units @ INR 150.00
Total Amount: INR 2200.00""",
        {
            "invoice_id": "SVS-0903",
            "vendor_name": "Sri Venkateswara Stationery Mart",
            "invoice_date": "2026-12-16",
            "total_amount": 2200.0,
            "currency": "INR",
            "items": [
                {"description": "A4 Printing Paper Ream", "quantity": 5, "unit_price": 320.0},
                {"description": "Whiteboard Markers Pack", "quantity": 4, "unit_price": 150.0},
            ],
        },
    ),
    (
        "invoice_05.txt",
        """INVOICE
Company: Deccan Networking Solutions
No: DNS-2026-512
Invoice Date: 17-12-2026
Description:
  - Cat6 Ethernet Cable Box (2 x INR 2100.00)
  - 8-Port Gigabit Switch (1 x INR 1850.00)
Net Total: INR 6050.00""",
        {
            "invoice_id": "DNS-2026-512",
            "vendor_name": "Deccan Networking Solutions",
            "invoice_date": "2026-12-17",
            "total_amount": 6050.0,
            "currency": "INR",
            "items": [
                {"description": "Cat6 Ethernet Cable Box", "quantity": 2, "unit_price": 2100.0},
                {"description": "8-Port Gigabit Switch", "quantity": 1, "unit_price": 1850.0},
            ],
        },
    ),
    (
        "invoice_06.txt",
        """EURODATA HOSTING GMBH
Invoice: ED-7719
Date: 2026-12-18
Services:
  - EU Managed Postgres Node (1 x EUR 38.00)
  - Automated Backup Storage (2 x EUR 6.50)
Total: EUR 51.00""",
        {
            "invoice_id": "ED-7719",
            "vendor_name": "EuroData Hosting GmbH",
            "invoice_date": "2026-12-18",
            "total_amount": 51.0,
            "currency": "EUR",
            "items": [
                {"description": "EU Managed Postgres Node", "quantity": 1, "unit_price": 38.0},
                {"description": "Automated Backup Storage", "quantity": 2, "unit_price": 6.5},
            ],
        },
    ),
    (
        "invoice_07.txt",
        """KAVYA EVENT CATERERS
Bill Number: KEC-310
Dated: 19 Dec 2026
Particulars:
1) Seminar Lunch Boxes | Qty 30 | INR 180.00 each
2) Bottled Water Crates | Qty 5 | INR 240.00 each
Final Bill: INR 6600.00""",
        {
            "invoice_id": "KEC-310",
            "vendor_name": "Kavya Event Caterers",
            "invoice_date": "2026-12-19",
            "total_amount": 6600.0,
            "currency": "INR",
            "items": [
                {"description": "Seminar Lunch Boxes", "quantity": 30, "unit_price": 180.0},
                {"description": "Bottled Water Crates", "quantity": 5, "unit_price": 240.0},
            ],
        },
    ),
    (
        "invoice_08.txt",
        """Apex Hardware Components
Invoice #AHC-1182
Date: Dec 20, 2026
Ordered:
  * Raspberry Pi 5 8GB (qty 2) @ $80.00
  * USB-C Power Supply (qty 2) @ $12.00
Balance Paid: USD 184.00""",
        {
            "invoice_id": "AHC-1182",
            "vendor_name": "Apex Hardware Components",
            "invoice_date": "2026-12-20",
            "total_amount": 184.0,
            "currency": "USD",
            "items": [
                {"description": "Raspberry Pi 5 8GB", "quantity": 2, "unit_price": 80.0},
                {"description": "USB-C Power Supply", "quantity": 2, "unit_price": 12.0},
            ],
        },
    ),
    (
        "invoice_09.txt",
        """GreenLeaf Campus Printing
Inv ID: GLP-550
Date: 2026-12-21
Items:
- Workshop Certificates Glossy (50 x INR 22.00)
- Lanyard Badges (50 x INR 35.00)
Total Due: INR 2850.00""",
        {
            "invoice_id": "GLP-550",
            "vendor_name": "GreenLeaf Campus Printing",
            "invoice_date": "2026-12-21",
            "total_amount": 2850.0,
            "currency": "INR",
            "items": [
                {"description": "Workshop Certificates Glossy", "quantity": 50, "unit_price": 22.0},
                {"description": "Lanyard Badges", "quantity": 50, "unit_price": 35.0},
            ],
        },
    ),
    (
        "invoice_10.txt",
        """NOTICE: Receipt Scan Copy
From: PromptCraft Training LLP
Ref: PCT-909
Dt: 21/12/2026
Charges:
  1. LLM Safety Workshop Seat (1 x INR 1500.00)
  2. Evaluation Lab Workbook (1 x INR 450.00)
Paid Total: Rs. 1950""",
        {
            "invoice_id": "PCT-909",
            "vendor_name": "PromptCraft Training LLP",
            "invoice_date": "2026-12-21",
            "total_amount": 1950.0,
            "currency": "INR",
            "items": [
                {"description": "LLM Safety Workshop Seat", "quantity": 1, "unit_price": 1500.0},
                {"description": "Evaluation Lab Workbook", "quantity": 1, "unit_price": 450.0},
            ],
        },
    ),
]


def write_samples(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    ground_truth: dict[str, dict] = {}
    for filename, text, truth in SAMPLE_INVOICES:
        (target_dir / filename).write_text(text.strip() + "\n", encoding="utf-8")
        ground_truth[filename] = truth
    (target_dir / "ground_truth.json").write_text(json.dumps(ground_truth, indent=2), encoding="utf-8")


if __name__ == "__main__":
    write_samples(Path("sample_docs"))
    print("Generated 10 sample invoices and ground_truth.json in sample_docs/.")
