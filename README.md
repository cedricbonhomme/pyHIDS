## pyHIDS

### Presentation

[pyHIDS](https://github.com/cedricbonhomme/pyHIDS) is a
[HIDS](https://en.wikipedia.org/wiki/Host-based_intrusion_detection_system)
(host-based intrusion detection system) for verifying the integrity of a system.

Python >= 3.11 is required.


### Features

* checks the integrity of system's files with a list of rules: content
  (SHA-1 and SHA-256),
  type, permissions (setuid/setgid bits included), owner and group;
* detects new and removed files in the monitored folders;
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
$ export PYHIDS_CONFIG=~/.pyHIDS/conf.cfg
```

[An example](./conf.cfg-sample) of configuration file is available.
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
generated in the logs of the system and an email is sent to the
administrator. If no change is detected, only the log file is updated.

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

Older versions stored the database and the RSA keys with `pickle`. They are
still read, but with a restricted loader, and a warning is displayed. Convert
them without regenerating the database (so the reference hashes are kept):

```bash
$ pyhids migrate
Database integrity verified.
Public key converted: var/pyhids_rsa.pub
Private key converted: var/pyhids_rsa
Database converted: var/database
Signing the database in var/database.sig
```

If the database is signed, its signature is checked before the conversion.
The RSA keys are kept (converted to PEM) and still supported. To switch to
Ed25519 keys, run `pyhids gen-keys` then `pyhids gen-base --sign`.

The migration keeps the existing hashes but can not add the SHA-256 values,
the metadata of the files (permissions, owner) nor the rules used to detect
new files, since they
must come from a trusted state of the system. Once you are confident the
system is sane, regenerate the database with `pyhids gen-base --sign` to
enable these checks.


### Other features

#### Checks with external tools

Check for known malicious files with Hashlookup, Pandora, MISP or YARA.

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

Add the following line to check the integrity of the system every fifty
minutes:

```bash
*/50 * * * * pyhids run
```

After each system check, pyHIDS sends a report to the administrators.
In the case of an attacker who has deleted the cron line, for example.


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

Copyright (C) 2010-2025 [Cédric Bonhomme](https://www.cedricbonhomme.org)
