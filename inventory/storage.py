"""Versioned JSON format. Reading strictly validates structure and ledger."""
import json
from dataclasses import asdict
from .core import Inventory
from .models import InventoryItem, InventoryTransaction

SCHEMA_VERSION = 1

def to_document(inventory):
    return {"schema_version": SCHEMA_VERSION,
            "items": [asdict(item) for item in inventory.items()],
            "transactions": [asdict(tx) for tx in inventory.transactions()]}

def serialize(inventory):
    return json.dumps(to_document(inventory), indent=2, ensure_ascii=False, allow_nan=False) + "\n"

import os
import tempfile
from pathlib import Path

def save(inventory, path):
    """Write a same-directory temporary file, flush it, then replace target.

    Single-process desktop use only. No cross-process locking or backups.
    Atomic replacement is not a guarantee against every power-loss scenario.
    """
    payload = serialize(inventory)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".inventory-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

from dataclasses import fields

def _record(record, cls):
    if not isinstance(record, dict) or set(record) != {field.name for field in fields(cls)}:
        raise ValueError(f"Invalid {cls.__name__} fields")
    return cls(**record)

def from_document(document):
    if not isinstance(document, dict) or set(document) != {"schema_version", "items", "transactions"}:
        raise ValueError("Invalid inventory document")
    if type(document["schema_version"]) is not int or document["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported schema version")
    if not isinstance(document["items"], list) or not isinstance(document["transactions"], list):
        raise ValueError("Items and transactions must be lists")
    inv = Inventory()
    skus = set()
    for record in document["items"]:
        item = _record(record, InventoryItem)
        if item.item_id in inv._items or item.sku.casefold() in skus:
            raise ValueError("Duplicate item ID or SKU")
        inv._items[item.item_id] = item
        skus.add(item.sku.casefold())
    balances, opened, transaction_ids = {}, set(), set()
    for record in document["transactions"]:
        tx = _record(record, InventoryTransaction)
        if tx.transaction_id in transaction_ids or tx.item_id not in inv._items:
            raise ValueError("Duplicate transaction or unknown item reference")
        transaction_ids.add(tx.transaction_id)
        if tx.kind == "opening":
            if tx.item_id in opened:
                raise ValueError("Duplicate opening balance")
            opened.add(tx.item_id)
            balances[tx.item_id] = tx.amount
        else:
            if tx.item_id not in opened:
                raise ValueError("Transaction precedes opening balance")
            balances[tx.item_id] += tx.amount if tx.kind == "receipt" else -tx.amount
        if balances[tx.item_id] < 0:
            raise ValueError("Transaction history produces negative stock")
        inv._transactions.append(tx)
    for item in inv.items():
        if item.item_id not in opened or balances[item.item_id] != item.quantity:
            raise ValueError("Item quantity does not match transaction history")
    return inv

def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result

def load(path):
    with Path(path).open(encoding="utf-8") as handle:
        document = json.load(handle, object_pairs_hook=_unique_object)
    return from_document(document)
