# StockSmart
A desktop inventory tool for small retailers. Requires Python 3 with Tkinter (included in standard Windows Python installations). No pip packages required.

## Run
Extract the folder, open it in VS Code, and run `python stocksmart.py` in the terminal. Five simulated products are automatically loaded on first launch. Changes persist in inventory.db. Use the Inventory tab to select a product, record sales or shipments, edit details, search, or export a CSV. Costs in the edit form are entered in cents (250 = $2.50). The Reorder Center recommends target minus current stock when stock is at or below the reorder point. Products can be archived only at zero stock; transaction history is retained.

## Test
Run `python -m unittest -v`. For manual testing, sell four P101 notebooks (24 to 20), receive 45 P102 pens (5 to 50), and attempt to sell more than the available quantity. Capture screenshots of the results. Restart to check persistence. The automated tests use separate databases.

## Limitations
Single-user local prototype; no authentication, supplier ordering, or concurrent-user support. Starting quantities and product metadata changes are not recorded as transactions. Reorder quantities are suggestions, not purchase orders. Inventory value is based on current unit cost, not historical accounting valuation.
