#! /usr/bin/env python

from pyhids import config, storage


def main() -> None:
    print("Generating Ed25519 keys…")
    private_key = storage.generate_private_key()

    print("Dumping Keys")
    storage.write_file_atomic(
        config.PUBLIC_KEY, storage.dump_public_key(private_key.public_key())
    )
    # The private key must only be readable by its owner.
    storage.write_file_atomic(
        config.PRIVATE_KEY, storage.dump_private_key(private_key), mode=0o600
    )

    print("Done.")


if __name__ == "__main__":
    main()
