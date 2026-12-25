# FACT browser + API suite

Run from the repository root:

```sh
python3 tests/browser/run_fact_suite.py
python3 tests/browser/run_fact_suite.py --tests FACT-01 FACT-05
python3 tests/browser/run_fact_suite.py --from FACT-09
```

Les cas avec schéma temporaire utilisent `sudo mysql` automatiquement, comme les suites CART/ORD. Pour un compte admin TCP explicite, définir `CART_ADMIN_VIA_SUDO=0`, `CART_ADMIN_DB_USER` et `CART_ADMIN_DB_PASS` dans l'environnement.

`test_cart_isolated_db.py --case FACT-NN` contains the backend checks. Mutating order/invoice cases run in a disposable schema and remove it on teardown. FACT-05/06/07/08 create short-lived client/invoice fixture rows in the configured existing database, exercise only GET behavior through the real API, then delete the fixture clients (and their cascaded invoice) in `finally`. They do not create or recreate a database/schema and never edit demo rows. FACT-08 pre-generates its PDF in a temporary directory before the GET, so the endpoint does not need to generate or update the invoice. FACT-09 generates a synthetic PDF in a temporary directory and never connects to the database.

For the scenarios with an existing customer web surface (checkout/dashboard), Playwright also clicks through the UI against isolated API fixtures. Those UI checks validate rendering and interaction only; the backend assertions run separately against the real API. FACT-13 through FACT-17 now exercise the notification journal, three-reminder suspension, admin payment-status workflow, invoice type selector, and admin credit-note workflow. Set `FACTURE_ADMIN_TOKEN` on the server and apply `projet/back/migrations/20261222_facturation_avoirs.sql` to existing databases before using the admin page at `/admin/factures.html`. The admin token is entered at runtime and is never stored in source or browser storage. FACT-11 injects a PDF-generation failure in its isolated backend process and verifies that the order/invoice still persist and the checkout displays the failure clearly. FACT-09 generates its synthetic PDF in a temporary directory without connecting to or changing a database.

A red result means an implemented acceptance criterion failed. Orange means the feature/test precondition is unavailable. Requires PHP CLI, MySQL CLI/admin access for disposable-schema scenarios, Playwright + Chromium for browser-interaction cases, and either `pypdf` in the active venv (`python -m pip install pypdf`) or the system `pdftotext` command for FACT-09.
