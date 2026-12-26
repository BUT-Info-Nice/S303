# Live provisioning canaries (disposable lab host only)

These tests **create real operating-system resources**. They are not part of
`test-provisioning-safe.py` and must never run on a client or production VM.
The live suite is not executed by the development tests.

## Current safety model

- A live run requires three explicit environment confirmations, unique IDs and a
  unique DNS label. Missing any check refuses before calling the helper.
- The root-owned policy must already have `enabled: true`,
  `test_mode: true`, `test_database_name: "sae_prov_test"`, plus a `server_ip`
  and a `local_zone`. The default lab identity is the disposable VirtualBox
  layout (`192.168.56.10` / `dataminer.sae.fr`); another isolated lab host is
  selected with `SAE_LAB_IP` / `SAE_LAB_ZONE`. The root-owned policy remains
  authoritative for the canary: the environment variables only fill a missing
  policy value or confirm it, and the canary refuses a value that contradicts
  the policy.
  The installed helper module must exactly match the repository module. The
  script never edits this policy, updates the helper, or turns the opt-in on.
- In test mode, the helper accepts only the exact database target
  `sae_prov_test`, and requires the configured `server_ip` to be a **non-public**
  lab address (private, shared `100.64.0.0/10` or loopback). A public address is
  refused. The address is no longer a fixed literal: `enp0s8`
  `192.168.56.10` and the Headscale address `100.64.0.4` are both accepted.
- The suite preflights BIND, Apache, MariaDB, Postfix, Dovecot, active user
  quotas, network binding, `www-data` traversal of the tenant root,
  IDs, DNS names and resource paths before the first helper request.
- Network binding is checked against the **published lab address**: it must be
  configured on a local interface (`ip -o addr show`), otherwise the suite
  stops with `<ip> is not assigned to a local interface; wrong host for the lab
  canaries`. The exact VirtualBox NAT default route (`default via 10.0.2.2 dev
  enp0s3`) is only required on the disposable vbox; on another lab host set
  `SAE_LAB_ALLOW_NAT_FREE=1` and only the presence of a default route is
  checked. Hosting and mailbox canaries request a 50 MiB quota;
  the suite refuses before provisioning if user quotas are not active on `/`.
- The database test uses only `sae_prov_test`. It does not query or write the
  application database `datamining`.
- Credentials returned by database/mailbox operations are captured in memory
  and are never printed.
- No automatic cleanup is attempted: deleting resources after a partial live
  run could remove unrelated data. Take a disposable VM snapshot first and
  revert that snapshot after collecting results.

## When `setquota` returns 0 and applies nothing

On 26/12/2026 the canary refused with, twice in a row:

```
The 50 MiB quota of saec9096s7022b was not applied after two attempts
(expected 51200 KiB soft/hard, read nothing (Disk quotas for user … : no limited
resources used) then nothing (…) )
```

The account existed, `quota -u` resolved its uid, `setquota` exited 0 — and the
limits never appeared. `diagnostic-quota.sh` measures instead of guessing:

```bash
sudo bash projet/tests-manuels/diagnostic-quota.sh              # facts only
sudo bash projet/tests-manuels/diagnostic-quota.sh --executer   # + experiment
```

It reports the mount and its quota options, the quota file actually present
(`/aquota.user` vs `/quota.user`), `quotaon -p`, the binaries and their package,
the quotas of any `saec…` account still on the host, then (with `--executer`)
replays the write on **two throwaway accounts** — a system one (uid < 1000, like
`<account>b`) and a normal one (uid ≥ 1000) — and, when the command lies, the
kernel's own answer through `strace -e quotactl` (ESRCH, EPERM, EINVAL). The two
accounts are removed on exit unless `--garder-comptes` is given.

When the command lies, the kernel is the only reliable witness: `sonde-quotactl.py`
calls the same `quotactl()` (via `ctypes`, no `strace` needed) and prints
`Q_GETFMT`, `Q_GETINFO`, then `Q_GETQUOTA` / `Q_SETQUOTA` / `Q_GETQUOTA` with
their **errno** — `EPERM`/`EACCES` (quotas off at kernel level), `ESRCH` (no entry
for this uid), `EINVAL` (format incompatible with the mount), `ENOSYS`. On
`sae-server` the facts pointed at exactly that last family: `/` is mounted with
the legacy `quota` option (v1) while `/aquota.user` (v2) is the only file present
and `/quota.user` is absent — and `quotaon -p` prints "is on" while exiting 1.

