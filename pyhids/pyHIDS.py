#!/usr/bin/env python

import json
import os
import smtplib
import socket
import subprocess
import sys
import syslog
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from email.mime.text import MIMEText
from typing import Any, TextIO

import rsa

from pyhids import config, storage, utils

# lock object to protect the log file, the counters and the report
lock = threading.Lock()
# lock object used when sending alerts via irc
irker_lock = threading.Lock()

# the log file, opened by main()
_log_file: TextIO | None = None
# number of warnings and errors
counters: Counter[str] = Counter()
# alerts to send by email at the end of the scan
report: list[str] = []


def now() -> str:
    """Each log's line contain the local time. It makes research easier."""
    return time.strftime("[%d/%m/%y %H:%M:%S]", time.localtime())


def alert(message: str) -> None:
    """Report a warning through all the configured channels."""
    message = utils.printable(message)
    with lock:
        counters["warning"] += 1
        if config.MAIL_ENABLED:
            report.append(message)
    # pyHIDS log
    log(message, True)
    # reporting alert in syslog
    log_syslog(message)
    if config.IRC_ENABLED:
        # reporting alert via IRC
        log_irker(config.IRC_CHANNEL, message)


def error(message: str) -> None:
    message = utils.printable(message)
    with lock:
        counters["error"] += 1
    log(message, True)


def compare_file_hash(
    target_file: str,
    expected_hash: str | None,
    expected_sha256: str | None = None,
    expected_metadata: dict[str, Any] | None = None,
    verbose: bool = False,
):
    """
    Compare the hash value and the metadata (type, permissions, owner)
    of the target file with the expected values.

    expected_hash (SHA-1) is None for the symbolic links found by the rules:
    only their metadata (including their target) are checked. expected_sha256
    is None for the databases generated before the format version 3.
    """
    try:
        current_metadata = utils.file_metadata(target_file)
    except FileNotFoundError:
        alert(f"{now()} [warning] {target_file} has been removed.")
        return
    except OSError as e:
        error(f"{now()} [error] {target_file} can not be read: {e}")
        return

    ok = True
    if expected_metadata is not None:
        changes = utils.describe_metadata_changes(expected_metadata, current_metadata)
        if changes:
            ok = False
            alert(
                f"{now()} [warning] {target_file} metadata changed: "
                + ", ".join(changes)
                + "."
            )

    if expected_hash is not None:
        try:
            sha1, sha256 = utils.hash_file(target_file)
        except OSError as e:
            error(f"{now()} [error] {target_file} can not be read: {e}")
            return

        if sha1 != expected_hash or (
            expected_sha256 is not None and sha256 != expected_sha256
        ):
            ok = False
            alert(f"{now()} [warning] {target_file} changed.")

    if ok:
        # no changes, just write a notice in the log file
        log(f"{now()} [notice] {target_file} ok", verbose)


def check_new_files(base: storage.Database) -> None:
    """Report the files matching the rules of the database which are not in
    the database (new files in the monitored folders)."""
    if base["rules"] is None:
        log(
            f"{now()} [notice] the database has no rules: new files can not be "
            "detected. Regenerate the database with 'pyhids gen-base'.",
            True,
        )
        return

    def on_error(e: OSError) -> None:
        error(f"{now()} [error] {e.filename} can not be read: {e}")

    for pattern, folder in base["rules"]:
        files, links = utils.search_files(pattern, folder, on_error=on_error)
        for path in files:
            if path not in base["files"]:
                alert(f"{now()} [warning] {path} is a new file.")
        for path in links:
            if path not in base["metadata"]:
                try:
                    target = os.readlink(path)
                except OSError:
                    target = "?"
                alert(
                    f"{now()} [warning] {path} is a new symbolic link "
                    f"(to {target})."
                )


def compare_command_hash(
    command: tuple[str, ...],
    expected_hash: str,
    algorithm: str = "sha256",
    verbose: bool = False,
):
    command_line = " ".join(command)
    try:
        hashed_data = utils.hash_command_output(command, algorithm)
    except (OSError, subprocess.TimeoutExpired) as e:
        error(f"{now()} [error] {command_line} can not be executed: {e}")
        return

    if hashed_data == expected_hash:
        # no changes, just write a notice in the log file
        log(f"{now()} [notice] {command_line} ok", verbose)
    else:
        alert(f"{now()} [warning] {command_line} command output has changed.")


def log(message: str, display: bool = False) -> None:
    """
    Print and save the log in the log file.
    """
    message = utils.printable(message)
    with lock:
        if display:
            print(message)
        if _log_file is not None:
            try:
                _log_file.write(message + "\n")
            except OSError as e:
                log_syslog(f"There was a problem writing the logs: {e}")


def log_syslog(message: str) -> None:
    """
    Write a message in syslog.
    """
    message = utils.printable(message)
    syslog.syslog("pyHIDS - " + message)


