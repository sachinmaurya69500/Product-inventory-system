from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class UserRecord:
    username: str
    password_hash: str
    role: str = "staff"
    created_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "password_hash": self.password_hash,
            "role": self.role,
            "created_at": self.created_at,
        }


@dataclass
class ProductRecord:
    name: str
    sku: str
    category: str
    price: float
    quantity_in_stock: int
    minimum_threshold: int
    supplier_name: str
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "sku": self.sku,
            "category": self.category,
            "price": self.price,
            "quantity_in_stock": self.quantity_in_stock,
            "minimum_threshold": self.minimum_threshold,
            "supplier_name": self.supplier_name,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


def normalize_role(role: str) -> str:
    if role in {"manager", "staff"}:
        return role
    return "staff"


def normalize_product_payload(form_data: dict[str, Any]) -> dict[str, Any]:
    def to_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def to_int(value: Any, default: int = 0) -> int:
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    return {
        "name": str(form_data.get("name", "")).strip(),
        "sku": str(form_data.get("sku", "")).strip().upper(),
        "category": str(form_data.get("category", "")).strip(),
        "price": to_float(form_data.get("price", 0)),
        "quantity_in_stock": to_int(form_data.get("quantity_in_stock", 0)),
        "minimum_threshold": to_int(form_data.get("minimum_threshold", 0)),
        "supplier_name": str(form_data.get("supplier_name", "")).strip(),
    }


def calculate_total_inventory_value(products: list[dict[str, Any]]) -> float:
    return round(sum(p.get("price", 0) * p.get("quantity_in_stock", 0) for p in products), 2)