```bash
sudo python3 projet/tests-manuels/sonde-quotactl.py --compte saec9096s7022b
```

The probe writes the limit (default 51200 KiB blocks), reads it back with every
field dumped, and resets it unless `--laisser` is given. `--lire` gathers without
writing. `diagnostic-quota.sh` runs it on the first `saec…` account it finds.

Its second run on `sae-server` produced the contradiction that matters: the
kernel reported **51200 soft/hard before the write** — exactly the value the
helper had asked for — while `quota -u` and `repquota` still said “no limited
resources used”. Two readings of the same quota disagree, so the next question is
not “why doesn't `setquota` work” but “which reading lies”. The decisive test is
enforcement:

```bash
sudo python3 projet/tests-manuels/sonde-quotactl.py --compte saec9096s7022b --eprouver
```

It sets the limit, then writes 60 MiB **as that account** (`setpriv --reuid`) into
`/tmp` on the same filesystem and cleans up. If the write stops at the limit, the
quota is real and the reading (in the helper, in `quota`, in `repquota`) is what
must be fixed. If 60 MiB land with no refusal, the quota only exists in the
kernel's cache and never reaches `/aquota.user` — a mount/format problem.

The verdict separates the three cases that matter: the quota subsystem writes
nothing at all, it only fails for system-range uids (then the helper must quote
by uid, or the offer must create `<account>b` outside the system range), or it
works and the failed run left a residual account to compare.

### The quota is applied — and both the command and the readings lied

The enforcement probe settled it on 26/12/2026:

```
limite posée à 51200 Kio : rc=0 errno=aucune erreur
sda1: write failed, user block limit reached.
dd : 52428800 octets (50 MiB) copiés
```

The kernel stopped the write exactly at 50 MiB, so the quota **was** applied, while
`setquota` had returned 0 without a visible effect and `quota -u` / `repquota`
answered “no limited resources used”. `/` is mounted with the `quota` option
(journaled quotas, `quotaon -p` prints “is on” and exits 1): limits live in memory
and reach `/aquota.user` lazily. Neither the writing command nor the reading
commands are trustworthy here.

The kernel is, so everything goes through `quotactl()` now:

- `customer_resources.py` sets the limit with `Q_SETQUOTA` and **re-reads it with
  `Q_GETQUOTA`** before declaring success; a quota that the kernel does not echo
  back is still a refusal, never an announcement. `setquota` + `quotasync` +
  `quota -u` remain only as a fallback when the syscall is unavailable;
- the canary judges the three quotas (hosting, backup space, mailbox) on
  `kernel_quota()`, a `Q_GETQUOTA` read through `sonde-quotactl.py`, and keeps
  `sync_quotas()` + `repquota` as secondary evidence in the failure message;
- `sonde-quotactl.py --eprouver` stays the referee: it writes 60 MiB as the
  account and checks that the quota actually stops it.

**Units matter as much as the channel.** `if_dqblk` limits are counted in
**1 KiB blocks** on this kernel, not bytes: `51200` means 50 MiB and stops a write
at 52428800 bytes, while `52428800` is ignored (run n°9 failed on exactly that —
the read returned 51200 and the helper expected 52428800). `sonde-quotactl.py
--unites` measures the convention instead of trusting the header comment.

**And the syscall is not a writer here.** `Q_SETQUOTA` with `dqb_valid = 0`
returns 0 and changes nothing (2048 written, 51200 still read back); the
`setquota` command, which fills `dqb_valid`, does write. So the split is:

| Role | Channel | Why |
|---|---|---|
| Write the limit | `setquota -u … <blocks> <blocks> 0 0 /` | proven: a 50 MiB limit written this way stops a real write at 52428800 bytes |
| Read it back | `quotactl(Q_GETQUOTA)` | proven: reports 51200 while `quota -u` answers “no limited resources used” |
| Secondary | `quota -u`, `repquota`, `quotasync` | kept as human evidence and for hosts where they behave |

`quota -u` and `repquota` are still accepted as proof when they do show the
limit (they are simply silent on this host), and a quota that neither the kernel
nor the commands confirm is refused — never announced.

The whole chain, measured on `saec9096s7022b` (uid 996) on 26/12/2026 — the read
follows the write, so neither of them is a cache:

