"""Saves the keys of a bucket on this computer, once the bucket has taken them, and forgets them again."""
import getpass
import sys

from ..shared.bucket import Bucket, Failed
from ..shared.destinations import destinations
from ..shared.docs import read
from ..shared.files import repo
from ..shared.keys import SAVED, Keys, NoKeys, in_environment, names_of, save


def the_bucket(where):
    those = {d.id: d for d in destinations(read(repo())) if d.bucket}
    if where in those:
        return those[where]
    sys.exit(f"There's no bucket {where} in `destinations`, in .assetcraft/project.md" +
             (f". There is: {', '.join(those)}." if those else ", or it isn't right. `assetcraft validate` says what's wrong."))


def login(a):
    dest = the_bucket(a.where)
    if not sys.stdin.isatty():  # an agent's would end up in its conversation, and a script has the environment
        sys.exit(f"Only the user can do this, in a terminal of their own: assetcraft login {dest.id}\n"
                 f"Where there's no terminal, such as in CI, set {' and '.join(names_of(dest.id)[:2])}.")
    print(f"The keys of the bucket {dest.bucket}. They only need to read and write files in it, and what you type isn't shown.")
    id, secret = (getpass.getpass(f"{what}: ").strip() for what in ("Access key ID", "Secret access key"))
    if not id or not secret:
        sys.exit("Both are needed. Nothing was saved.")
    keys = Keys(id, secret)
    try:
        sure = Bucket(dest, keys).takes_keys()
        save(dest, keys)
    except (Failed, NoKeys) as e:
        sys.exit(f"{e}. Nothing was saved.")
    print(f"saved on this computer, in {SAVED}, for every project that uses this bucket" if sure else
          f"saved in {SAVED}. The bucket doesn't say whether they're right, as with keys that may not list its files: the next `assetcraft export` shows it")
    said_first(dest)


def logout(a):
    dest = the_bucket(a.where)
    try:
        had = save(dest, None)
    except NoKeys as e:
        sys.exit(f"{e}.")
    print(f"the keys of {dest.bucket} are gone from this computer, for every project" if had else f"No keys of {dest.bucket} are saved here.")
    said_first(dest)


def said_first(dest):
    """What's in the environment goes first, whatever is saved."""
    try:
        there = in_environment(dest.id)
    except NoKeys:
        there = True
    if there:
        print(f"note: {names_of(dest.id)[0]} is set here, and what's in the environment goes first")
