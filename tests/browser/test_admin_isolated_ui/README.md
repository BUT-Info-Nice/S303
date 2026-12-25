# ADMIN Playwright acceptance suite

Run all ADMIN-01..ADMIN-16 scenarios with `python3 tests/browser/run_admin_suite.py`; select cases with `--tests ADMIN-01 ADMIN-12` or use `--from ADMIN-07`.

Tests use visible forms, buttons, links, and selectors. API calls are intercepted with deterministic fixtures, so they validate browser interactions and request payloads without touching shared data. They do not prove production API, mail-server or database behavior. Critical deployment checks should also run against a disposable isolated database.

The implemented console is `/admin/index.html`; it uses the `FACTURE_ADMIN_TOKEN` bearer gate. ADMIN-12 links to the invoice/credit-note screen. Client notification currently writes to the local notification journal only; there is no SMTP delivery. Mailing campaign blocking is recorded locally and does not control an external mailing service. Database supervision reports the shared application schema and logical database services, not physical per-client databases. These boundaries are shown in the UI and documented in the project README.