```
limite actuelle          : ['51200', '51200']
après remise à zéro      : None                          # setquota 0 0 0 0 /
après setquota 51200 Kio : ['51200', '51200']             # setquota 51200 51200
confirmation             : (True, "quotactl : 51200 / 51200 relus par le noyau …")
```

The full incident (four successive measurements, the corrections they forced, and
the raw transcripts) is written up as section 4.15.5 of the project report
(`projet/RAPPORT_SAE_S303.md`), with the terminal evidence in annex F.1.

Quick check on a host, without a full canary (any existing tenant account works):

```
sudo python3 projet/tests-manuels/sonde-quotactl.py --compte saec9096s7022b --unites --mio 2
sudo python3 -c "import sys; sys.path.insert(0, '/usr/local/lib/sae-python'); \
from sae_provision.customer_resources import quota_enforce, quota_blocks; \
print(quota_enforce('saec9096s7022b', 50)); print(quota_blocks(996))"
```

Expected: `VERDICT : unité des limites = blocs de 1 Kio`, then
`(True, 'quotactl : 51200 blocs de 1 Kio (=50 Mio) relus par le noyau (uid …)')`
and `['51200', '51200']`.

### Suspension: the site must actually stop

The canary suspends the tenant it just created, checks three effects, then restores
it, so a regression cannot hide behind a database column:

```
PASS: live hosting suspension (HTTPS refused in 403 with a reason, SFTP access closed)
PASS: live hosting reactivation (site and SFTP access restored)
```

What the helper rewrites (`kind: "suspension"`, `state: "suspendu"` / `"actif"`):

| Element | Suspended | Restored |
|---|---|---|
| vhost `<name>.conf` | `DocumentRoot` = the empty refusal directory (`<web_root>/../suspended`), `DirectoryIndex disabled`, `<Directory>` `Require all denied`, literal `ErrorDocument 403`, TLS kept | the tenant document root, `Require all granted` |
| `sshd_config` | the account's `Match User` block is removed, `sshd -t` then reload | the block is rebuilt as at provisioning |
| accounts, quota, certificates | untouched | untouched (nothing is recreated) |

The refusal reason is a literal `ErrorDocument 403` string carrying the marker
`SAE-SERVICE-SUSPENDU`: no file has to be served, no traversal right granted, no
module added — the 403 cannot degrade into Apache's default page.

The one thing that must exist is the refusal directory itself, and it must be
empty: Apache answers `404` — not `403` — when a vhost's `DocumentRoot` is
missing, which is exactly what the run of 26/12/2026 showed (`9096/7022`, label
`canari17-1626`: `answered 404 instead of 403: the suspension could not be
proven`). The helper therefore creates that directory (root, `0755`) before
writing the vhost, and the failure message names it when a `404` comes back.

The run was repeated the same day with the fix installed and passed (label
`canari18-1635`, commit `67f95ed`, fifteen `PASS` then `LIVE CANARIES
COMPLETED`):

```
PASS: live hosting suspension (HTTPS refused in 403 with a reason, SFTP access closed)
PASS: live hosting reactivation (site and SFTP access restored)
```

The whole case — the gap (a status column that suspended nothing), the fixes that
were rejected, the `404` and its cause, the two faulty PHP tests, the final proof —
is written up in §4.15.6 of the report, with the raw outputs in annexe F.2.

Backup accounts stay open on purpose: the client keeps reading its archives, the
suspension covers the hosting service itself.

The helper does not announce either state on the strength of a rewritten file: it
then queries the vhost (`curl --resolve <name>:443:<lab address> --cacert <tenant
certificate>`) and requires `403` **with** the refusal page when suspended, `200`
**without** it when restored. The result carries `verified` (e.g. `HTTPS 403 vérifié
sur …`); a site that does not reflect the change fails the command with
`the suspension could not be proven`. Same rule as for quotas: no proof, no claim.

The application applies the state **before** writing `services.statut`
(`ServiceState::apply()`), so a helper refusal leaves the status unchanged (502 on
the admin API) and cancels the third invoice reminder instead of logging a
suspension that never happened.

## What a successful live run creates

Using the chosen `SAE_LIVE_CLIENT_ID`, `SAE_LIVE_SERVICE_ID`, and label, the
suite creates one local DNS record, one hosting account/vhost with a 50 MiB
filesystem quota and temporary HTTP marker, that hosting account's **backup
space** and its read-only `<account>b` access, one dated `rsync` snapshot inside
that space, one MariaDB login scoped to `sae_prov_test`, and one mailbox
account/Maildir with a 50 MiB filesystem quota. These are real resources; the
script refuses to overwrite matching accounts, names, paths, or saved secrets.

