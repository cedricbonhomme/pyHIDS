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

import conf
from pyhids import storage, utils
from pyhids.genBase import sign


def _migrate_keys() -> tuple[rsa.PublicKey | None, rsa.PrivateKey | None]:
    public_key = private_key = None
    if os.path.exists(conf.PUBLIC_KEY):
        data = utils.read_bytes(conf.PUBLIC_KEY)
        public_key = storage.parse_public_key(data)
        if storage.is_legacy(data):
            storage.write_file_atomic(
                conf.PUBLIC_KEY, storage.dump_public_key(public_key)
            )
            print(f"Public key converted: {conf.PUBLIC_KEY}")
    if os.path.exists(conf.PRIVATE_KEY):
        data = utils.read_bytes(conf.PRIVATE_KEY)
        private_key = storage.parse_private_key(data)
        if storage.is_legacy(data):
            storage.write_file_atomic(
                conf.PRIVATE_KEY, storage.dump_private_key(private_key), mode=0o600
            )
            print(f"Private key converted: {conf.PRIVATE_KEY}")
    return public_key, private_key


def main() -> int:
    storage.warn_legacy = False
    data = utils.read_bytes(conf.DATABASE)
    database_is_legacy = storage.is_legacy(data)
    signed = os.path.exists(conf.DATABASE_SIG)

    # Check the signature of the legacy database before touching anything.
    if database_is_legacy and signed:
        if not os.path.exists(conf.PUBLIC_KEY):
            sys.exit(
                f"The database is signed but the public key {conf.PUBLIC_KEY} "
                "is missing: unable to verify it before the migration."
            )
        public_key = storage.parse_public_key(utils.read_bytes(conf.PUBLIC_KEY))
        try:
            rsa.verify(data, utils.read_bytes(conf.DATABASE_SIG), public_key)
        except rsa.VerificationError:
            sys.exit("Integrity check of the base of hashes failed: migration aborted.")
        print("Database integrity verified.")

    _public_key, private_key = _migrate_keys()

    if not database_is_legacy:
        print("The database is already in the new format.")
        return 0

    serialized_database = storage.dump_database(utils.load_base(data))
    storage.write_file_atomic(conf.DATABASE, serialized_database)
    print(f"Database converted: {conf.DATABASE}")

    if signed:
        if private_key is None:
            os.unlink(conf.DATABASE_SIG)
            print(
                f"Warning: the private key {conf.PRIVATE_KEY} is missing, the old "
                "signature has been removed. Sign the database again.",
                file=sys.stderr,
            )
            return 1
        sign(serialized_database)
    return 0


if __name__ == "__main__":
    sys.exit(main())
