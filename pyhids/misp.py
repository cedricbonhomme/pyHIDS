#! /usr/bin/env python

"""Query a MISP server in order to verify the hashes of the files."""

import logging
import sys

from pymisp import PyMISP

from pyhids import config, utils

logging.getLogger("pymisp").setLevel(logging.CRITICAL)


def main(return_format: str = "json", pythonify: bool = False) -> None:
    try:
        misp = PyMISP(config.MISP_URL, config.MISP_KEY, config.MISP_VERIFY_CERT)
    except Exception as e:
        sys.exit(f"Unable to instantiate PyMISP object:\n{e}")

    base = utils.load_base()
    values: dict[str, str | int] = {
        f"value{i}": sha1 for i, sha1 in enumerate(base["files"].values(), start=1)
    }

    result = misp.search(
        controller="attributes",
        value=values,
        pythonify=pythonify,
        return_format=return_format,
    )

    if result:
        print(result)


if __name__ == "__main__":
    main()