## Lab profiles: `disposable` (default) or `shared`

The safe script assumes a **disposable** lab host: BIND and Apache started by
hand and not enabled at boot, mail stopped, `53`/`80` confined to loopback and
the lab address. On a host that also serves the site, mail and Docker, that
envreality is false, so the checks would fail on legitimate services.

`SAE_LAB_MODE=shared` (with the explicit `SAE_LAB_SHARED_ACK=YES`) keeps every
provisioning guard — helper, policy, sudoers, `visudo`, the fail-closed payloads,
the lab address, the local DNS answer and the marker page — and only **reports**
the pre-existing outliers (service boot states, listeners outside loopback/lab
address). Nothing is started, stopped or reconfigured by the script.

The NAT default route is checked by looking for *a* `default` line whose gateway
is the VirtualBox NAT gateway (`10.0.2.2`, override with
`SAE_LAB_NAT_GATEWAY`), whatever its extra attributes (`proto dhcp`, `src`,
`metric`) and whichever interface carries it. When no such line exists, the
failure prints the other default routes it found, because that is the useful
information: on 26/12/2026 the check failed on `sae-server` after a Tailscale
session, and a bare “NAT route missing” would not have said that the tailnet had
taken the default route. `SAE_LAB_ALLOW_NAT_FREE=1` waives the check for a host
that is intentionally NAT-free; `SAE_LAB_ROUTE_ONLY=1` with a captured
`SAE_LAB_ROUTE_FILE` replays only this check (used by
`tests/lab/test_safe_lab_network.py`, 9 cases, no `sudo`).

That flag must reach the check itself, which is why it is read by the shell and
passed as an argument: the policy is `0600 root:root`, so its owner and mode are
read through `sudo`, and `sudo` **wipes the environment**. On 26/12/2026 the same
run printed both `INFO: politique activée en mode test : charge … non exécutée`
(the flag was seen) and `FAIL: policy: provisioning must remain disabled` (it was
not seen through `sudo -n`) — the check then analysed a local copy of the JSON,
unprivileged. `tests/lab/test_safe_lab_policy.py` replays both states and pins
that the flag never travels through a privileged environment.

The host path (copy the root file with `sudo cat`, read `sudo stat -c '%u %a'`,
analyse locally) is exercised in the same test file with a **simulated `sudo`**
and overridable paths (`SAE_LAB_CONFIG`) — that path was untested when it read
the *copy's* ownership and refused a perfectly valid policy with “policy is not
root-owned”. `SAE_LAB_POLICY_ONLY=1 SAE_LAB_POLICY_REAL=1 SAE_LAB_CONFIG=<file>`
replays it; the ownership and mode reported by the stub are what get judged.

Because the canary needs an enabled policy, `SAE_LAB_ALLOW_ENABLED_POLICY=1`
switches the policy check from “`enabled: false`” to “`enabled: true` **and**
`test_mode: true` **and** `test_database_name: "sae_prov_test"`”, and skips the
“valid request blocked by disabled policy” payload, which would really
provision. `test-provisioning-all.py --live` sets it for the safe step only.

## What the mailbox canary asserts

The helper never writes a mailbox password to disk: the credential is returned
once in the helper response, and cleartext files left by older versions are
deleted. The canary therefore checks, in this order:

- `Maildir/new` exists under `/var/mail/sae/<account>m1`;
- **no** `<account>m1.mail.json` is present in the secret root (a cleartext
  mailbox secret on disk is a failure, not a pass);
- `/etc/shadow` carries a real `$…` hash for the account (the hash itself is
  never read out or printed) — a locked placeholder means the mailbox has no
  usable password;
- `repquota -u /` shows the requested quota as soft **and** hard limit in 1 KiB
  blocks (50 MB → `51200`);
- an **IMAP session over TLS** really opens with the initial password (implicit
  TLS on 993, then STARTTLS on 143 if it listens), trying both usual login forms
  — the local account name and the full address — because
  `auth_username_format` belongs to the mail server, not to provisioning. The
  certificate is not verified (self-signed lab box), same reasoning as the SFTP
  check: the point is the password. A failure reports the account uid, shell and
  home, plus a pointer to `dovecot -n`, so the operator checks the mail server
  rather than the provisioner;
