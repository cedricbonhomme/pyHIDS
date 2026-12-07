#! /usr/bin/env python

import os
import pickle

import rsa

import conf


def main(nb_bits: int = 2048):
    print("Generating", nb_bits, "bits RSA keys…")
    pub, priv = rsa.newkeys(nb_bits)

    print("Dumping Keys")
    with open(conf.PUBLIC_KEY, "wb") as public_key:
        pickle.dump(pub, public_key)

    # The private key must only be readable by its owner.
    fd = os.open(conf.PRIVATE_KEY, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as private_key:
        os.fchmod(private_key.fileno(), 0o600)  # if the file already existed
        pickle.dump(priv, private_key)

    print("Done.")


if __name__ == "__main__":
    main()
