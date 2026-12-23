# Live provisioning canaries (disposable `vbox` only)

These tests **create real operating-system resources**. They are not part of
`test-provisioning-safe.py` and must never run on a client or production VM.
The live suite is not executed by the development tests.

## Current safety model

- A live run requires three explicit environment confirmations, unique IDs and a
  unique DNS label. Missing any check refuses before calling the helper.
- The root-owned policy must already have `enabled: true`,
  `test_mode: true`, `test_database_name: "sae_prov_test"`,
  `server_ip: "192.168.56.50"`, and `local_zone: "dataminer.sae.fr"`.
  The installed helper module must exactly match the repository module. The
  script never edits this policy, updates the helper, or turns the opt-in on.
- In test mode, the helper accepts only the exact database target
  `sae_prov_test`; a different database target or lab identity is rejected.
- The suite preflights BIND, Apache, MariaDB, Postfix, Dovecot, the vmail user/group,
  active user quotas, network binding, `www-data` traversal of the tenant root,
  IDs, DNS names and resource paths before the first helper request. Hosting and mailbox canaries request a 50 MiB quota;
  the suite refuses before provisioning if user quotas are not active on `/`.
- The database test uses only `sae_prov_test`. It does not query or write the
  application database `datamining`.
- Credentials returned by database/mailbox operations are captured in memory
  and are never printed.
- No automatic cleanup is attempted: deleting resources after a partial live
  run could remove unrelated data. Take a disposable VM snapshot first and
  revert that snapshot after collecting results.

## What a successful live run creates

Using the chosen `SAE_LIVE_CLIENT_ID`, `SAE_LIVE_SERVICE_ID`, and label, the
suite creates one local DNS record, one hosting account/vhost with a 50 MiB
filesystem quota and temporary HTTP marker, one MariaDB login scoped to
`sae_prov_test`, and one mailbox account/Maildir with a 50 MiB filesystem
quota. These are real resources; the script refuses to overwrite matching
accounts, names, paths, or saved secrets.

## Preconditions

The current `vbox` state is **not ready for the full live suite**: Postfix and
Dovecot were left stopped/disabled, and the helper policy is still disabled
with an empty `server_ip`. Do not change those settings just to make the test
pass. First decide explicitly whether to authorize a live provisioning run and
prepare the services on the disposable VM.

The helper test mode only changes the database destination. Other resource
kinds remain real system provisioning when the global `enabled` opt-in is on.

## Invocation

Safe suite only (no real resource creation):

```bash
cd ~/S303
python3 projet/tests-manuels/test-provisioning-all.py
```

Live canaries (only after separate explicit approval and a disposable-VM
snapshot):

```bash
cd ~/S303
sudo -v  # cache sudo authorization; the test itself uses sudo -n
export SAE_RUN_REAL_PROVISIONING=YES
export SAE_LIVE_CONFIRM=I_CONFIRM_REAL_PROVISIONING_ON_DISPOSABLE_VBOX
export SAE_SNAPSHOT_CONFIRMED=YES
export SAE_LIVE_CLIENT_ID=9081       # choose unused, disposable numeric IDs
export SAE_LIVE_SERVICE_ID=7007      # choose unused, disposable numeric IDs
export SAE_LIVE_LABEL=canari-unique  # choose a unique lowercase DNS label
python3 projet/tests-manuels/test-provisioning-all.py --live
```

Do not use the live command as a way to enable provisioning. All policy and
service conditions must already be intentionally prepared and approved by the
operator. The live test's confirmation flags do not replace authorization.

The example IDs/label are illustrative only; do not reuse them if any matching
resource exists. A successful or partial run leaves resources on the VM; revert
the pre-test snapshot to clean up. This test project does not authorize or
perform that opt-in by itself.