- SMTP submission auth on 587/465 is attempted too, but reported as `SKIP` when
  no submission port listens: a shared lab host is not required to run one;
- the mailbox owner must **traverse** the shared mail root and **write** into its
  own home. This is checked before the quota probe because the earlier failure
  mode is silent: the helper created `/var/mail/sae` as `0750 root:root`, so a
  non-privileged owner (not in group `root`) could not even reach its own
  mailbox while `getent`, `Maildir` and Dovecot all looked right from root. The
  helper now keeps the SAE mail root at `0755 root:root` (the `/var/mail` system
  spool stays untouched) and the canary names the exact component that refuses
  access, with its `owner:group:mode`;
- the quota is **provoked**, not just read: a 1 MiB write as the mailbox owner
  must succeed, then a 60 MiB write must fail with a quota error and leave the
  probe file under the 50 MiB limit (2 MiB margin). The probe file is always
  removed afterwards.

`repquota` inserts a flag column (`--`, `+`…) between the user name and the
values, and not every version prints it, so the parser tolerates both layouts.

## HTTPS on hosted sites

The CDC asks for `https://` visibility (§5), so a hosted site is no longer served
in clear: the `*:80` vhost only issues `Redirect permanent / https://<fqdn>/`, and
the site itself lives in a `*:443` vhost. Each site gets its own self-signed
certificate (SAN = its own name) under `<tls_root>/<account>/`: directory `0700`
root, private key `0600` root, certificate `0644`. Apache reads the key as root at
startup; no other account can. The lab has no public domain, so a public CA is out
of scope — but the certificate is *per site*, so one site's certificate never
covers another's name. A certificate that does not cover the name is regenerated
on the next provisioning (a site recreated under another label must not inherit a
wrong SAN).

The canary checks three things, because any one of them alone can lie:
HTTP answers `301` to `https://<fqdn>/` (not 200 with the page), the HTTPS request
succeeds with `--cacert <site certificate>` — chain **and** hostname verification,
so a wrong or missing SAN fails — and the served page carries the canary marker.
No HSTS header is sent: with a self-signed certificate it would lock a client's
browser out of the site.

## Client backup space

The CDC asks for a reserved backup space per client, updated daily and kept six
months (§3.1), reachable by the client (§4.2) and reserved at provisioning time
(§4.3). A hosting request therefore also reserves:

- `<backup_root>/<account>` (`/var/backups/sae/clients/<account>`), `root:root
  0755`, **outside the web root**: Apache never serves it and the hosting
  account cannot reach it;
- a dedicated `<account>b` system account (no shell, home = that space), owner of
  the copies (so the offer quota really applies) with its own SFTP chroot
  (`ForceCommand internal-sftp -d /`) and its **own** initial password, distinct
  from the hosting one;
- `backup_account`, `backup_path`, `backup_sftp_host`, `backup_sftp_path`,
  `backup_retention_days` (180) and, on creation, `backup_password` in the
  helper result; the application shows them once with the other credentials and
  strips every `*password*` key before persisting.

The reservation happens **before** the site is created: an existing `…b` account
that does not own that exact space aborts the request (`Refusing to adopt an
existing, unowned system account`) with no vhost, account or secret left behind.

The daily job (`python3 -m sae_provision.setup_server.client_backups`, cron
`03:30`, after the global `03:00` backup) runs `rsync -a --delete
--chown=<account>b /var/www/sae/tenants/<account>/ <space>/<YYYY-MM-DD>/`, then
locks the snapshot down (directories `0555`, files `0440`) and repoints
`<space>/latest`. Retention only prunes that client's snapshots older than
`backup_retention_days`; a client with no reserved space is skipped, never given
one implicitly.

The canary proves the whole chain: the space exists with the right ownership
outside the web root, the `…b` account has its own password and quota, `sshd`
carries its dedicated `Match User …b` block, a real `rsync` snapshot exists with
`index.html` in `0555`/`0440`, and an SFTP login **as `…b`** lists today's
snapshot and the published file inside it.

The quota is read twice, and the first attempt to verify it taught something: on
26/12/2026 the canary refused with `backup quota soft/hard is None`, and
`quota -u saec9095s7021b` answered **`no limited resources used`** — the backup
account really had no limit, although `setquota` had returned 0. Two lessons:

