"""Reusable modal form. Validation and disk errors leave it open."""
import tkinter as tk
from tkinter import ttk, messagebox

class FormDialog(tk.Toplevel):
    def __init__(self, parent, title, fields, submit):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.submit = submit
        self.entries = {}
        self.busy = False
        form = ttk.Frame(self, padding=12)
        form.pack(fill="both", expand=True)
        for row, (key, label, default) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=4)
            entry = ttk.Entry(form, width=36)
            entry.insert(0, default)
            entry.grid(row=row, column=1, padx=4, pady=4)
            self.entries[key] = entry
        buttons = ttk.Frame(form)
        buttons.grid(row=len(fields), column=0, columnspan=2, pady=(10, 0))
        ttk.Button(buttons, text="Save", command=self.accept).pack(side="left", padx=4)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=4)
        self.bind("<Return>", lambda event: self.accept())
        self.bind("<Escape>", lambda event: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_visibility()
        self.grab_set()
        next(iter(self.entries.values())).focus_set()

    def accept(self):
        if self.busy:
            return
        self.busy = True
        try:
            self.submit({key: entry.get() for key, entry in self.entries.items()})
        except (ValueError, OSError) as exc:
            messagebox.showerror("Could not save", str(exc), parent=self)
            self.busy = False
            return
        self.destroy()
