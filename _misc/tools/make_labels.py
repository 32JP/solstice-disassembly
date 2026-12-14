#!/usr/bin/env python3
"""Write a Mesen label file (.mlb) for the Solstice disassembly.

usage: python _misc/tools/make_labels.py [--dir <disassembly>] [--out <file.mlb>] [--rom <file.nes>]

Assembles a temporary copy of the disassembly (preparations.lua, ca65 -g, ld65 --dbgfile, as assemble.bat does),
reads every label and RAM name from the ld65 debug file and writes them in Mesen 2's label format:
    NesPrgRom:<PRG offset>:<label>          code and data labels (offset in the PRG ROM, 128 KB or 256 KB)
    NesInternalRam:<address>:<name>[:also ...]   ram_* names below $0800
Mesen 1's importer reads the same file too (Mesen 2 also still reads Mesen 1's P:/R: lines).

Mesen keeps one label per name, and names that look like addresses repeat in every bank (each bank is mapped at
$8000-$FFFF, and the $FE00-$FFF9 block is in all of them), so a name that is defined more than once gets the bank as
a suffix: bra_8F1B_b00, bra_8F1B_b02. Mesen also keeps one label per address: when several RAM names share an
address, the first one in bank_ram.inc is the label and the others go into its comment.

The output defaults to _solstice.mlb next to the disassembly, the name Mesen looks for next to _solstice.nes
(_solstice_256k.mlb with EXPANDED_ROM = 1 in bank_val.inc, for _solstice_256k.nes).
With --rom, the tool first checks that the assembled ROM is byte-identical to that file, so the labels match it.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # no __pycache__ in the repository
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rename_labels import BANK_IDS, build_layout, find_tool, is_expanded, read, with_header  # noqa: E402

BANK_INDEX = {b: i for i, b in enumerate(BANK_IDS)}  # 00, 01, 02, FF (bank 3), then 04-07 in the 256 KB ROM
NAME_OK = re.compile(r'^[@_a-zA-Z][@_a-zA-Z0-9]*$')


def assemble_with_debug(src_dir):
    """Returns (rom bytes, debug file text)."""
    work = tempfile.mkdtemp(prefix='sol_labels_')
    try:
        for e in os.listdir(src_dir):
            p = os.path.join(src_dir, e)
            if os.path.isfile(p) and not e.startswith('copy_') and os.path.splitext(e)[1] in ('.asm', '.inc', '.cfg', '.lua', '.bin') \
                    and e != 'PRG_ROM.bin':
                shutil.copy(p, work)
        if os.path.isdir(os.path.join(src_dir, 'incbin')):
            shutil.copytree(os.path.join(src_dir, 'incbin'), os.path.join(work, 'incbin'))
        lua, ca65, ld65 = (find_tool(src_dir, n) for n in ('lua53', 'ca65', 'ld65'))
        if not (lua and ca65 and ld65):
            sys.exit('lua53/ca65/ld65 not found next to the disassembly or on PATH')
        env = dict(os.environ)
        env.pop('NoDefaultCurrentDirectoryInExePath', None)

        def run(*cmd):
            r = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120, env=env)
            if r.returncode != 0:
                sys.exit(f'{" ".join(os.path.basename(c) for c in cmd)} failed:\n{r.stdout[-2000:]}{r.stderr[-2000:]}')

        run(lua, 'preparations.lua')
        banks, cfg, header = build_layout(is_expanded(read(os.path.join(work, 'bank_val.inc'))))
        for b in banks:
            run(ca65, '-U', '-g', f'copy_bank_{b}.asm')
        run(ld65, '-C', cfg, '-o', 'PRG_ROM.bin', '--dbgfile', 'labels.dbg', *(f'copy_bank_{b}.o' for b in banks))
        with open(os.path.join(work, header), 'rb') as h, open(os.path.join(work, 'PRG_ROM.bin'), 'rb') as p:
            rom = with_header(h.read(), p.read())
        with open(os.path.join(work, 'labels.dbg'), encoding='utf-8', errors='replace') as f:
            return rom, f.read()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def parse_dbg(text):
    """Returns (bank of each scope id, symbols). A scope belongs to a module (copy_bank_XX.o), i.e. to a bank."""
    mods, scopes, syms = {}, {}, []
    for line in text.splitlines():
        kind, _, rest = line.partition('\t')
        if kind not in ('mod', 'scope', 'sym'):
            continue
        fields = {k: v.strip('"') for k, v in re.findall(r'(\w+)=("[^"]*"|[^,]*)', rest)}
        if kind == 'mod':
            m = re.match(r'copy_bank_([0-9A-F]{2})\.o$', fields['name'])
            if m:
                mods[fields['id']] = m.group(1)
        elif kind == 'scope':
            scopes[fields['id']] = fields.get('mod')
        else:
            syms.append(fields)
    return {sid: mods.get(mod) for sid, mod in scopes.items()}, syms


def ram_order(src_dir):
    """Names in bank_ram.inc in file order (the first name at an address becomes the label)."""
    order = {}
    with open(os.path.join(src_dir, 'bank_ram.inc'), encoding='utf-8', errors='replace') as f:
        for line in f:
            m = re.match(r'\s*(ram_\w+)\s*=', line)
            if m and m.group(1) not in order:
                order[m.group(1)] = len(order)
    return order


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
    ap.add_argument('--out')
    ap.add_argument('--rom', help='check that the assembled ROM equals this file first')
    a = ap.parse_args()
    expanded = is_expanded(read(os.path.join(a.dir, 'bank_val.inc')))
    out = a.out or os.path.join(a.dir, '_solstice_256k.mlb' if expanded else '_solstice.mlb')

    rom, dbg = assemble_with_debug(a.dir)
    if a.rom:
        with open(a.rom, 'rb') as f:
            if f.read() != rom:
                sys.exit(f'the disassembly does not assemble to {a.rom}; labels not written')
    bank_of_scope, syms = parse_dbg(dbg)

    # Code and data labels: every bank is 32 KB at $8000-$FFFF, in file order 00, 01, 02, FF (then 04-07) in the PRG ROM.
    prg = []  # (offset, name, bank)
    for s in syms:
        if s.get('type') != 'lab' or 'val' not in s:
            continue
        bank = bank_of_scope.get(s.get('scope'))
        val = int(s['val'], 16)
        if bank is None or not 0x8000 <= val <= 0xFFFF:
            continue
        prg.append((BANK_INDEX[bank] * 0x8000 + val - 0x8000, s['name'], bank))
    prg = sorted(set(prg))
    count = {}
    for _, name, _ in prg:
        count[name] = count.get(name, 0) + 1

    # RAM names: equates below $0800 (the NES's internal RAM).
    order = ram_order(a.dir)
    by_addr = {}
    for s in syms:
        name = s.get('name', '')
        if s.get('type') != 'equ' or not name.startswith('ram_') or 'val' not in s:
            continue
        val = int(s['val'], 16)
        if val < 0x800:
            by_addr.setdefault(val, set()).add(name)

    lines, bad = [], []
    by_offset = {}
    for off, name, bank in prg:
        label = f'{name}_b{bank}' if count[name] > 1 else name
        if not NAME_OK.match(label):
            bad.append(label)
            continue
        by_offset.setdefault(off, []).append(label)
    for off in sorted(by_offset):
        names = by_offset[off]  # several labels at one place (e.g. loc_X: and sub_X:): keep the most descriptive
        names.sort(key=lambda n: (-len(n), n))
        extra = f':also {", ".join(names[1:])}' if len(names) > 1 else ''
        lines.append(f'NesPrgRom:{off:04X}:{names[0]}{extra}')
    for addr in sorted(by_addr):
        names = sorted(by_addr[addr], key=lambda n: (order.get(n, 1 << 30), n))
        extra = f':also {", ".join(names[1:])}' if len(names) > 1 else ''
        lines.append(f'NesInternalRam:{addr:04X}:{names[0]}{extra}')

    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    nprg = sum(1 for l in lines if l.startswith('NesPrgRom'))
    print(f'wrote {out}: {nprg} PRG labels, {len(lines) - nprg} RAM labels'
          + (f'; skipped {len(bad)} names Mesen does not accept: {", ".join(bad[:10])}' if bad else ''))


if __name__ == '__main__':
    main()
