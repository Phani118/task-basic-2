"""Schema definition and validation for invoice extraction.

Uses Pydantic v2 when installed, and includes a strict fallback validator
implementing the identical JSON Schema contract for standard-library runs.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

INVOICE_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["invoice_id", "vendor_name", "invoice_date", "total_amount", "currency", "items"],
    "properties": {
        "invoice_id": {"type": "string", "minLength": 2},
        "vendor_name": {"type": "string", "minLength": 2},
        "invoice_date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "total_amount": {"type": "number", "minimum": 0},
        "currency": {"type": "string", "enum": ["INR", "USD", "EUR"]},
        "items": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["description", "quantity", "unit_price"],
                "properties": {
                    "description": {"type": "string"},
                    "quantity": {"type": "integer", "minimum": 1},
                    "unit_price": {"type": "number", "minimum": 0},
                },
            },
        },
    },
}

try:
    from pydantic import BaseModel, Field, field_validator

    PYDANTIC_AVAILABLE = True

    class LineItem(BaseModel):
        description: str = Field(..., min_length=1)
        quantity: int = Field(..., ge=1)
        unit_price: float = Field(..., ge=0)

    class InvoiceData(BaseModel):
        invoice_id: str = Field(..., min_length=2)
        vendor_name: str = Field(..., min_length=2)
        invoice_date: str = Field(..., description="ISO date YYYY-MM-DD")
        total_amount: float = Field(..., ge=0)
        currency: str = Field(..., description="INR, USD, or EUR")
        items: list[LineItem] = Field(..., min_length=1)

        @field_validator("invoice_date")
        @classmethod
        def validate_iso_date(cls, v: str) -> str:
            date.fromisoformat(v)
            return v

        @field_validator("currency")
        @classmethod
        def validate_currency(cls, v: str) -> str:
            v_up = v.upper().strip()
            if v_up not in {"INR", "USD", "EUR"}:
                raise ValueError(f"currency must be INR, USD, or EUR, got '{v}'")
            return v_up

    def validate_invoice(payload: dict[str, Any]) -> dict[str, Any]:
        return InvoiceData.model_validate(payload).model_dump()

except ImportError:
    PYDANTIC_AVAILABLE = False

    @dataclass
    class LineItem:  # type: ignore[no-redef]
        description: str
        quantity: int
        unit_price: float

    @dataclass
    class InvoiceData:  # type: ignore[no-redef]
        invoice_id: str
        vendor_name: str
        invoice_date: str
        total_amount: float
        currency: str
        items: list[LineItem]

    def validate_invoice(payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Root JSON value must be an object.")
        required = ["invoice_id", "vendor_name", "invoice_date", "total_amount", "currency", "items"]
        missing = [k for k in required if k not in payload or payload[k] in (None, "")]
        if missing:
            raise ValueError(f"Missing required field(s): {', '.join(missing)}")

        inv_id = str(payload["invoice_id"]).strip()
        vendor = str(payload["vendor_name"]).strip()
        if len(inv_id) < 2 or len(vendor) < 2:
            raise ValueError("invoice_id and vendor_name must be at least 2 characters.")

        inv_date = str(payload["invoice_date"]).strip()
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", inv_date):
            raise ValueError(f"invoice_date must be YYYY-MM-DD, got '{inv_date}'.")
        date.fromisoformat(inv_date)

        currency = str(payload["currency"]).upper().strip()
        if currency not in {"INR", "USD", "EUR"}:
            raise ValueError(f"currency must be INR, USD, or EUR, got '{currency}'.")

        total = float(payload["total_amount"])
        if total < 0:
            raise ValueError("total_amount must be non-negative.")

        raw_items = payload["items"]
        if not isinstance(raw_items, list) or len(raw_items) < 1:
            raise ValueError("items must be a non-empty list of line item objects.")

        items: list[LineItem] = []
        for idx, it in enumerate(raw_items, start=1):
            if not isinstance(it, dict):
                raise ValueError(f"items[{idx}] must be an object.")
            for key in ("description", "quantity", "unit_price"):
                if key not in it:
                    raise ValueError(f"items[{idx}] missing '{key}'.")
            qty = int(it["quantity"])
            if qty < 1:
                raise ValueError(f"items[{idx}].quantity must be >= 1.")
            price = float(it["unit_price"])
            if price < 0:
                raise ValueError(f"items[{idx}].unit_price must be >= 0.")
            desc = str(it["description"]).strip()
            if not desc:
                raise ValueError(f"items[{idx}].description cannot be empty.")
            items.append(LineItem(description=desc, quantity=qty, unit_price=round(price, 2)))

        model = InvoiceData(
            invoice_id=inv_id,
            vendor_name=vendor,
            invoice_date=inv_date,
            total_amount=round(total, 2),
            currency=currency,
            items=items,
        )
        return asdict(model)
