#! /usr/bin/env python

"""Convert the database and the RSA keys from the legacy pickle format
(pyHIDS <= 0.9.6) to JSON and PEM.

The hashes are kept as they are: the database is NOT regenerated, so the
reference state of the system is preserved. If the database is signed, its
signature is checked before the conversion and the new database is signed
again, so that a tampered database can not be laundered by the migration.
"""

import os
import sys

import rsa

from pyhids import config, storage, utils
from pyhids.genBase import sign


def _migrate_keys() -> tuple[rsa.PublicKey | None, rsa.PrivateKey | None]:
    public_key = private_key = None
    if os.path.exists(config.PUBLIC_KEY):
        data = utils.read_bytes(config.PUBLIC_KEY)
        public_key = storage.parse_public_key(data)
        if storage.is_legacy(data):
            storage.write_file_atomic(
                config.PUBLIC_KEY, storage.dump_public_key(public_key)
            )
            print(f"Public key converted: {config.PUBLIC_KEY}")
    if os.path.exists(config.PRIVATE_KEY):
        data = utils.read_bytes(config.PRIVATE_KEY)
        private_key = storage.parse_private_key(data)
        if storage.is_legacy(data):
            storage.write_file_atomic(
                config.PRIVATE_KEY, storage.dump_private_key(private_key), mode=0o600
            )
            print(f"Private key converted: {config.PRIVATE_KEY}")
    return public_key, private_key


def main() -> int:
    storage.warn_legacy = False
    data = utils.read_bytes(config.DATABASE)
    database_is_legacy = storage.is_legacy(data)
    signed = os.path.exists(config.DATABASE_SIG)

    # Check the signature of the legacy database before touching anything.
    if database_is_legacy and signed:
        if not os.path.exists(config.PUBLIC_KEY):
            sys.exit(
                f"The database is signed but the public key {config.PUBLIC_KEY} "
                "is missing: unable to verify it before the migration."
            )
        public_key = storage.parse_public_key(utils.read_bytes(config.PUBLIC_KEY))
        try:
            rsa.verify(data, utils.read_bytes(config.DATABASE_SIG), public_key)
        except rsa.VerificationError:
            sys.exit("Integrity check of the base of hashes failed: migration aborted.")
        print("Database integrity verified.")

    _public_key, private_key = _migrate_keys()

    if not database_is_legacy:
        print("The database is already in the new format.")
        return 0

    serialized_database = storage.dump_database(utils.load_base(data))
    storage.write_file_atomic(config.DATABASE, serialized_database)
    print(f"Database converted: {config.DATABASE}")

    if signed:
        if private_key is None:
            os.unlink(config.DATABASE_SIG)
            print(
                f"Warning: the private key {config.PRIVATE_KEY} is missing, the old "
                "signature has been removed. Sign the database again.",
                file=sys.stderr,
            )
            return 1
        sign(serialized_database)
    return 0


if __name__ == "__main__":
    sys.exit(main())
