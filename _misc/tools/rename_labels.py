#!/usr/bin/env python3
"""Rename labels and symbols in the Solstice disassembly, safely.

usage: python _misc/tools/rename_labels.py <renames.txt> [--dir <disassembly>] [--also <path>...] [--dry-run]

renames.txt has one rename per line:   <file> <old name> <new name>     (# starts a comment)
  <file> is where the name is defined: bank_00.asm, bank_01.asm, bank_02.asm, bank_FF.asm, bank_04.asm-bank_07.asm,
  bank___FE00_FFF9.asm, bank_ram.inc or bank_val.inc.

What it does:
  * checks each old name is defined in <file> ("name:" label or "name = ..." symbol) and that the new
    name is not used anywhere yet;
  * renames whole words only, in every disassembly file (other banks can mention it in comments), except
    when the same name is also defined in another bank file (address-style names can repeat across banks):
    then only in <file>;
  * assembles a temporary copy before and after (preparations.lua, ca65, ld65, as assemble.bat does)
    and writes the files only if the ROM is byte-identical;
  * with --also, renames the same names in other text files too (docs, editor sources). Names defined in
    more than one bank file are left alone there, because they are ambiguous.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

BANKS = ['bank_00.asm', 'bank_01.asm', 'bank_02.asm', 'bank_FF.asm',
         'bank_04.asm', 'bank_05.asm', 'bank_06.asm', 'bank_07.asm']
SHARED = ['bank___FE00_FFF9.asm', 'bank_ram.inc', 'bank_val.inc']
SOURCES = BANKS + SHARED
TEXT_EXT = {'.md', '.txt', '.cpp', '.hpp', '.h', '.lua', '.inc', '.asm'}


def word(name):
    return re.compile(r'(?<![\w@])' + re.escape(name) + r'(?!\w)')


def read(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8')


def write(path, text):
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))


# Bank files in PRG ROM order (bank_FF.asm is bank 3). The original ROM has the first 4; with EXPANDED_ROM = 1 in
# bank_val.inc the build has all 8 (256 KB, ld65_256k.cfg).
BANK_IDS = ['00', '01', '02', 'FF', '04', '05', '06', '07']
EXPANDED_LINE = re.compile(r'^EXPANDED_ROM[ \t]*=[ \t]*(\d+)', re.M)


def is_expanded(bank_val_text):
    """True if bank_val.inc's text sets EXPANDED_ROM = 1 (the 256 KB build)."""
    m = EXPANDED_LINE.search(bank_val_text)
    return bool(m and int(m.group(1)))


def set_expanded(bank_val_text, on):
    """bank_val.inc's text with EXPANDED_ROM set to 1 or 0."""
    if not EXPANDED_LINE.search(bank_val_text):
        sys.exit('bank_val.inc has no EXPANDED_ROM line')
    return EXPANDED_LINE.sub(lambda m: m.group(0)[:m.start(1) - m.start(0)] + ('1' if on else '0'), bank_val_text, count=1)


def build_layout(expanded):
    """(bank ids to assemble, linker config, iNES header file) for the 128 KB or the 256 KB build."""
    return (BANK_IDS, 'ld65_256k.cfg', 'header_256k.bin') if expanded else (BANK_IDS[:4], 'ld65.cfg', 'header.bin')


def with_header(header, prg):
    """The iNES header followed by `prg`; fails if the header's PRG size does not match."""
    if header[4] * 0x4000 != len(prg):
        sys.exit(f'the header says {header[4] * 16} KB of PRG ROM, ld65 wrote {len(prg) // 1024} KB')
    return header + prg


def find_tool(d, name):
    exe = os.path.join(d, name + ('.exe' if os.name == 'nt' else ''))
    if os.path.exists(exe):
        return exe
    if name == 'lua53':  # Linux packages call it lua5.3; Homebrew only has lua (5.4 runs preparations.lua too)
        return shutil.which('lua53') or shutil.which('lua5.3') or shutil.which('lua')
    return shutil.which(name)