def log_mail(mfrom: str, mto: list[str], message: str) -> None:
    """
    Send the warning via mail
    """
    email = MIMEText(message, "plain", "utf-8")
    email["From"] = mfrom
    email["To"] = ", ".join(mto)
    email["Subject"] = "pyHIDS : Alert"

    try:
        with smtplib.SMTP(config.SMTP_SERVER, timeout=30) as server:
            server.ehlo()
            if server.has_extn("starttls"):
                server.starttls()
                server.ehlo()
            if config.USERNAME:
                server.login(config.USERNAME, config.PASSWORD)
            server.send_message(email)
    except (OSError, smtplib.SMTPException) as e:
        log_syslog(f"Unable to send the email: {e}")
        print(f"Unable to send the email: {e}", file=sys.stderr)


def log_irker(target: str, message: str) -> None:
    data = {"to": target, "privmsg": message}
    with irker_lock:
        try:
            with socket.create_connection(
                (config.IRKER_HOST, config.IRKER_PORT), timeout=10
            ) as s:
                s.sendall(json.dumps(data).encode("utf-8"))
        except OSError as e:
            sys.stderr.write(f"irkerd: write to server failed: {e!r}\n")


def load_verified_base() -> storage.Database:
    """Load the database after checking its signature.

    The bytes which are verified are the very same bytes which are
    deserialized, so the database can not be swapped in between.
    """
    print("Verifying the integrity of the base of hashes…")
    serialized_database = utils.read_bytes(config.DATABASE)
    if not verify_signature(serialized_database):
        log_syslog("Integrity check of the base of hashes failed.")
        sys.exit("Integrity check of the base of hashes failed.")
    print("Database integrity verified.")
    return utils.load_base(serialized_database)


def verify_signature(serialized_database: bytes) -> bool:
    """Check the signature of the serialized database with the public key."""
    public_key = storage.parse_public_key(utils.read_bytes(config.PUBLIC_KEY))
    signature = utils.read_bytes(config.DATABASE_SIG)
    try:
        rsa.verify(serialized_database, signature, public_key)
    except rsa.VerificationError:
        return False
    return True


def main(check_signature: bool = False, verbose: bool = False) -> int:
    """Check the integrity of the files and commands of the database.

    Returns 0 if everything is fine, 1 if warnings or errors were raised.
    """
    global _log_file

    # dictionary containing filenames and their hash value.
    base = load_verified_base() if check_signature else utils.load_base()

    print("Verifying the integrity of the files…")
    try:
        _log_file = open(config.LOGS, "a")
    except OSError as e:
        log_syslog(f"There was a problem opening the logs: {e}")
        sys.exit(f"There was a problem opening the logs: {e}")

    try:
        log(f"{now()} HIDS starting.")

        if not base["sha256"]:
            log(
                f"{now()} [notice] the database has no SHA-256 values: the files "
                "are only compared with SHA-1. Regenerate the database with "
                "'pyhids gen-base'.",
                True,
            )
        if not base["metadata"]:
            log(
                f"{now()} [notice] the database has no metadata: permissions and "
                "owners are not checked. Regenerate the database with "
                "'pyhids gen-base'.",
                True,
            )

        with ThreadPoolExecutor() as executor:
            # Look for new files in the monitored folders
            futures = [executor.submit(check_new_files, base)]
            # Check the integrity of monitored files
            for file, expected_hash in base["files"].items():
                futures.append(
                    executor.submit(
                        compare_file_hash,
                        file,
                        expected_hash,
                        base["sha256"].get(file),
                        base["metadata"].get(file),
                        verbose,
                    )
                )
            # Check the symbolic links found by the rules (metadata only)
            for link, expected_metadata in base["metadata"].items():
                if link not in base["files"]:
                    futures.append(
                        executor.submit(
                            compare_file_hash,
                            link,
                            None,
                            None,
                            expected_metadata,
                            verbose,
                        )
                    )
            # Check the integrity of commands output
            for command, expected_hash in base["commands"].items():
                futures.append(
                    executor.submit(
                        compare_command_hash,
                        command,
                        expected_hash,
                        base["commands_algorithm"],
                        verbose,
                    )
                )

        # an unexpected exception in a check must not go unnoticed
        for future in futures:
            if (exc := future.exception()) is not None:
                error(f"{now()} [error] unexpected error during a check: {exc!r}")

        local_time = now()
        log(f"{local_time} Error(s) : {counters['error']}", True)
        log(f"{local_time} Warning(s) : {counters['warning']}", True)
        log(f"{local_time} HIDS finished.", True)
    finally:
        _log_file.close()
        _log_file = None

    if config.MAIL_ENABLED and config.MAIL_TO:
        footer = "\n\nHave a nice day !\n\n\nThis mail was sent to :\n" + "\n".join(
            config.MAIL_TO
        )
        if report:
            # reporting alert via mail
            log_mail(config.MAIL_FROM, config.MAIL_TO, "\n".join(report) + footer)
        message = "A system check successfully terminated at " + local_time + "."
        log_mail(config.MAIL_FROM, config.MAIL_TO, message + footer)

    return 1 if counters["warning"] or counters["error"] else 0


if __name__ == "__main__":
    # Point of entry in execution mode
    sys.exit(main())
