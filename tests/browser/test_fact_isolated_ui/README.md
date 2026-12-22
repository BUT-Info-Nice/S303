# FACT browser + API suite

Run from the repository root:

```sh
python3 tests/browser/run_fact_suite.py
python3 tests/browser/run_fact_suite.py --tests FACT-01 FACT-05
python3 tests/browser/run_fact_suite.py --from FACT-09
```

Les cas avec schéma temporaire utilisent `sudo mysql` automatiquement, comme les suites CART/ORD. Pour un compte admin TCP explicite, définir `CART_ADMIN_VIA_SUDO=0`, `CART_ADMIN_DB_USER` et `CART_ADMIN_DB_PASS` dans l'environnement.

`test_cart_isolated_db.py --case FACT-NN` contains the backend checks. Mutating order/invoice cases run in a disposable schema and remove it on teardown. FACT-05/06/08/09 use the configured existing database in read-only mode; they never create a schema. For FACT-08/09 a PDF must already exist, so the read-only checks do not trigger on-demand PDF generation. FACT-07 is orange if there is no configured second-client credential rather than creating a database for a read-only isolation check.

For the scenarios with an existing customer web surface (checkout/dashboard), Playwright also clicks through the UI against isolated API fixtures. Those UI checks validate rendering and interaction only; the backend assertions run separately against the real API. Missing product flows (mail sending, reminders/suspension, payment-status editing, invoice types/admin credits, or a safely injectable TCPDF-absent runtime) are reported orange, never green.

A red result means an implemented acceptance criterion failed. Orange means the feature/test precondition is unavailable. Requires PHP CLI, MySQL CLI/admin access for disposable-schema scenarios, Playwright + Chromium for browser-interaction cases, and optionally `pdftotext` for FACT-09.
