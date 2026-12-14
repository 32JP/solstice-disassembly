# Solstice disassembly

A commented, fully labelled disassembly of the NES game *Solstice – The Quest for the Staff of Demnos* (1990).
It assembles byte-for-byte to the original ROM (SHA-1 `992DA7FAC9248204CDDCDF2E37412007359603BA`).

The room editor is in its own repository, [solstice-editor](https://github.com/32JP/solstice-editor). Clone it
inside this folder as `editor/` to use the two together:
`git clone https://github.com/32JP/solstice-editor editor`.

## Credits and license

- The disassembly was made by **cyneprepou4uk** with the
  [BZK 6502 Disassembler](https://github.com/cyneprepou4uk/BZK-6502-Disassembler) and published in
  [NES-Games-Disassembly](https://github.com/cyneprepou4uk/NES-Games-Disassembly). Their original README is
  `NES-Games-Disassembly README.md`; comments marked `bzk` are theirs.
- This repository adds names for every code, data and RAM label, our comments (`;;`), documentation of the game's
  data (`_misc/documentation`), optional game fixes, the editor's export markers and the tools in `_misc/tools`.
- No license is given: the original disassembly has none, so its author keeps their rights. Solstice itself belongs
  to its rights holders.
- Bundled for Windows: `ca65.exe` and `ld65.exe` from [cc65](https://cc65.github.io/) (zlib license) and
  `lua53.exe` / `lua53.dll` from [Lua](https://www.lua.org/) 5.3 (MIT license), as in the original repository.

## Building the ROM

- **Windows:** run `assemble.bat`. It writes `_solstice.nes` and checks its size and SHA-1.
- **Any OS:** `python _misc/tools/assemble.py --check` (Python 3). It needs ca65, ld65 and Lua 5.3: the bundled
  Windows files, or `apt install cc65 lua5.3` / `brew install cc65 lua`.
- **256 KB ROM:** `EXPANDED_ROM = 1` in `bank_val.inc` (or `assemble.py --size 256`) builds an expanded 256 KB
  mapper 7 ROM, `_solstice_256k.nes`, with 4 more banks (`bank_04.asm`-`bank_07.asm`). See
  `_misc/documentation/expanded rom.txt`.

`preparations.lua` strips the listing columns (for example `C - - - - - 0x00009C 00:C08C: A9 00`) before ca65 reads
the code, so new code can be written as plain instructions.

## Files

| File | Contents |
|---|---|
| `bank_00.asm` | Game logic: title, main loop, objects and enemies, movement, the room loader, NMI |
| `bank_01.asm` | Visited rooms and bonuses, sprite placement, cut-scenes, ending |
| `bank_02.asm` | Pause screen, CHR data and loaders, music and sound driver and song data |
| `bank_FF.asm` | Room data (between `; @soledit` markers, written by the editor), climber routes |
| `bank_04.asm`-`bank_07.asm` | Banks 4-7 of the expanded 256 KB ROM (`EXPANDED_ROM = 1`; free space for now) |
| `bank___FE00_FFF9.asm` | Code present in every bank: reset, NMI entry, bank switching |
| `bank_ram.inc`, `bank_val.inc` | RAM names and constants (the editor adds `FIX_*` switches here when it exports game fixes) |
| `_misc/documentation` | How the room data, objects, exits, teleporters, demos and texts work |
| `_misc/GAME_CODE_CHANGES.md` | Every game-code change the editor can make, with bytes and asm |
| `_misc/tools` | `assemble.py`, `make_labels.py` (Mesen labels), `rename_labels.py` and the rename lists |
| `FCEUX/movies` | Input movies the editor's tests replay |

Labels keep their original address in the name (`tbl_9D42_exit_rules`, `bra_884A_main_loop`), so addresses
in old notes can still be found. `python _misc/tools/make_labels.py` writes `_solstice.mlb` for the Mesen
debugger.

No ROM files are kept in this repository (`*.nes` is ignored).
