"""Commit changes to disk before publishing changed state in memory."""
from copy import deepcopy
from pathlib import Path
from .core import Inventory
from .storage import save

class InventoryService:
    def __init__(self, path, inventory=None):
        self.path = Path(path)
        self.inventory = inventory if inventory is not None else Inventory()

    def change(self, operation, *args, **kwargs):
        if operation not in {"register", "receive", "consume"}:
            raise ValueError("Unsupported operation")
        candidate = deepcopy(self.inventory)
        result = getattr(candidate, operation)(*args, **kwargs)
        save(candidate, self.path)
        self.inventory = candidate
        return result
