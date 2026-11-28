"""Missing file means first run; other load failures abort without saving."""
from pathlib import Path
from .core import Inventory
from .storage import load
from .service import InventoryService

class StartupError(Exception):
    pass

def open_service(path):
    path = Path(path)
    try:
        inventory = load(path)
    except FileNotFoundError as exc:
        if path.is_symlink():
            raise StartupError("Data path is a broken symbolic link") from exc
        inventory = Inventory()
    except (OSError, ValueError, UnicodeError) as exc:
        raise StartupError(f"Could not open {path}: {exc}. The file was not changed.") from exc
    return InventoryService(path, inventory)
