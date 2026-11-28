from pathlib import Path
from inventory.startup import open_service
from inventory.gui import InventoryApp

if __name__ == "__main__":
    InventoryApp(open_service(Path("data/preview.json"))).mainloop()