- `repquota -u /` aligns user names on a fixed column; a longer name glues the
  overflow flag to it (`saec9094s7020b--`). The table parser now detaches a `+`/`-`
  suffix, and the canary also asks `quota -u <account>`, which queries the same
  quota file per user with no column layout. A refusal prints both measurements.
- The helper no longer *claims* a quota it did not apply: `_apply_quota()` runs
  `setquota`, reads it back with `quota -u`, and, if the limits are missing,
  retries once — purging the uid's quota record first (`setquota … 0 0 0 0`), in
  case a record inherited from the previous account hides the write. Only then
  does it raise `The … quota of <account> was not applied after two attempts`.
  `quota` is therefore a required hosting binary, and a provisioning that cannot
  set the backup quota fails before creating the site, instead of delivering a
  space with no limit.

## Why the SFTP check lists `/public/` explicitly

`ForceCommand internal-sftp -d /public` sets the session's default directory. An
interactive `sftp` client lists it immediately, but a URL path is absolute inside
the chroot: `sftp://host/` is the chroot root (which only contains `public`),
while `sftp://host/public/` is the published directory. The canary therefore
lists `/public/` for the hosted file **and** the chroot root, which must expose
nothing but `public` — a direct check of the tenant confinement.

## Published directory permissions

The helper sets the tenant chroot to `root:root 0755` and the published
directory to `<account>:www-data`, `chmod 2750`, plus a named and a default ACL
entry `www-data:rwx`. Because a directory with a named POSIX ACL exposes the ACL
**mask** in its group bits, `stat -c %a` reports `2770` even though the helper
issued `chmod 2750`. The canary therefore checks the properties — setgid, owner
`rwx`, nothing for other, group or mask `r-x`/`rwx` — and verifies the ACL
itself with `getfacl`, instead of comparing a literal string.

## Marker page: never bind it to the lab address

The safe script fetches a marker page (`SAE lab HTTP OK`) on a dedicated host,
`SAE_LAB_MARKER_HOST` (default `labo.dataminer.sae.fr`), through
`curl --resolve`. Its vhost **must** be `<VirtualHost *:80>` with that
`ServerName`. An address-scoped vhost (`<VirtualHost 192.168.56.10:80>`) wins
over every name-based vhost on that IP and would serve the lab page instead of
the tenant pages created by provisioning — the hosting canary then fails with
`hosting HTTP response did not contain the unique canary marker`.

## Cleaning up a canary

The canary never cleans up by itself. `projet/tests-manuels/nettoyer-canari.sh`
removes exactly one canary's resources (system account, chroot, vhost and its
site link, managed `Match User` block, `<label>-domain`/`<label>-host` records,
quota/mail secrets). It lists first and only deletes with `--apply`:

```bash
sudo bash projet/tests-manuels/nettoyer-canari.sh saec9082s7008            # label déduit du vhost
sudo bash projet/tests-manuels/nettoyer-canari.sh saec9082s7008 --apply
```

The label is read from the tenant vhost `ServerName` (`<label>-host.<zone>`) when
it is omitted; pass it explicitly only when the vhost is already gone.

Database resources are covered too: the canary's MariaDB account
(`<account>@localhost`) is dropped with its grants, a PostgreSQL role is dropped
when it owns nothing (a warning is printed otherwise, since `REASSIGN OWNED` is an
operator decision), and the tenant secret `<database>.json` is removed. The
shared `sae_prov_test.json` is only removed when it names **this** canary's
account; a secret belonging to another account is kept and reported, because the
helper now refuses to lend one account's password to another.

The canary also drops its label in `<secret_root>/<account>.canary-label`: the
label otherwise lives only in the vhost and the zone file, so a cleanup run after
the vhost is gone could no longer tell which DNS records to remove. The cleanup
reads that marker when the vhost is absent, then deletes it.

Mailbox accounts are covered too: passing the hosting account also removes every
`<account>m<index>` mailbox account found under `/var/mail/sae`, with its mail
tree and its legacy `<account>.mail.json` secret. Passing a mailbox account
(`…m1`) cleans that account and falls back to its hosting parent for the quota
secret and the vhost.

Backup resources are covered too: the `<account>b` account (refused if its home
is not exactly `<backup_root>/<account>`), the `<backup_root>/<account>` space
with its dated snapshots and its `latest` link, both managed SFTP blocks
(hosting and backup), and the quota record of the removed backup uid so a future
account inheriting that uid does not start with a used or exceeded quota.

