import argparse
import os
import sys

from pyhids import get_version

# The sub-command modules are imported lazily (see below) because they load
# the configuration file at import time. This way "--version", "--config" and
# "--help" work even when no configuration file is available.


def main():
    parser = argparse.ArgumentParser(prog="pyhids")
    subparsers = parser.add_subparsers(
        help="sub-command help", dest="command", required=False
    )

    parser.add_argument(
        "--version",
        action="store_true",
        help="Display the version of pyHIDS.",
    )

    parser.add_argument(
        "--config",
        action="store_true",
        help="Display the path of the configuration file.",
    )

    # Subparser: gen-keys
    parser_gen_keys = subparsers.add_parser(
        "gen-keys",
        help="Generates Ed25519 keys in order to sign and verify the database "
        "of hashes.",
    )
    # Deprecated: RSA keys are no longer generated. Kept so that existing
    # scripts still work.
    parser_gen_keys.add_argument(
        "-s", "--size", dest="nb_bits", type=int, help=argparse.SUPPRESS
    )

    # Subparser: gen-base
    parser_gen_base = subparsers.add_parser(
        "gen-base", help="Generates the database of files to monitor."
    )
    parser_gen_base.add_argument(
        "--sign",
        action="store_true",
        help="Specify if the database must be signed.",
    )

    # Subparser: migrate
    subparsers.add_parser(
        "migrate",
        help="Converts the database and the keys from the legacy pickle format "
        "(pyHIDS <= 0.9.6) to JSON and PEM.",
    )

    # Subparser: run
    parser_run = subparsers.add_parser(
        "run", help="Executes pyHIDS in order to verify the integrity of the files."
    )
    parser_run.add_argument(
        "--check-signature",
        action="store_true",
        help="Specify if the signature of the database must be checked.",
    )
    parser_run.add_argument(
        "--verbose",
        action="store_true",
        help="Specify if the output must be verbose.",
    )

    # Subparser: hashlookup
    subparsers.add_parser(
        "hashlookup", help="Uses Hashlookup in order to verify the hashes of the files."
    )

    # Subparser: pandora
    subparsers.add_parser(
        "pandora", help="Uses Pandora in order to verify the hashes of the files."
    )

    # Subparser: MISP
    parser_misp = subparsers.add_parser(
        "misp", help="Uses MISP in order to verify the hashes of the files."
    )
    parser_misp.add_argument(
        "--pythonify",
        action="store_true",
        help="Returns a list of PyMISP Objects instead of the plain json output.",
    )
    parser_misp.add_argument(
        "--return-format",
        choices=[
            "openioc",
            "json",
            "xml",
            "suricata",
            "snort",
            "text",
            "rpz",
            "csv",
            "cache",
            "stix-xml",
            "stix",
            "stix2",
            "yara",
            "yara-json",
            "attack",
            "attack-sightings",
            "context",
            "context-markdown",
        ],
        default="json",
        help="Set the return format of the search.",
    )

    # Subparser: Yara
    subparsers.add_parser("yara", help="Uses Yara in order to verify the files.")

    # Subparser: Export
    parser_export = subparsers.add_parser("export", help="Provide export functions.")
    parser_export.add_argument(
        "--bloom-filter",
        action="store_true",
        help="Export the database in a Bloom filter.",
    )
    parser_export.add_argument(
        "--cuckoo-filter",
        action="store_true",
        help="Export the database in a Cuckoo filter.",
    )

    arguments = parser.parse_args()

    if arguments.version:
        print(get_version())
        return 0
    elif arguments.config:
        config_path = os.environ.get("PYHIDS_CONFIG")
        if config_path is None:
            print("No config file or 'PYHIDS_CONFIG' environment variable not set.")
            return 1
        print(config_path)
        return 0

    if arguments.command == "gen-keys":
        from pyhids.genKeys import main as genKeys

        if arguments.nb_bits is not None:
            print(
                "Warning: --size is deprecated and ignored (Ed25519 keys have a "
                "fixed size).",
                file=sys.stderr,
            )
        genKeys()
    elif arguments.command == "gen-base":
        from pyhids.genBase import main as genBase

        genBase(arguments.sign)
    elif arguments.command == "migrate":
        from pyhids.migrate import main as migrate

        return migrate()
    elif arguments.command == "run":
        from pyhids.pyHIDS import main as run

        return run(arguments.check_signature, arguments.verbose)
    elif arguments.command == "hashlookup":
        from pyhids.hashlookup import main as hashlookup

        hashlookup()
    elif arguments.command == "pandora":
        from pyhids.pandora import main as pandora

        pandora()
    elif arguments.command == "misp":
        from pyhids.misp import main as misp

        misp(return_format=arguments.return_format, pythonify=arguments.pythonify)
    elif arguments.command == "yara":
        from pyhids.yara_ext import main as yara

        yara()
    elif arguments.command == "export":
        from pyhids import utils

        if not (arguments.bloom_filter or arguments.cuckoo_filter):
            parser_export.error("specify --bloom-filter and/or --cuckoo-filter.")
        if arguments.bloom_filter:
            utils.bloom_export()
        if arguments.cuckoo_filter:
            utils.cuckoo_export()
    else:
        parser.print_help()
        return 1
    return 0


if __name__ == "__main__":
    # Point of entry in execution mode
    sys.exit(main())
