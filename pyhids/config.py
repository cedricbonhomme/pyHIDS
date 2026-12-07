"""This module is responsible for loading the configuration variables.

The configuration file is read when this module is imported: import it only
from the sub-commands (see pyhids.cli), not at the top of the package.
"""

import configparser
import os
import shlex

# load the configuration
_parser = configparser.ConfigParser()
CONFIG_FILE = os.path.abspath(
    os.path.expanduser(os.environ.get("PYHIDS_CONFIG", "./conf.cfg"))
)
try:
    with open(CONFIG_FILE) as f:
        _parser.read_file(f)
except OSError as exc:
    raise SystemExit(f"Unable to read the configuration file {CONFIG_FILE!r}: {exc}")

# Relative paths of the configuration are relative to the folder of the
# configuration file (not to the current folder, which depends on how pyHIDS
# is launched: shell, cron...).
BASE_PATH = os.path.dirname(CONFIG_FILE)


def resolve_path(path: str) -> str:
    """Return the absolute path ("~" expanded, relative to BASE_PATH).
    Absolute paths are returned unchanged."""
    return os.path.join(BASE_PATH, os.path.expanduser(path))


PATH = resolve_path(_parser.get("main", "path") or "var")
os.makedirs(PATH, exist_ok=True)

IRC_ENABLED = _parser.getboolean("irc", "enabled")
IRC_CHANNEL = _parser.get("irc", "channel")
IRKER_HOST = _parser.get("irc", "host")
IRKER_PORT = _parser.getint("irc", "port")

MAIL_ENABLED = _parser.getboolean("email", "enabled")
MAIL_FROM = _parser.get("email", "mail_from")
# one or several recipients, separated by commas
MAIL_TO = [
    address.strip()
    for address in _parser.get("email", "mail_to").split(",")
    if address.strip()
]
SMTP_SERVER = _parser.get("email", "smtp")
USERNAME = _parser.get("email", "username")
PASSWORD = _parser.get("email", "password")

HASHLOOKUP_URL = _parser.get("hashlookup", "root_url")

PANDORA_URL = _parser.get("pandora", "root_url")
PANDORA_USERNAME = _parser.get("pandora", "username")
PANDORA_PASSWORD = _parser.get("pandora", "password")

MISP_URL = _parser.get("misp", "root_url")
MISP_KEY = _parser.get("misp", "key")
MISP_VERIFY_CERT = _parser.getboolean("misp", "verify_cert", fallback=True)

YARA_RULES = resolve_path(_parser.get("yara", "rules"))
os.makedirs(YARA_RULES, exist_ok=True)

BLOOM_LOCATION = resolve_path(_parser.get("bloom", "location"))
BLOOM_CAPACITY = _parser.getint("bloom", "capacity")
BLOOM_FALSE_POSITIVE_PROBABILITY = _parser.getfloat(
    "bloom", "false_positive_probability"
)
os.makedirs(BLOOM_LOCATION, exist_ok=True)

CUCKOO_LOCATION = resolve_path(_parser.get("cuckoo", "location"))
CUCKOO_CAPACITY = _parser.getint("cuckoo", "capacity")
CUCKOO_ERROR_RATE = _parser.getfloat("cuckoo", "error_rate")
os.makedirs(CUCKOO_LOCATION, exist_ok=True)

# address of the log file :
LOGS = os.path.join(PATH, "log")
# address of the database of hash values :
DATABASE = os.path.join(PATH, "database")
# address of the signature of the database:
DATABASE_SIG = os.path.join(PATH, "database.sig")
# path of the private key (to sign the database of hash values) :
PRIVATE_KEY = os.path.join(PATH, "pyhids_rsa")
# path of the public key (to check the integrity of the database) :
PUBLIC_KEY = os.path.join(PATH, "pyhids_rsa.pub")


# specific files to scan :
SPECIFIC_FILES_TO_SCAN: list[str] = [
    resolve_path(current_file) for _, current_file in _parser.items("files")
]

# rules to scan folders: "<regular expression> <folder>"
# The folder is the last element, so the pattern may contain spaces.
FOLDER_RULES: list[tuple[str, str]] = []
for _, rule in _parser.items("rules"):
    pattern, folder = rule.rsplit(maxsplit=1)
    FOLDER_RULES.append((pattern, resolve_path(folder)))

# Output of commands (parsed like a shell would, but never run via a shell):
COMMANDS: list[tuple[str, ...]] = [
    tuple(shlex.split(command)) for _, command in _parser.items("commands")
]