It refuses any account outside `saec<client>s<service>[m<index>]`, any home not
under the tenant root (or not the exact backup space), and restores
`sshd_config` or the zone file if the reduced version fails `sshd -t` /
`named-checkzone`.

A busy account never aborts the cleanup: on 26/12/2026 `userdel` failed
(`l'utilisateur est actuellement utilisé par le processus 34751`) and, under
`set -Eeuo pipefail`, stopped the script before the vhost, the SFTP block, the
backup space and the DNS records were removed — with no summary. `remove_account()`
now reports the PIDs, terminates the account's processes, retries once, and, if
the account is still busy, records it and continues. A final summary lists what
was **not** removed and the script exits 1, so a partial cleanup can never look
like a complete one. Covered by `tests/lab/test_cleanup_accounts.py`, which
replays the function with simulated commands (no account is touched).

## Host prerequisites the helper checks first

Before touching anything, the helper verifies that the binaries it needs exist
for the requested resource kind — hosting: `useradd chpasswd passwd setfacl
setquota apache2ctl a2ensite sshd systemctl`; local domain:
`named-checkzone rndc`; database: `mariadb` (or `runuser psql`); mailbox:
`useradd chpasswd setquota systemctl`. A missing binary (typically `setfacl`
from the `acl` package) stops the run **before** any account, chroot, vhost or
record is created. A full lab install pulls `acl` with the other packages.

## Ambient `SAE_LAB_*` variables

`test-vbox-safe.sh` and the live canary read the lab profile from `SAE_LAB_*`.
Those variables are meant to be passed **on the command line** (`SAE_LAB_MODE=shared
SAE_LAB_SHARED_ACK=YES sudo … python3 …`). If they are `export`ed in the operator's
shell instead, they leak into supposedly disposable runs: on 26/12/2026 an exported
`SAE_LAB_MODE=shared` made two listener tests of `tests/lab/test_safe_lab_listeners.py`
fail (`F..F.`, `1 != 2`) while the script was correct. The test harness now strips
every ambient `SAE_*` variable before replaying the script, and a regression test
asserts that an exported profile cannot change the scenario. If a lab command behaves
unexpectedly, check `env | grep ^SAE_` first.

## Preconditions

The helper policy is installed disabled by default (`--install-customer-provisioner-only`);
enabling it, starting Postfix/Dovecot and taking the snapshot are explicit
operator decisions. Do not change those settings just to make the test pass.
First decide explicitly whether to authorize a live provisioning run and
prepare the services on the disposable VM.

`test-provisioning-all.py --live` first runs `test-provisioning-safe.py`, which
includes `test-vbox-safe.sh`. That script is read-only, **never stops at the
first failure**: it prints the facts (addresses, routes, service states,
listeners, policy), every PASS/FAIL with the expected value, optional canary
preconditions as `INFO`, then the list of failures — one run is enough to know
what to prepare. It expects the VirtualBox layout by default
(host-only card `enp0s8` = `192.168.56.10/24`, NAT route on `enp0s3`). The card
name, the address and the NAT requirement are adapted with `SAE_LAB_IF`,
`SAE_LAB_IP` and `SAE_LAB_ALLOW_NAT_FREE=1`. On a lab host with another network,
run the canary directly:

```bash
cd ~/S303
export SAE_LAB_IP=<address published in the local zone>
export SAE_LAB_ZONE=<local zone>
sudo -v
python3 projet/tests-manuels/test-provisioning-safe.py   # optional on non-vbox hosts
python3 projet/tests-manuels/test-provisioning-live.py
```

The helper test mode only changes the database destination. Other resource
kinds remain real system provisioning when the global `enabled` opt-in is on.

## One command, with the guards in the right order

Attempts were lost on 26/12/2026 not to the code under test but to the
packaging: the policy left enabled, the suite re-run without `--live`, the
confirmation token truncated when copied, then — after a cleanup put the policy
back at rest — two refusals `policy must be enabled for the canary`, and one
bare `FAILED: PermissionError` (an unprivileged `stat()` on the root-only policy,
fixed by reading it with `sudo stat`). `lancer-canari.sh` performs those checks
once, in order, and puts the policy back at rest on exit (even on failure).

This launcher is the prescribed path for a live run; the exported variables
shown further down are only what it sets, for hand diagnosis.

