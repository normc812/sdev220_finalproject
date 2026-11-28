"""Tkinter UI; every successful edit is saved immediately."""
import tkinter as tk
from tkinter import ttk, messagebox

class InventoryApp(tk.Tk):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.title("Inventory")
        self.geometry("850x500")
        self.minsize(600, 350)
        self.toolbar = ttk.Frame(self, padding=8)
        self.toolbar.pack(fill="x")
        self.body = ttk.Frame(self, padding=8)
        self.body.pack(fill="both", expand=True)
        for method in ("build_table", "build_search", "build_add", "build_stock", "build_status"):
            if hasattr(self, method):
                getattr(self, method)()
        if hasattr(self, "refresh"):
            self.refresh()
        if hasattr(self, "close_app"):
            self.protocol("WM_DELETE_WINDOW", self.close_app)

    def build_table(self):
        from .selection import SelectionMap
        self.selection_map = SelectionMap()
        columns = ("sku", "name", "unit", "quantity")
        self.table = ttk.Treeview(self.body, columns=columns, show="headings", selectmode="browse")
        for column in columns:
            self.table.heading(column, text=column.title())
            self.table.column(column, width=130, minwidth=70)
        scroll = ttk.Scrollbar(self.body, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        self.details = tk.StringVar(value="Select an item")
        ttk.Label(self, textvariable=self.details, padding=8).pack(fill="x")
        self.table.bind("<<TreeviewSelect>>", self.show_details)

    def refresh(self):
        selected = None
        if self.table.selection():
            try:
                selected = self.selection_map.resolve(self.table.selection())
            except ValueError:
                pass
        self.table.delete(*self.table.get_children())
        self.selection_map.clear()
        query = self.search_var.get() if hasattr(self, "search_var") else ""
        for item in self.service.inventory.search(query):
            row = self.table.insert("", "end", iid=item.item_id,
                                    values=(item.sku, item.name, item.unit, item.quantity))
            self.selection_map.add(row, item.item_id)
        if selected and self.table.exists(selected):
            self.table.selection_set(selected)
        self.show_details()

    def selected_item_id(self):
        return self.selection_map.resolve(self.table.selection())

    def show_details(self, event=None):
        try:
            item = self.service.inventory.get(self.selected_item_id())
            self.details.set(f"{item.sku} | {item.name} | {item.quantity} {item.unit}")
        except ValueError:
            self.details.set("Select an item")

    def build_search(self):
        self.search_var = tk.StringVar()
        ttk.Label(self.toolbar, text="Search:").pack(side="left")
        ttk.Entry(self.toolbar, textvariable=self.search_var, width=24).pack(side="left", padx=6)
        self.search_var.trace_add("write", lambda *args: self.refresh())

    def build_add(self):
        ttk.Button(self.toolbar, text="Add Item", command=self.add_item).pack(side="left", padx=4)

    def add_item(self):
        from .dialogs import FormDialog
        from .validation import parse_quantity
        def submit(values):
            self.service.change("register", values["sku"], values["name"],
                                parse_quantity(values["opening"]), values["unit"])
            self.refresh()
            if hasattr(self, "status"):
                self.status.set("Item added and saved")
        FormDialog(self, "Add Item", [("sku", "SKU", ""), ("name", "Name", ""),
                                     ("unit", "Unit", "each"), ("opening", "Opening quantity", "0")], submit)

    def build_stock(self):
        ttk.Button(self.toolbar, text="Receive", command=lambda: self.stock_dialog("receive")).pack(side="left", padx=4)
        ttk.Button(self.toolbar, text="Consume", command=lambda: self.stock_dialog("consume")).pack(side="left", padx=4)

    def stock_dialog(self, operation):
        from .dialogs import FormDialog
        from .validation import parse_quantity
        try:
            item_id = self.selected_item_id()
            item = self.service.inventory.get(item_id)
        except ValueError as exc:
            messagebox.showwarning("Select an item", str(exc), parent=self)
            return
        def submit(values):
            self.service.change(operation, item_id, parse_quantity(values["amount"], positive=True), values["note"])
            self.refresh()
            if hasattr(self, "status"):
                self.status.set(f"{operation.title()} completed and saved")
        FormDialog(self, f"{operation.title()}: {item.sku}",
                   [("amount", "Quantity", "1"), ("note", "Note (optional)", "")], submit)

    def build_status(self):
        self.status = tk.StringVar(value=f"Ready | Data file: {self.service.path.resolve()}")
        ttk.Label(self, textvariable=self.status, padding=8, relief="sunken").pack(fill="x")

    def close_app(self):
        # Every accepted operation is already saved. An open modal dialog must
        # be saved or cancelled before the main window can be used again.
        self.destroy()
