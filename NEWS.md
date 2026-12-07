# pyHIDS project news


## Unreleased

### Security

- New files in the monitored folders are now detected: `pyhids run` rescans
  the folders of the rules and reports the files which are not in the
  database. The rules are stored (and signed) with the database, so removing
  a rule from the configuration file does not hide a new file.
- Symbolic links in the monitored folders are now recorded (with their
  target) and checked: new, removed or retargeted symbolic links are
  reported. Folders which can not be read are reported as errors.
- The metadata of the files are now checked: type (e.g. a file replaced by a
  symbolic link), permissions (including setuid/setgid bits), owner and group.
- Removed files are now reported as warnings (instead of errors).
- Non-printable characters in the messages (e.g. in the name of a new file)
  are now escaped: a crafted file name can no longer forge lines in the logs,
  syslog or the emails, nor break the writing of the logs.
- The files are now also hashed with SHA-256, and compared with both SHA-1 and
  SHA-256 (SHA-1 is kept for Hashlookup, MISP, Pandora and the exports). The
  output of the commands is hashed with SHA-256.
- The database format version is now 3. Databases in format version 2 are
  still read, but without the checks above: regenerate them with
  `pyhids gen-base`.

- The database is now stored as JSON and the RSA keys in PEM format instead
  of `pickle`, which allowed code execution through a forged database or key.
  Legacy files are still read with a restricted unpickler (only plain data
  and the RSA key classes are accepted).
- New `pyhids migrate` command to convert legacy files. The hashes are kept
  and the signature is checked before the conversion.
- Database, keys and signature are written atomically.

### Changes

- The `conf` module and the `bin` package are now `pyhids.config` and
  `pyhids.cli`: pyHIDS no longer installs generic top-level modules which
  could conflict with other packages. The command is still `pyhids`.
- Relative paths in the configuration file (`path`, `rules`, `location`,
  monitored files and folders) are now relative to the folder of the
  configuration file, instead of the current folder (which depends on how
  pyHIDS is launched, e.g. by cron). `~` is expanded.
  **Upgrade note:** with `path = var/` and `PYHIDS_CONFIG=~/.pyHIDS/conf.cfg`,
  the data are now in `~/.pyHIDS/var/`. Move your existing `var` folder there,
  or set an absolute `path`.
- `pyhids run` now returns exit code 1 when warnings or errors are raised
  (useful for cron jobs and monitoring).
- Files and commands are checked with a bounded thread pool instead of one
  thread per file.
- Files are hashed in chunks instead of being fully loaded in memory.
- Monitored commands are parsed with `shlex` and have a 60 seconds timeout.
- All YARA rule files (`*.yar` and `*.yara`) of the rules folder are now used.
- Emails are sent with STARTTLS when the server supports it, to several
  recipients (comma-separated `mail_to`).
- New optional `verify_cert` option in the `[misp]` section.
- The private RSA key is now created with 0600 permissions.
- Updated the pre-commit hooks.

### Fix

- The wheel did not contain the `bin` package and the `conf` module, so the
  `pyhids` command installed with pip/pipx could not start.
- `pyhids --version`, `--config` and `--help` no longer need a configuration
  file, and no longer exit with an error code.
- The database signature is now verified on the very same bytes which are
  loaded.
- Fixed file and socket descriptor leaks (log file, private key, irker).
- Fixed race conditions on the warning/error counters.
- `gen-base` now reports the number of files really added to the database.
- Default irker port in the sample configuration is now 6659.


## 0.9.6 (2025-02-17)

### Changes

- Updated dependencies.
- The project is now using Trusted Publishing with Pypi.


## 0.9.5 (2024-08-08)

### Changes

- Improved handling of authentication failure with the MISP server. (3c38012)
- Improved handling of authentication failure with the Pandora server. (b86314a)

### Fix

- The configuration file is now loaded with read_file which returns an
  exception when the configuration file is not found. Closes #6.


## 0.9.4 (2023-10-30)

### Changes

- [MISP lookup] The SHA1 values are now submitted in a single query;
- [MISP lookup] A new argument lets the user specify if the final output must
  be returned as a list of PyMISP Objects instead of the plain json output;
- [MISP lookup] Added possibility to specify the return format (json, stix2, csv, etc.);
- [core] Errors are always displayed, even in non-verbose mode.


## 0.9.3 (2023-10-14)

### Changes

- improved files handling and exit codes;
- improved checks on the loaded database;
- route errors from subprocess.run() to /dev/null.


## 0.9.2 (2023-10-13)

### Fix

Fixed an issue related to the function responsible of returning the version of
the software.


## 0.9.1 (2023-10-13)

### Changes

- various improvements to the command line;
- new argument in order to specify if the output must be more verbose;
- new argument in order to display the version of the software;
- improved the creation of the default folders (for the YARA rules, Bloom
  filter and Cuckoo filter).


## 0.9.0 (2023-10-10)

### New

It is now possible to export the database of pyHIDS in a Bloom or a
Cuckoo filter.

### Changes

Various improvements and minor fixes.


## 0.8.0 (2023-10-06)

### New

YARA can now be used in order to look for malicious files in the database
of pyHIDS.


## 0.7.1 (2023-10-05)

Small fixes and improvements.


## 0.7.0 (2023-10-04)

### New

A MISP server can be queried in order to find potentially malicious files
from the checksums in the database of pyHIDS.



## 0.5.3 (2023-07-19)

### New

Generating a RSA signature and verifying the integrity of the database
is now optional: you can use an other tool.

### Changes

Major improvements to the arguments parser.
