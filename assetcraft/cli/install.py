"""Puts assetcraft's skills where each agent reads them, keeps them current, and takes them away.

The command is a tool, installed with uv or pipx, and the skills are in it. This copies them into each agent's own folder
in your home directory, so that every project has them, and records what it copied in a lock. pixelfx is a fixed copy of
its own.
"""
import argparse

from ..install import commands


def main():
    p = argparse.ArgumentParser(prog="assetcraft", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(name, fn, what, agents=False, as_json=True):
        sp = sub.add_parser(name, help=what, description=what[0].upper() + what[1:] + ".")
        if agents:
            sp.add_argument("--agent", action="append", default=[], metavar="NAME", help="an agent you use, as `assetcraft agents` lists them; repeat for more")
        if as_json:
            sp.add_argument("--json", action="store_true", help="say what it did as JSON")
        sp.set_defaults(fn=fn)
        return sp

    command("install", commands.install, "copy the skills to the agents used here, or to those named, and get pixelfx; run it again at any time", agents=True)
    sp = command("update", commands.update, "upgrade assetcraft, then copy its skills again to every agent they're installed for")
    sp.add_argument("--skills-only", action="store_true", help="don't upgrade assetcraft: only make the skills match this one")
    command("remove", commands.remove, "take the skills away from the agents named, or from all of them, and keep everything that was made", agents=True)
    command("check", commands.check, "say whether the skills installed match this assetcraft, and exit 1 when they don't")
    command("agents", commands.agents, "list the agents assetcraft knows, and where their skills go")
    sp = command("version", commands.show_version, "print the version, with the commit it's at", as_json=False)
    sp.add_argument("--check", action="store_true", help="compare it with the latest on main: exit 1 when it's older, 2 when it can't tell")
    args = p.parse_args()
    args.fn(args)
