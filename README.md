## pyHIDS

### Presentation

[pyHIDS](https://github.com/cedricbonhomme/pyHIDS) is a
[HIDS](https://en.wikipedia.org/wiki/Host-based_intrusion_detection_system)
(host-based intrusion detection system) for verifying the integrity of a system.

Python >= 3.11 is required.


### Features

* checks the integrity of system's files with a list of rules: content
  (SHA-1 and SHA-256), type, permissions (setuid/setgid bits included), owner
  and group;
* detects new, removed and modified files and symbolic links in the monitored
  folders;
* checks the output of commands (*iptables*, etc.);
* possibility to sign the database (Ed25519) to check its integrity;
* alerts are written in the logs of the system;
* alerts can be sent via email to a list of users;
* alerts can be sent on IRC channels through the
  [irker](https://gitlab.com/esr/irker) IRC client (which should be running as
  a daemon);
* verify files with [Hashlookup](https://github.com/hashlookup),
  [Pandora](https://github.com/pandora-analysis),
  [MISP](https://github.com/MISP) and
  [YARA](https://github.com/virustotal/yara);
* possibility to export the database in a Bloom or a Cuckoo filter.

You can define rules to specify files to be checked.


### Installation

You can use [pipx](https://pypa.github.io/pipx).

```bash
$ pipx install pyHIDS
```

Then create a configuration file, for example `~/.pyHIDS/conf.cfg`, from
[the example](./conf.cfg-sample) (available in the repository and in the
source archive on PyPI), make it readable only by you (it may contain
passwords), and tell pyHIDS where it is:

```bash
$ mkdir -p ~/.pyHIDS
$ cp conf.cfg-sample ~/.pyHIDS/conf.cfg
$ chmod 600 ~/.pyHIDS/conf.cfg
$ export PYHIDS_CONFIG=~/.pyHIDS/conf.cfg
```

With this file you can configure:

- the integration with Hashlookup, Pandora, MISP and YARA;
- the IRC connection for the notifications;
- the SMTP connection for the email notifications;
- the list of files to scan;
- the regular expressions to specify files to scan in a folder;
- the command's output to check.

Relative paths in the configuration file are relative to the folder of the
configuration file. With the example above, the data of pyHIDS (database,
keys, logs) are stored in `~/.pyHIDS/var/`.


### Usage

```bash
$ pyhids gen-keys
Generating Ed25519 keys…
Dumping Keys
Done.

$ pyhids gen-base --sign
Generating database…
2427 files in the database.
312 symbolic links in the database.
1 commands in the database.

$ pyhids run --check-signature
Verifying the integrity of the base of hashes…
Database integrity verified.
Verifying the integrity of the files…
[12/10/23 21:35:26] Error(s) : 0
[12/10/23 21:35:26] Warning(s) : 0
[12/10/23 21:35:26] HIDS finished.
```

You can skip the first step (generation of the keys) if you do not want to
sign the database with the solution provided with pyHIDS (Ed25519) or if you
do not want to sign the database.

The database is stored in JSON and the keys in PEM format.

`pyhids run` exits with the code 1 if a warning or an error is raised.

Change a monitored file and relaunch the program:

```bash
$ pyhids run
Verifying the integrity of the files…
[12/10/23 14:41:51] [warning] /bin/cifsdd changed.
[12/10/23 14:41:51] [warning] /bin/ping metadata changed: mode -rwxr-xr-x -> -rwsr-xr-x.
[12/10/23 14:41:51] [warning] /bin/sshd2 is a new file.
[12/10/23 14:41:51] [warning] /etc/apt/sources.list has been removed.
```

The program warns that the file has changed. When this happens, a warning is
written in the logs of the system (syslog) and, if enabled, sent by email and
on IRC. If no change is detected, only the log file is updated.

Log file generated:

```bash
$ tail var/log
[09/10/23 14:41:51] [notice] /bin/cifscreds ok
[09/10/23 14:41:51] [notice] /bin/mbim-network ok
[09/10/23 14:41:51] [notice] /bin/xclip ok
[09/10/23 14:41:51] [notice] /bin/preparetips5 ok
[09/10/23 14:41:51] [notice] /bin/pamperspective ok
[12/10/23 14:41:51] [warning] /bin/cifsdd changed.
[09/10/23 14:41:51] [notice] /bin/pod2usage ok
[09/10/23 14:41:51] [notice] /bin/mkzftree ok
[09/10/23 14:41:51] Error(s) : 0
[09/10/23 14:41:51] Warning(s) : 1
[09/10/23 14:41:51] HIDS finished.
```

If you want to see the logs in ``syslog`` you have different options
depending on your system:

```bash
$ journalctl --follow
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /etc/resolv.conf changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/mdsearch changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/smbcacls changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/smbspool changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/smbclient changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/smbcquotas changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/smbget changed.
Oct 12 22:58:47 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/nmblookup changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:47] [warning] /bin/rpcclient changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/smbpasswd changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/dbwrap_tool changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/cifsdd changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/net changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/samba-regedit changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/testparm changed.
Oct 12 22:58:48 debian pyhids[98135]: pyHIDS - [12/10/23 22:58:48] [warning] /bin/smbtree changed.
```

```bash
$ journalctl --since="1 minute ago"
```

```bash
$ tail -f /var/log/syslog
```


### Upgrading from pyHIDS 0.9.6 or older

1. **Check where your data are.** Relative paths of the configuration file
   (such as `path = var/`) are now relative to the folder of the configuration
   file, not to the current folder. Move your existing `var` folder next to
   your configuration file, or set an absolute `path`.

2. **Convert the database and the keys.** Older versions stored them with
   `pickle`. They are still read (with a restricted loader, and a warning),
   but convert them. The reference hashes are kept and, if the database is
   signed, its signature is checked before the conversion:

   ```bash
   $ pyhids migrate
   Database integrity verified.
   Public key converted: /home/user/.pyHIDS/var/pyhids_rsa.pub
   Private key converted: /home/user/.pyHIDS/var/pyhids_rsa
   Database converted: /home/user/.pyHIDS/var/database
   Signing the database in /home/user/.pyHIDS/var/database.sig
   ```

3. **Regenerate the database** once you are confident the system is sane. The
   migration can not add the SHA-256 values, the metadata of the files
   (permissions, owner) nor the rules used to detect new files, since they must
   come from a trusted state of the system. Until then, `pyhids run` displays a
   notice and these checks are skipped.

   ```bash
   $ pyhids gen-base --sign
   ```

4. **Optionally, switch to Ed25519 keys.** RSA keys are still supported. To
   use Ed25519 keys, run `pyhids gen-keys` then `pyhids gen-base --sign`.

5. **Check your cron jobs:** `pyhids run` now exits with the code 1 when a
   warning or an error is raised (see [Automatic execution](#automatic-execution)).


### Other features

#### Checks with external tools

Check for known malicious files with Hashlookup, Pandora, MISP or YARA.
Hashlookup, Pandora and MISP are queried with the hashes of **all** the
monitored files: use servers you trust (or your own instances).

```bash
$ pyhids hashlookup
$ pyhids pandora
$ pyhids misp
$ pyhids yara
```

#### Export functions

```bash
$ pyhids export --bloom-filter
Bloom filter generated and stored: var/bloom/bloomfilter.bf
```

```bash
$ pyhids export --cuckoo-filter
Cuckoo filter generated and stored: var/cuckoo/cuckoofilter.cf
```


### Automatic execution

Use the time-based job scheduler, Cron, in order to schedule system scans.
In your shell enter the command:

```bash
$ crontab -e
```

Add the following lines to check the integrity of the system every fifty
minutes. Cron does not load your shell environment: set `PYHIDS_CONFIG` and
use the full path of `pyhids` (given by `which pyhids`):

```bash
PYHIDS_CONFIG=/home/user/.pyHIDS/conf.cfg
*/50 * * * * /home/user/.local/bin/pyhids run --check-signature
```

`pyhids run` exits with the code 1 when a warning or an error is raised, so
cron (or your monitoring) can react to it.

When the email notifications are enabled, pyHIDS sends a report after each
system check, even when nothing changed: if these reports stop, the checks
are no longer running (an attacker may have deleted the cron line, for
example).


### Security considerations

- **Keep the private key away from the monitored system.** An attacker who
  gains root access can read the private key, regenerate the database and
  sign it again. Generate and sign the database on a trusted machine (or
  move the private key away after signing): only the public key is needed by
  `pyhids run --check-signature`.
- **The signature does not prevent replays.** An attacker can put back an
  older database together with its valid signature. Keep a copy of the
  database (or of its hash) outside of the monitored system to compare.
- **Protect the configuration file**: it may contain the SMTP, MISP and
  Pandora credentials (`chmod 600`).


### Releasing

Releases are published to [PyPI](https://pypi.org/project/pyHIDS/) from a
local machine with Poetry.

One-time setup: create an API token on PyPI limited to the *pyHIDS* project
(Account settings → API tokens), then store it (in the system keyring when
one is available):

```bash
$ poetry config pypi-token.pypi <token>
```

For each release:

```bash
# 1. Set the version in pyproject.toml and the release date in NEWS.md.
$ poetry version 0.10.0
# 2. Commit and create an annotated tag (use -s instead of -a to sign it).
$ git commit -am "chg: [RELEASE] 0.10.0"
$ git tag -a v0.10.0 -m "Release 0.10.0 (YYYY-MM-DD)"
# 3. Build from a clean tree and check the wheel.
$ rm -rf dist/ && poetry build
$ python -m zipfile -l dist/pyhids-0.10.0-py3-none-any.whl
# 4. Publish, then push the commit and the tag.
$ poetry publish
$ git push && git push --tags
```

A version can never be uploaded twice to PyPI. To try the procedure first,
use TestPyPI (`poetry config repositories.testpypi https://test.pypi.org/legacy/`
then `poetry publish -r testpypi`, with a TestPyPI token).


### License

[pyHIDS](https://github.com/cedricbonhomme/pyHIDS) is under
[GPLv3](http://www.gnu.org/licenses/gpl-3.0.txt) license.

Copyright (C) 2010-2026 [Cédric Bonhomme](https://www.cedricbonhomme.org)
