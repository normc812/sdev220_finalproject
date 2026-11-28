# Final-week manual acceptance checks
Use a new disposable data path. Back up valuable files before testing failures.

1. Launch with `python -m inventory --data data/acceptance.json`.
2. Add SKU BOLT, name Bolt, unit each, opening balance 10.
3. Receive 5, then consume 3. Verify the displayed quantity is 12.
4. Search `bolt`; select the row and confirm details match.
5. Search text with no matches. Receive must ask for a selection.
6. Clear search. Select BOLT and try consuming 13. Verify rejection and quantity 12.
7. Try blank SKU/name/unit, duplicate SKU with different case, negative,
   decimal and nonnumeric quantities. No invalid edit may save.
8. Cancel each dialog. No stock change may result.
9. Close and relaunch with the same path. Verify quantity 12.
10. Inspect JSON: opening 10, receipt 5, consumption 3 must be retained.
11. Launch using a disposable invalid JSON file. Startup must abort and preserve it.
12. At a breakpoint in storage.save, simulate a failure with unit tests (do not
    modify valuable files). Check ServiceTests and SaveTests pass.
13. Verify keyboard Enter submits and Escape cancels; test focus and resizing.
14. Complete final instructions and record OS, Python version and test results.

Not supported: fractional units, jobs, movements, physical adjustments, record
editing/deletion, history UI, multiple simultaneous app instances, cloud syncing,
import of any previous application schema, backups, authentication or encryption.
