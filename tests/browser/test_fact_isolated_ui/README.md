# FACT browser + API suite

Run from the repository root:

```sh
python3 tests/browser/run_fact_suite.py
python3 tests/browser/run_fact_suite.py --tests FACT-01 FACT-05
python3 tests/browser/run_fact_suite.py --from FACT-09
```

Les cas avec schéma temporaire utilisent `sudo mysql` automatiquement, comme les suites CART/ORD. Pour un compte admin TCP explicite, définir `CART_ADMIN_VIA_SUDO=0`, `CART_ADMIN_DB_USER` et `CART_ADMIN_DB_PASS` dans l'environnement.

`test_cart_isolated_db.py --case FACT-NN` contains the backend checks. Mutating order/invoice cases run in a disposable schema and remove it on teardown. FACT-05/06/08 use the configured existing database in read-only mode; they never create a schema. FACT-06/08 need an existing reference invoice; create one through the normal customer checkout beforehand, then optionally select it with `FACT_TEST_INVOICE_ID`. FACT-08 requires its PDF file to already exist; the read-only check never triggers on-demand generation. FACT-07 uses `FACT_CLIENT_B_EMAIL` and `FACT_CLIENT_B_PASSWORD` to authenticate a second real client; without those credentials it reports orange rather than creating a database. FACT-09 generates a synthetic PDF in a temporary directory and never connects to the database.

For the scenarios with an existing customer web surface (checkout/dashboard), Playwright also clicks through the UI against isolated API fixtures. Those UI checks validate rendering and interaction only; the backend assertions run separately against the real API. Missing product flows (mail sending, reminders/suspension, payment-status editing, invoice types/admin credits) are reported orange, never green. FACT-11 injects a PDF-generation failure in its isolated backend process and verifies that the order/invoice still persist and the checkout displays the failure clearly. FACT-09 generates its synthetic PDF in a temporary directory without connecting to or changing a database.

A red result means an implemented acceptance criterion failed. Orange means the feature/test precondition is unavailable. Requires PHP CLI, MySQL CLI/admin access for disposable-schema scenarios, Playwright + Chromium for browser-interaction cases, and optionally `pdftotext` for FACT-09.
