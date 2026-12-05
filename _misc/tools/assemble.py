#!/usr/bin/env python3
"""Assemble the Solstice disassembly into a ROM on any OS (Windows, Linux, macOS).

usage: python _misc/tools/assemble.py [--dir <disassembly>] [--out <file.nes>] [--check]

Does what assemble.bat does (preparations.lua, ca65, ld65, header.bin + PRG) in a temporary copy, so nothing is
left in the disassembly folder, then writes the ROM (default: _solstice.nes next to the disassembly) and prints its
SHA-1. With --check, the ROM must be the original game (exit code 1 otherwise; the ROM is still written).

Tools: ca65, ld65 and lua53 next to the disassembly (the Windows .exe files in this repository), else ca65 / ld65
and lua5.3 (or lua) on PATH: `apt install cc65 lua5.3` or `brew install cc65 lua`.
"""
import argparse
import hashlib
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ in the repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rename_labels import assemble  # noqa: E402

ORIGINAL_SHA1 = '992DA7FAC9248204CDDCDF2E37412007359603BA'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
    ap.add_argument('--out')
    ap.add_argument('--check', action='store_true', help='fail unless the ROM is byte-identical to the original game')
    a = ap.parse_args()
    out = a.out or os.path.join(a.dir, '_solstice.nes')

    rom = assemble(a.dir, {})
    with open(out, 'wb') as f:
        f.write(rom)
    sha1 = hashlib.sha1(rom).hexdigest().upper()
    same = sha1 == ORIGINAL_SHA1
    print(f'wrote {out}: {len(rom)} bytes, SHA-1 {sha1} ({"the original ROM" if same else "differs from the original"})')
    if a.check and not same:
        sys.exit(1)


if __name__ == '__main__':
    main()