def assemble(src_dir, texts):
    """Assembles a copy of src_dir with `texts` (file -> text) replacing the sources. Returns ROM bytes."""
    work = tempfile.mkdtemp(prefix='sol_rename_')
    try:
        for e in os.listdir(src_dir):
            p = os.path.join(src_dir, e)
            if os.path.isfile(p) and not e.startswith('copy_') and os.path.splitext(e)[1] in ('.asm', '.inc', '.cfg', '.lua', '.bin') \
                    and e != 'PRG_ROM.bin':
                shutil.copy(p, work)
        if os.path.isdir(os.path.join(src_dir, 'incbin')):
            shutil.copytree(os.path.join(src_dir, 'incbin'), os.path.join(work, 'incbin'))
        for name, text in texts.items():
            write(os.path.join(work, name), text)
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
        for b in banks:  # bank___FE00_FFF9.asm is included by every bank
            run(ca65, '-U', f'copy_bank_{b}.asm')
        run(ld65, '-C', cfg, '-o', 'PRG_ROM.bin', *(f'copy_bank_{b}.o' for b in banks))
        with open(os.path.join(work, header), 'rb') as h, open(os.path.join(work, 'PRG_ROM.bin'), 'rb') as p:
            return with_header(h.read(), p.read())
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('renames')
    ap.add_argument('--dir', default='.')
    ap.add_argument('--also', nargs='*', default=[])
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    texts = {f: read(os.path.join(a.dir, f)) for f in SOURCES}
    renames = []
    for n, line in enumerate(read(a.renames).splitlines(), 1):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 3 or parts[0] not in SOURCES:
            sys.exit(f'{a.renames}:{n}: expected "<file> <old> <new>" with a disassembly file')
        renames.append((n, *parts))

    defined_in = {}  # name -> files defining it as a label/symbol
    for f in SOURCES:
        for m in re.finditer(r'^\s*([A-Za-z_]\w*)(?::|\s*=)', texts[f], re.M):
            defined_in.setdefault(m.group(1), set()).add(f)

    new_text = dict(texts)
    plain_renames = []
    seen_new = set()
    for n, f, old, new in renames:
        if f not in defined_in.get(old, set()):
            sys.exit(f'{a.renames}:{n}: {old} is not defined in {f}')
        if not re.fullmatch(r'[A-Za-z_]\w*', new):
            sys.exit(f'{a.renames}:{n}: {new} is not a valid name')
        if new in seen_new or any(word(new).search(t) for t in new_text.values()):
            sys.exit(f'{a.renames}:{n}: {new} is already used')
        seen_new.add(new)
        exported = re.search(r'^\s*\.export\s+' + re.escape(old) + r'\b', texts[f], re.M)
        # A name defined in one file only can appear in other files only in comments (or it would not
        # assemble), e.g. the room notes in bank_FF.asm: rename it everywhere.
        scope = SOURCES if (f in SHARED or exported or len(defined_in[old]) == 1) else [f]
        count = 0
        for s in scope:
            new_text[s], k = word(old).subn(new, new_text[s])
            count += k
        print(f'{f}: {old} -> {new} ({count} uses)')
        if len(defined_in[old]) == 1 or f in SHARED:
            plain_renames.append((old, new))
        else:
            print(f'    (also defined in {", ".join(sorted(defined_in[old] - {f}))}: not renamed in --also files)')

    before = assemble(a.dir, texts)
    after = assemble(a.dir, new_text)
    if before != after:
        sys.exit('the renamed disassembly does not assemble to the same ROM; nothing written')
    print(f'assembles to the same ROM (SHA-1 {hashlib.sha1(after).hexdigest().upper()})')
    if a.dry_run:
        print('dry run: nothing written')
        return
    for f in SOURCES:
        if new_text[f] != texts[f]:
            write(os.path.join(a.dir, f), new_text[f])
            print(f'wrote {f}')

    for root in a.also:
        paths = [root] if os.path.isfile(root) else [os.path.join(d, x) for d, _, fs in os.walk(root) for x in fs]
        for p in paths:
            if os.path.splitext(p)[1].lower() not in TEXT_EXT or os.path.basename(p) in SOURCES:
                continue
            try:
                t = read(p)
            except UnicodeDecodeError:
                continue
            u = t
            for old, new in plain_renames:
                u = word(old).sub(new, u)
            if u != t:
                write(p, u)
                print(f'updated {p}')


if __name__ == '__main__':
    main()
