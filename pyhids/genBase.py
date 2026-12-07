#! /usr/bin/env python

import os
import pickle
import re
import subprocess

import rsa

import conf
from pyhids import utils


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
    database: dict[str, dict] = {"files": {}, "commands": {}}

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

    with open(conf.DATABASE, "wb") as serialized_database:
        pickle.dump(database, serialized_database)

    print(len(database["files"]), "files in the database.")
    print(len(database["commands"]), "commands in the database.")

    if sign_database:
        print(f"Signing the database in {conf.DATABASE_SIG}")
        # Loads the private key
        with open(conf.PRIVATE_KEY, "rb") as private_key_dump:
            private_key = pickle.load(private_key_dump)

        # Sign the database of hash
        with open(conf.DATABASE, "rb") as msgfile:
            signature = rsa.sign(msgfile.read(), private_key, "SHA-256")

        # Writes the signature in a file.
        with open(conf.DATABASE_SIG, "wb") as signature_file:
            signature_file.write(signature)


if __name__ == "__main__":
    main()