```bash
# validation only, no root, touches nothing
bash projet/tests-manuels/lancer-canari.sh 9096 7022 canari16-1430 --verifier

# the real thing (disposable VM snapshot required)
sudo bash projet/tests-manuels/lancer-canari.sh 9096 7022 canari16-1430 --snapshot-confirme
```

It refuses identifiers that already exist (`/var/www/sae/tenants/<acct>`, the
backup space, the vhost, the label marker or either system account), refuses to
run without `--snapshot-confirme`, and prints the `nettoyer-canari.sh` command
for the resources it left behind for inspection. `--garder-active` keeps the
policy enabled for a diagnosis instead of restoring it.

## Invocation

Safe suite only (no real resource creation):

```bash
cd ~/S303
# Hôte dédié (profil par défaut) : BIND/Apache lancés à la main, mail arrêté.
python3 projet/tests-manuels/test-provisioning-all.py

# Hôte partagé — le cas de `sae-server`, qui sert aussi le site, le mail, Docker
# et XRDP : les contrôles de démarrage des services et d'écoutes hors boucle
# locale deviennent informatifs, tous les garde-fous de provisioning restent.
export SAE_LAB_MODE=shared SAE_LAB_SHARED_ACK=YES
python3 projet/tests-manuels/test-provisioning-all.py
```

Live canaries (only after separate explicit approval and a disposable-VM
snapshot):

```bash
cd ~/S303
# prescribed path: activates the policy, runs the canaries, puts it back at rest
sudo bash projet/tests-manuels/lancer-canari.sh 9081 7007 canari-unique --snapshot-confirme
```

What the launcher exports, if you need to reproduce a run by hand (diagnosis only —
the policy must then be activated and deactivated yourself):

```bash
sudo -v  # cache sudo authorization; the test itself uses sudo -n
export SAE_RUN_REAL_PROVISIONING=YES
export SAE_LIVE_CONFIRM=I_CONFIRM_REAL_PROVISIONING_ON_DISPOSABLE_VBOX
export SAE_SNAPSHOT_CONFIRMED=YES
export SAE_LIVE_CLIENT_ID=9081       # choose unused, disposable numeric IDs
export SAE_LIVE_SERVICE_ID=7007      # choose unused, disposable numeric IDs
export SAE_LIVE_LABEL=canari-unique  # choose a unique lowercase DNS label
python3 projet/tests-manuels/test-provisioning-all.py --live
```

### Policy states: `repos` and `canari`

The root-owned policy has exactly two legitimate states, and the safe suite only
accepts the first unless it is told otherwise:

| State | `enabled` | Who accepts it |
|---|---|---|
| **repos** (at rest) | `false` | safe suite (`provisioning must remain disabled`), demo, hand-over |
| **canari** | `true` + `test_mode: true` + `test_database_name: "sae_prov_test"` | `test-provisioning-all.py --live` (which passes `SAE_LAB_ALLOW_ENABLED_POLICY=1` to the safe step) |

So a safe run on a VM left in the `canari` state fails with
`policy: AssertionError: provisioning must remain disabled` — that is the guard
working: one of its valid payloads would really provision. Two ways out, and
`projet/tests-manuels/politique-provisionnement.py` does both without editing the
`0600 root:root` JSON by hand:

```bash
sudo python3 projet/tests-manuels/politique-provisionnement.py statut
sudo python3 projet/tests-manuels/politique-provisionnement.py desactiver     # back to repos
sudo SAE_POLICY_CONFIRM=I_CONFIRM_DISPOSABLE_LAB_HOST \
     python3 projet/tests-manuels/politique-provisionnement.py activer        # before a live run
```

Activation is the dangerous direction: it needs the explicit token, and it is
refused unless the policy is in test mode on `sae_prov_test`. Deactivation needs
nothing. The write is atomic and keeps `0600 root:root`; the script re-reads the
policy and refuses if the result differs. Covered by
`tests/lab/test_policy_toggle.py` (8 tests, on a temporary policy only).

Do not use the live command as a way to enable provisioning. All policy and
service conditions must already be intentionally prepared and approved by the
operator. The live test's confirmation flags do not replace authorization.

The example IDs/label are illustrative only; do not reuse them if any matching
resource exists. A successful or partial run leaves resources on the VM; revert
the pre-test snapshot to clean up. This test project does not authorize or
perform that opt-in by itself.
