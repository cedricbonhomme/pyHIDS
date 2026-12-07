import hashlib
import os
import pickle
import re
import stat
import subprocess
import sys
from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

from cuckoo.filter import CuckooFilter  # type: ignore
from flor import BloomFilter  # type: ignore

from pyhids import config, storage

# Maximum time (in seconds) a monitored command is allowed to run.
COMMAND_TIMEOUT = 60


@contextmanager
def opened_w_error(filename: str, mode: str = "r"):
    try:
        f = open(filename, mode)
    except OSError as err:
        yield None, err
    else:
        try:
            yield f, None
        finally:
            f.close()


def printable(text: str) -> str:
    """Escape the non-printable characters (newlines, escape sequences,
    undecodable bytes in file names...) so that a crafted file name can
    neither forge log lines nor break the writing of the logs."""
    if text.isprintable():
        return text
    return "".join(
        c if c.isprintable() else c.encode("unicode_escape").decode("ascii")
        for c in text
    )


def search_files(
    motif: str,
    root_path: str,
    on_error: Callable[[OSError], None] | None = None,
) -> tuple[list[str], list[str]]:
    """
    Search for names containing 'motif' in a folder (recursively).

    Return two lists: the regular files and the symbolic links (to files or
    to folders; symbolic links to folders are not followed). Folders which
    can not be read are passed to on_error.
    """
    regex = re.compile(motif)
    files: list[str] = []
    links: list[str] = []
    for path, dirs, names in os.walk(root_path, onerror=on_error):
        for name in names + [d for d in dirs if os.path.islink(os.path.join(path, d))]:
            if not regex.search(name):
                continue
            full_path = os.path.join(path, name)
            (links if os.path.islink(full_path) else files).append(full_path)
    return files, links


def file_metadata(path: str) -> dict[str, Any]:
    """Return the metadata of a file (without following symbolic links):
    its type and permissions (including setuid/setgid/sticky bits), its owner
    and group, and the target if it is a symbolic link.

    Raises OSError if the file does not exist.
    """
    st = os.lstat(path)
    metadata: dict[str, Any] = {"mode": st.st_mode, "uid": st.st_uid, "gid": st.st_gid}
    if stat.S_ISLNK(st.st_mode):
        metadata["link"] = os.readlink(path)
    return metadata


def describe_metadata_changes(
    expected: dict[str, Any], current: dict[str, Any]
) -> list[str]:
    """Return a human readable list of the differences between two metadata."""
    changes = []
    if expected.get("mode") != current.get("mode"):
        old = stat.filemode(expected["mode"]) if "mode" in expected else "?"
        changes.append(f"mode {old} -> {stat.filemode(current['mode'])}")
    for key in ("uid", "gid"):
        if expected.get(key) != current.get(key):
            changes.append(f"{key} {expected.get(key)} -> {current.get(key)}")
    if expected.get("link") != current.get("link"):
        changes.append(f"link {expected.get('link')} -> {current.get('link')}")
    return changes


def hash_file(path: str) -> tuple[str, str]:
    """Return the SHA-1 and SHA-256 hex digests of a file, read once, in chunks.

    Raises OSError if the file can not be read.
    """
    sha1, sha256 = hashlib.sha1(), hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            sha1.update(chunk)
            sha256.update(chunk)
    return sha1.hexdigest(), sha256.hexdigest()


def hash_command_output(command: tuple[str, ...], algorithm: str = "sha256") -> str:
    """Run a command (without a shell) and return the hex digest
    of its combined stdout/stderr output.

    Raises OSError if the command can not be executed and
    subprocess.TimeoutExpired if it takes too long.
    """
    proc = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=COMMAND_TIMEOUT,
        check=False,
    )
    return hashlib.new(algorithm, proc.stdout).hexdigest()


def read_bytes(path: str) -> bytes:
    """Read a whole file, exit with a message if it can not be read."""
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        sys.exit(str(e))


def load_public_key() -> storage.PublicKey:
    try:
        return storage.parse_public_key(read_bytes(config.PUBLIC_KEY))
    except ValueError as e:
        sys.exit(f"Unable to load the public key {config.PUBLIC_KEY}: {e}")


def load_private_key() -> storage.PrivateKey:
    try:
        return storage.parse_private_key(read_bytes(config.PRIVATE_KEY))
    except ValueError as e:
        sys.exit(f"Unable to load the private key {config.PRIVATE_KEY}: {e}")


def load_base(data: bytes | None = None) -> storage.Database:
    """Load the database (from the disk, or from the given bytes).

    Return a dictionary which contains filenames and their hash value.
    """
    if data is None:
        data = read_bytes(config.DATABASE)
    try:
        return storage.parse_database(data)
    except (ValueError, KeyError, TypeError) as e:
        sys.exit(f"Unable to load the database {config.DATABASE}: {e}")


def bloom_export():
    """Generates a Bloom filter with all the data from the database
    of pyHIDS. The result is written on the disk and returned as a
    BloomFilter object.
    """
    base = load_base()
    bf = BloomFilter(n=config.BLOOM_CAPACITY, p=config.BLOOM_FALSE_POSITIVE_PROBABILITY)
    for sha1 in base["files"].values():
        bf.add(sha1.upper().encode("utf-8"))
    export_location = os.path.join(config.BLOOM_LOCATION, "bloomfilter.bf")
    with opened_w_error(export_location, "wb") as (f, err):
        if err:
            sys.exit(str(err))
        bf.write(f)
    print(f"Bloom filter generated and stored: {export_location}")
    return bf


def cuckoo_export():
    """Generates a Cuckoo filter with all the data from the database
    of pyHIDS. The result is written on the disk and returned as a
    CuckooFilter object.
    """
    base = load_base()
    cuckoo = CuckooFilter(
        capacity=config.CUCKOO_CAPACITY, error_rate=config.CUCKOO_ERROR_RATE
    )
    for sha1 in base["files"].values():
        cuckoo.insert(sha1.upper().encode("utf-8"))
    export_location = os.path.join(config.CUCKOO_LOCATION, "cuckoofilter.cf")
    with opened_w_error(export_location, "wb") as (f, err):
        if err:
            sys.exit(str(err))
        pickle.dump(cuckoo, f)
    print(f"Cuckoo filter generated and stored: {export_location}")
    return cuckoo
