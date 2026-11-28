"""Inventory rules, independent of files and GUI widgets."""
from dataclasses import replace
from uuid import uuid4
from datetime import datetime, timezone
from .models import InventoryItem, InventoryTransaction
from .validation import text, quantity

class Inventory:
    def __init__(self):
        self._items = {}
        self._transactions = []

    def get(self, item_id):
        try:
            return self._items[item_id]
        except KeyError as exc:
            raise ValueError("Unknown inventory item") from exc

    def items(self):
        return tuple(sorted(self._items.values(), key=lambda item: (item.name.casefold(), item.sku.casefold())))

    def transactions(self):
        return tuple(self._transactions)

    def find_sku(self, sku):
        sku = text(sku, "SKU").casefold()
        return next((item for item in self._items.values() if item.sku.casefold() == sku), None)

    def register(self, sku, name, opening=0, unit="each"):
        sku = text(sku, "SKU")
        quantity(opening)
        if self.find_sku(sku):
            raise ValueError("SKU already exists")
        item = InventoryItem(str(uuid4()), sku, name, unit, opening)
        tx = InventoryTransaction(str(uuid4()), item.item_id, "opening", opening,
                                  datetime.now(timezone.utc).isoformat(), "Opening balance")
        self._items[item.item_id] = item
        self._transactions.append(tx)
        return item

    def _record(self, item_id, kind, amount, note=""):
        if kind not in ("receipt", "consumption"):
            raise ValueError("Use registration for an opening balance")
        quantity(amount, positive=True)
        item = self.get(item_id)
        balance = item.quantity + (amount if kind == "receipt" else -amount)
        if balance < 0:
            raise ValueError("Insufficient stock")
        tx = InventoryTransaction(str(uuid4()), item_id, kind, amount,
                                  datetime.now(timezone.utc).isoformat(), note)
        changed = replace(item, quantity=balance)
        self._items[item_id] = changed
        self._transactions.append(tx)
        return changed

    def receive(self, item_id, amount, note=""):
        return self._record(item_id, "receipt", amount, note)

    def consume(self, item_id, amount, note=""):
        return self._record(item_id, "consumption", amount, note)

    def search(self, query=""):
        query = query.strip().casefold()
        return tuple(item for item in self.items()
                     if query in item.sku.casefold() or query in item.name.casefold())

    def summary(self):
        items = self.items()
        return {"item_count": len(items), "out_of_stock": sum(item.quantity == 0 for item in items)}
