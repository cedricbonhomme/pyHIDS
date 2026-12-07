#! /usr/bin/env python

import rsa

import conf
from pyhids import storage


def main(nb_bits: int = 2048):
    print("Generating", nb_bits, "bits RSA keys…")
    pub, priv = rsa.newkeys(nb_bits)

    print("Dumping Keys")
    storage.write_file_atomic(conf.PUBLIC_KEY, storage.dump_public_key(pub))
    # The private key must only be readable by its owner.
    storage.write_file_atomic(
        conf.PRIVATE_KEY, storage.dump_private_key(priv), mode=0o600
    )

    print("Done.")


if __name__ == "__main__":
    main()
