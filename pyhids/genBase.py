#! /usr/bin/env python

import subprocess

import rsa

from pyhids import config, storage, utils


def main(sign_database: bool = False):
    database = storage.new_database()
    # the rules are stored (and signed) with the database, so that "run" can
    # detect new files even if the configuration file has been modified
    database["rules"] = list(config.FOLDER_RULES)

    # load the specific files to scan (copy: the configuration must not be modified)
    list_of_files = list(config.SPECIFIC_FILES_TO_SCAN)

    # adding the folders with rules to scan :
    links = []
    for pattern, folder in config.FOLDER_RULES:
        files, folder_links = utils.search_files(
            pattern, folder, on_error=lambda e: print(e.filename, ":", e)
        )
        list_of_files.extend(files)
        links.extend(folder_links)

    print("Generating database…")
    # Compute the hash values of each files
    for a_file in dict.fromkeys(list_of_files):  # removes duplicates, keeps order
        try:
            metadata = utils.file_metadata(a_file)
            database["files"][a_file], database["sha256"][a_file] = utils.hash_file(
                a_file
            )
            database["metadata"][a_file] = metadata
        except OSError as e:
            print(a_file, ":", e)

    # Symbolic links found by the rules: only their metadata (target)
    for link in dict.fromkeys(links):
        try:
            database["metadata"][link] = utils.file_metadata(link)
        except OSError as e:
            print(link, ":", e)

    # Compute the hash values of each commands
    for command in config.COMMANDS:
        try:
            database["commands"][command] = utils.hash_command_output(command)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(" ".join(command), ":", e)

    serialized_database = storage.dump_database(database)
    storage.write_file_atomic(config.DATABASE, serialized_database)

    print(len(database["files"]), "files in the database.")
    print(
        len(database["metadata"]) - len(database["files"]),
        "symbolic links in the database.",
    )
    print(len(database["commands"]), "commands in the database.")

    if sign_database:
        sign(serialized_database)


def sign(serialized_database: bytes) -> None:
    """Sign the serialized database with the private key."""
    print(f"Signing the database in {config.DATABASE_SIG}")
    private_key = storage.parse_private_key(utils.read_bytes(config.PRIVATE_KEY))
    signature = rsa.sign(serialized_database, private_key, "SHA-256")
    storage.write_file_atomic(config.DATABASE_SIG, signature)


if __name__ == "__main__":
    main()
