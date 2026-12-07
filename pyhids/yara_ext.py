#! /usr/bin/env python

"""Uses Yara in order to verify the files."""

import glob
import os
import pprint
import sys

import yara  # type: ignore

from pyhids import config, utils


def main():
    pp = pprint.PrettyPrinter(indent=4)
    rule_files = sorted(
        glob.glob(os.path.join(config.YARA_RULES, "*.yar"))
        + glob.glob(os.path.join(config.YARA_RULES, "*.yara"))
    )
    if not rule_files:
        sys.exit(f"No YARA rules (*.yar, *.yara) found in {config.YARA_RULES}")
    try:
        # the namespace of each rule is the name of its file
        rules = yara.compile(filepaths={os.path.basename(f): f for f in rule_files})
    except yara.Error as e:
        sys.exit(f"Problem when compiling the YARA rules: {e}")
    result = {}
    base = utils.load_base()
    for path, _sha1 in list(base["files"].items()):
        try:
            matches = rules.match(path, timeout=60)
        except yara.Error as e:
            print(f"{path}: {e}", file=sys.stderr)
            continue
        if matches:
            result[path] = matches
    if result:
        pp.pprint(result)


if __name__ == "__main__":
    main()
