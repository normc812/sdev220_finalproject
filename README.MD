@"
# Inventory App

Single-user desktop inventory app built with Python and Tkinter.

## Run

    python -m inventory --data data/inventory.json

## Test

    python card_check.py

## Not supported

Fractional units, jobs, movements, physical adjustments, record editing or deletion, a history UI, multiple simultaneous app instances, cloud syncing, importing any previous application schema, backups, authentication and encryption.
"@ | Set-Content README.md

git add .
git commit -m "Inventory app: final version"