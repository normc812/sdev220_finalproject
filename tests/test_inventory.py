"""Unit tests for the inventory package, one test class per module or feature."""
import unittest
import inventory


class ScaffoldTests(unittest.TestCase):
    def test_package_imports(self):
        # The package imports and has a docstring.
        self.assertIsNotNone(inventory.__doc__)


from inventory.validation import quantity, parse_quantity, text


class ValidationTests(unittest.TestCase):
    def test_valid(self):
        # parse_quantity trims spaces and returns an int; text trims too.
        self.assertEqual(parse_quantity(" 12 "), 12)
        self.assertEqual(text(" A ", "Name"), "A")
    def test_invalid(self):
        # quantity() accepts only non-negative ints. A bool counts as invalid
        # even though True is technically an int, and "2" must be a real int.
        for value in (-1, True, 1.5, "2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                quantity(value)
        # parse_quantity rejects text that isn't a whole non-negative number.
        for value in ("-1", "1.2", "", "abc"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_quantity(value)
        # positive=True also rejects zero (used for receive and consume).
        with self.assertRaises(ValueError):
            quantity(0, positive=True)


from inventory.models import InventoryItem


class ItemTests(unittest.TestCase):
    def test_item(self):
        # Quantity defaults to 0, and an empty SKU is rejected.
        self.assertEqual(InventoryItem("id", "SKU", "Bolt").quantity, 0)
        with self.assertRaises(ValueError):
            InventoryItem("id", "", "Bolt")


from inventory.models import InventoryTransaction


class TransactionTests(unittest.TestCase):
    def test_transaction(self):
        # A valid transaction keeps its amount; an unknown kind ("move") is rejected.
        tx = InventoryTransaction("t", "i", "receipt", 2, "2026-11-14T12:00:00+00:00")
        self.assertEqual(tx.amount, 2)
        with self.assertRaises(ValueError):
            InventoryTransaction("t", "i", "move", 2, tx.timestamp)


from inventory.core import Inventory


class CollectionTests(unittest.TestCase):
    def test_empty(self):
        # A new inventory has no items, finds no SKUs, and get() fails on an unknown id.
        inv = Inventory()
        self.assertEqual(inv.items(), ())
        self.assertIsNone(inv.find_sku("ABC"))
        with self.assertRaises(ValueError):
            inv.get("missing")


class RegistrationTests(unittest.TestCase):
    def test_register(self):
        # Registering stores the opening quantity and logs an "opening" transaction.
        inv = Inventory()
        item = inv.register("A", "Bolt", 4)
        self.assertEqual(inv.get(item.item_id).quantity, 4)
        self.assertEqual(inv.transactions()[0].kind, "opening")
        # SKUs are case-insensitive: "a" duplicates "A" and must not be added.
        with self.assertRaises(ValueError):
            inv.register("a", "Duplicate")
        self.assertEqual(len(inv.items()), 1)


class RecordingTests(unittest.TestCase):
    def test_failed_change_is_unchanged(self):
        # Consuming more than is in stock fails and leaves quantity and history alone.
        inv = Inventory()
        item = inv.register("A", "Bolt", 2)
        before = inv.transactions()
        with self.assertRaises(ValueError):
            inv._record(item.item_id, "consumption", 3)
        self.assertEqual(inv.get(item.item_id).quantity, 2)
        self.assertEqual(inv.transactions(), before)


class ReceiptTests(unittest.TestCase):
    def test_receive(self):
        # Receiving 3 onto 2 gives 5.
        inv = Inventory()
        item = inv.register("A", "Bolt", 2)
        self.assertEqual(inv.receive(item.item_id, 3).quantity, 5)


class ConsumptionTests(unittest.TestCase):
    def test_consume(self):
        # Consuming everything leaves 0; consuming one more is rejected.
        inv = Inventory()
        item = inv.register("A", "Bolt", 2)
        self.assertEqual(inv.consume(item.item_id, 2).quantity, 0)
        with self.assertRaises(ValueError):
            inv.consume(item.item_id, 1)


class ReportingTests(unittest.TestCase):
    def test_search_and_summary(self):
        # Search ignores case. The summary counts items and how many have 0 stock.
        inv = Inventory()
        inv.register("B1", "Bolt", 4)
        inv.register("N1", "Nut", 0)
        self.assertEqual(len(inv.search("bolt")), 1)
        self.assertEqual(inv.summary(), {"item_count": 2, "out_of_stock": 1})


from inventory.storage import serialize
import json


class SerializationTests(unittest.TestCase):
    def test_document(self):
        # The JSON text has the schema version, the items, and one transaction.
        inv = Inventory()
        inv.register("A", "Bolt", 4)
        data = json.loads(serialize(inv))
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["items"][0]["quantity"], 4)
        self.assertEqual(len(data["transactions"]), 1)


import tempfile
from pathlib import Path
from unittest.mock import patch
from inventory.storage import save


class SaveTests(unittest.TestCase):
    def test_replace_failure_preserves_original(self):
        # If the final file swap fails, the old file stays as it was
        # and no temporary file is left behind.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            path.write_text("original", encoding="utf-8")
            with patch("inventory.storage.os.replace", side_effect=OSError("blocked")):
                with self.assertRaises(OSError):
                    save(Inventory(), path)
            self.assertEqual(path.read_text(encoding="utf-8"), "original")
            self.assertEqual(len(list(path.parent.iterdir())), 1)
    def test_write(self):
        # A normal save writes valid JSON with an empty item list.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            save(Inventory(), path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["items"], [])


from copy import deepcopy
from inventory.storage import to_document, from_document, load


class LoadingTests(unittest.TestCase):
    def setUp(self):
        # Each test starts with one item: registered with 4, then 1 consumed.
        self.inv = Inventory()
        item = self.inv.register("A", "Bolt", 4)
        self.inv.consume(item.item_id, 1)
    def test_roundtrip(self):
        # Saving then loading gives back the same data.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            save(self.inv, path)
            self.assertEqual(to_document(load(path)), to_document(self.inv))
    def test_invalid_documents(self):
        # Build five corrupted copies of a good document; each must be rejected.
        original = to_document(self.inv)
        documents = []
        # 1. Stored quantity disagrees with the transaction history.
        changed = deepcopy(original); changed["items"][0]["quantity"] = 99; documents.append(changed)
        # 2. A transaction points at an item that doesn't exist.
        changed = deepcopy(original); changed["transactions"][1]["item_id"] = "missing"; documents.append(changed)
        # 3. The same item appears twice.
        changed = deepcopy(original); changed["items"].append(changed["items"][0]); documents.append(changed)
        # 4. The schema version is a bool, not an int.
        changed = deepcopy(original); changed["schema_version"] = True; documents.append(changed)
        # 5. The history is empty but the item still has stock.
        changed = deepcopy(original); changed["transactions"] = []; documents.append(changed)
        for document in documents:
            with self.subTest(document=document), self.assertRaises(ValueError):
                from_document(document)
    def test_duplicate_json_key(self):
        # A repeated key in the JSON text is an error, not silently accepted.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load(path)


from inventory.service import InventoryService


class ServiceTests(unittest.TestCase):
    def test_commit(self):
        # Each change is saved: reloading the file shows the final quantity (3 - 1 = 2).
        with tempfile.TemporaryDirectory() as directory:
            service = InventoryService(Path(directory) / "inventory.json")
            item = service.change("register", "A", "Bolt", 3)
            service.change("consume", item.item_id, 1)
            self.assertEqual(load(service.path).get(item.item_id).quantity, 2)
    def test_save_failure_rolls_back(self):
        # If saving fails, the change is undone in memory too.
        service = InventoryService("unused.json")
        with patch("inventory.service.save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                service.change("register", "A", "Bolt", 3)
        self.assertEqual(service.inventory.items(), ())


from inventory.selection import SelectionMap


class SelectionTests(unittest.TestCase):
    def test_mapping(self):
        # A table row id maps to an item id, and clearing removes the mapping.
        mapping = SelectionMap()
        mapping.add("row7", "item-A")
        self.assertEqual(mapping.resolve(("row7",)), "item-A")
        mapping.clear()
        with self.assertRaises(ValueError):
            mapping.resolve(("row7",))


from inventory.startup import open_service, StartupError


class StartupTests(unittest.TestCase):
    def test_first_run(self):
        # A missing file starts an empty inventory and doesn't create the file yet.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "new.json"
            self.assertEqual(open_service(path).inventory.items(), ())
            self.assertFalse(path.exists())
    def test_invalid_file_preserved(self):
        # A file that isn't valid JSON raises StartupError and is left unchanged.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("not json", encoding="utf-8")
            with self.assertRaises(StartupError):
                open_service(path)
            self.assertEqual(path.read_text(encoding="utf-8"), "not json")


class EndToEndTests(unittest.TestCase):
    def test_workflow(self):
        # Full path: start, register 10, receive 5, consume 3, then reopen the file.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            service = open_service(path)
            item = service.change("register", "BOLT", "Bolt", 10)
            service.change("receive", item.item_id, 5, "Delivery")
            service.change("consume", item.item_id, 3, "Workshop use")
            reloaded = open_service(path)
            # 10 + 5 - 3 = 12, with three saved transactions.
            self.assertEqual(reloaded.inventory.get(item.item_id).quantity, 12)
            self.assertEqual(len(reloaded.inventory.transactions()), 3)
            self.assertEqual(len(reloaded.inventory.search("bolt")), 1)