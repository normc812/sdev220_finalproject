from dataclasses import dataclass
from .validation import text, quantity

@dataclass(frozen=True)
class InventoryItem:
    item_id: str
    sku: str
    name: str
    unit: str = "each"
    quantity: int = 0

    def __post_init__(self):
        for field in ("item_id", "sku", "name", "unit"):
            object.__setattr__(self, field, text(getattr(self, field), field))
        quantity(self.quantity)

from datetime import datetime

@dataclass(frozen=True)
class InventoryTransaction:
    transaction_id: str
    item_id: str
    kind: str
    amount: int
    timestamp: str
    note: str = ""

    def __post_init__(self):
        for field in ("transaction_id", "item_id"):
            object.__setattr__(self, field, text(getattr(self, field), field))
        if self.kind not in ("opening", "receipt", "consumption"):
            raise ValueError("Unsupported transaction type")
        quantity(self.amount, positive=self.kind != "opening")
        if not isinstance(self.timestamp, str):
            raise ValueError("Timestamp must be text")
        try:
            stamp = datetime.fromisoformat(self.timestamp)
        except ValueError as exc:
            raise ValueError("Invalid transaction timestamp") from exc
        if stamp.tzinfo is None:
            raise ValueError("Transaction timestamp must include a timezone")
        if not isinstance(self.note, str):
            raise ValueError("Note must be text")
