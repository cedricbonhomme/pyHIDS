#! /usr/bin/env python

import os
import re
import subprocess

import rsa

import conf
from pyhids import storage, utils


def search_files(motif: str, root_path: str) -> list[str]:
    """
    Return a list of files.

    Search for file names containing 'motif' that
    aren't symbolic links.
    """
    regex = re.compile(motif)
    result = []
    for path, _dirs, files in os.walk(root_path):
        for f in files:
            full_path = os.path.join(path, f)
            if regex.search(f) and not os.path.islink(full_path):
                result.append(full_path)
    return result


def main(sign_database: bool = False):
    database: storage.Database = {"files": {}, "commands": {}}

    # load the specific files to scan (copy: the configuration must not be modified)
    list_of_files = list(conf.SPECIFIC_FILES_TO_SCAN)

    # adding the folders with rules to scan :
    for pattern, folder in conf.FOLDER_RULES:
        list_of_files.extend(search_files(pattern, folder))

    print("Generating database…")
    # Compute the hash values of each files
    for a_file in dict.fromkeys(list_of_files):  # removes duplicates, keeps order
        try:
            database["files"][a_file] = utils.hash_file(a_file)
        except OSError as e:
            print(a_file, ":", e)

    # Compute the hash values of each commands
    for command in conf.COMMANDS:
        try:
            database["commands"][command] = utils.hash_command_output(command)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(" ".join(command), ":", e)

    serialized_database = storage.dump_database(database)
    storage.write_file_atomic(conf.DATABASE, serialized_database)

    print(len(database["files"]), "files in the database.")
    print(len(database["commands"]), "commands in the database.")

    if sign_database:
        sign(serialized_database)


def sign(serialized_database: bytes) -> None:
    """Sign the serialized database with the private key."""
    print(f"Signing the database in {conf.DATABASE_SIG}")
    private_key = storage.parse_private_key(utils.read_bytes(conf.PRIVATE_KEY))
    signature = rsa.sign(serialized_database, private_key, "SHA-256")
    storage.write_file_atomic(conf.DATABASE_SIG, signature)


if __name__ == "__main__":
    main()
