"""Run with: python -m inventory --data data/inventory.json"""
import argparse
import sys
from pathlib import Path
from .startup import open_service, StartupError

def main(argv=None):
    parser = argparse.ArgumentParser(description="Single-user inventory desktop app")
    parser.add_argument("--data", type=Path, default=Path("data/inventory.json"))
    args = parser.parse_args(argv)
    try:
        service = open_service(args.data)
    except StartupError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    try:
        from .gui import InventoryApp
        app = InventoryApp(service)
        app.mainloop()
    except ImportError as exc:
        print(f"GUI dependency unavailable: {exc}. Install Python with Tk support.", file=sys.stderr)
        return 1
    except Exception as exc:
        # Only convert Tk initialization errors into a concise startup message.
        # All other exceptions retain their traceback for debugging.
        import tkinter
        if not isinstance(exc, tkinter.TclError):
            raise
        print(f"Could not start the GUI: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
