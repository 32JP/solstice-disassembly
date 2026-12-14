#!/usr/bin/env python3
"""Assemble the Solstice disassembly into a ROM on any OS (Windows, Linux, macOS).

usage: python _misc/tools/assemble.py [--dir <disassembly>] [--out <file.nes>] [--check] [--size 128|256]

Does what assemble.bat does (preparations.lua, ca65, ld65, header.bin + PRG) in a temporary copy, so nothing is
left in the disassembly folder, then writes the ROM and prints its SHA-1. With --check, the ROM must be the
original game (exit code 1 otherwise; the ROM is still written).

The ROM size comes from EXPANDED_ROM in bank_val.inc (0 = 128 KB, the default output _solstice.nes; 1 = 256 KB,
_solstice_256k.nes). --size builds the other size without editing bank_val.inc. --check needs the 128 KB build.

Tools: ca65, ld65 and lua53 next to the disassembly (the Windows .exe files in this repository), else ca65 / ld65
and lua5.3 (or lua) on PATH: `apt install cc65 lua5.3` or `brew install cc65 lua`.
"""
import argparse
import hashlib
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ in the repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rename_labels import assemble, is_expanded, read, set_expanded  # noqa: E402

ORIGINAL_SHA1 = '992DA7FAC9248204CDDCDF2E37412007359603BA'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
    ap.add_argument('--out')
    ap.add_argument('--check', action='store_true', help='fail unless the ROM is byte-identical to the original game')
    ap.add_argument('--size', type=int, choices=(128, 256), help='ROM size in KB (default: EXPANDED_ROM in bank_val.inc)')
    a = ap.parse_args()
    bank_val = read(os.path.join(a.dir, 'bank_val.inc'))
    expanded = is_expanded(bank_val) if a.size is None else a.size == 256
    if a.check and expanded:
        sys.exit('--check compares with the original 128 KB game: use --size 128 (or EXPANDED_ROM = 0)')
    out = a.out or os.path.join(a.dir, '_solstice_256k.nes' if expanded else '_solstice.nes')

    texts = {} if expanded == is_expanded(bank_val) else {'bank_val.inc': set_expanded(bank_val, expanded)}
    rom = assemble(a.dir, texts)
    with open(out, 'wb') as f:
        f.write(rom)
    sha1 = hashlib.sha1(rom).hexdigest().upper()
    same = sha1 == ORIGINAL_SHA1
    print(f'wrote {out}: {len(rom)} bytes, SHA-1 {sha1} ({"the original ROM" if same else "differs from the original"})')
    if a.check and not same:
        sys.exit(1)


if __name__ == '__main__':
    main()
