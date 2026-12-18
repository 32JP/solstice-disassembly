# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

Two things live here:

1. **A byte-exact disassembly of the NES game *Solstice*** (root folder: `bank_00.asm`, `bank_01.asm`,
   `bank_02.asm`, `bank_FF.asm`, `bank_ram.inc`, `bank_val.inc`). It was made with the BZK 6502 disassembler.
   Assembling it produces `_solstice.nes`. That ROM is also the input for the editor's tests.
2. **`editor/`: a WYSIWYG room editor** written in C++17 with SDL2 and Dear ImGui. It edits the ROM directly
   and renders every room by running the game's own code in a built-in emulator.

Many `*.nes` files in the root are the user's test ROMs. Don't delete or overwrite them.

These are **two git repositories**: the root one holds the disassembly, `_misc` docs and `FCEUX/movies`, and
ignores `editor/`, which is its own repository (branch `main`). They are meant to become separate GitHub
repositories. ROMs are never committed (`*.nes` is ignored), and no ROM may ship with the editor.
Both repos use `* -text` in `.gitattributes`, so files are stored exactly as written.

## Commands

### Disassembly → ROM

```
assemble.bat          # Windows; runs preparations.lua, ca65/ld65, checks size and SHA-1
```

`preparations.lua` strips the listing prefixes (for example `C - - - - - 0x00009C 00:C08C: A9 00`) before ca65
sees the code. Write new asm as plain instructions. Comments marked `bzk` are the disassembler author's notes.
`assemble.sh` expects a `../_scripts` folder that is not in this repo; use `python _misc/tools/assemble.py
[--check] [--out file.nes]` instead on any OS (temporary copy, nothing left behind; `--check` compares the SHA-1).

- **Expanded 256 KB ROM:** `EXPANDED_ROM = 1` in `bank_val.inc` (or `assemble.py --size 256`) adds banks 4-7
  (`bank_04.asm`-`bank_07.asm`, `ld65_256k.cfg`, `header_256k.bin`) and writes `_solstice_256k.nes`, never
  `_solstice.nes`. The expansion is one-way, but the editor must keep working with the original 128 KB ROM and
  disassembly. Plan, status and constraints: `_misc/documentation/expanded rom.txt`.
- **Expanded ROM code:** the bank 0/3 call-stubs (`fix_expanded_*` blocks), the bank switch entries and
  `bank_04.asm`'s code are the editor's `expanded` patch. After changing them, run `python _misc/tools/make_expanded_patch.py`
  (rewrites `editor/src/core/expanded_patch.inc`) and the `expanded_rom` test. Bank 4's tables are an export region.
- **Running `assemble.bat` from Git Bash** also hangs in its SHA-1 step (Git's `find` comes first on PATH): run it
  from PowerShell (`cmd /c "assemble.bat < nul"` after removing `Env:NoDefaultCurrentDirectoryInExePath`).

- **Running `assemble.bat` from Claude's shells:** they set `NoDefaultCurrentDirectoryInExePath`, so cmd can't
  find the bundled `ca65.exe`, and the failed build overwrites `_solstice.nes`. Unset that variable first, and
  back up `_solstice.nes` before running. It ends with a 30-second `timeout` (or `pause` on errors), so run it in
  the background or use `rename_labels.py`'s own assembling instead.
- **Mesen labels:** `python _misc/tools/make_labels.py --rom _solstice.nes` writes `_solstice.mlb` (every label
  and `ram_*` name, Mesen 2 format; names that repeat across banks get a `_b00`..`_bFF` suffix). It is generated,
  so it is not committed.
- **Renaming labels:** `python _misc/tools/rename_labels.py <list> --also _misc/documentation
  _misc/editor_research _misc/GAME_CODE_CHANGES.md editor/src editor/tests editor/README.md` (rename lists are in
  `_misc/tools/renames/`). It writes only if the ROM stays byte-identical. Keep the address in new names
  (`tbl_9D42_exit_rules`). Afterwards, check that any editor UI text showing a renamed label still fits.

### Editor (MSYS2; the tools are not on PATH by default)

CI and the releases are built with MSYS2's UCRT64 environment (MSYS2 has deprecated MINGW64). This computer still has only
the MINGW64 packages, which also work; with UCRT64 installed, use `/c/msys64/ucrt64/bin` and a new build folder.

```bash
cd editor
export PATH=/c/msys64/mingw64/bin:$PATH
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug   # first configure downloads ImGui 1.91.8
cmake --build build
ctest --test-dir build --output-on-failure              # full suite, ~2 min
ctest --test-dir build -R special_block_limits -V       # one test (names: grep add_test CMakeLists.txt)
```

- **Test ROM:** tests read the ROM from the `SOLSTICE_ROM` cache variable (default `../_solstice.nes`). A test
  executable can also be run directly on another ROM, e.g. `build/objects_test.exe <rom>`, to check a patched
  or edited copy.
- **`demos_match_game`:** replays FCEUX movies from `FCEUX/movies/*.fm2`.
- **`-DSOLSTICE_BUILD_EDITOR=OFF`:** builds only the libraries, `soltool` and the tests.

### Running the editor

`build/soledit.exe [rom] [--room XX] [--screenshot out.png] ...` (options are in `src/app/main.cpp`).

- **Screenshots:** `--screenshot` with `--tab`, `--select`, `--map`, `--text`, `--extras`, `--edit-objects` etc. renders a
  specific UI state to a PNG without interaction. Use it to check UI changes.
- **Scripted input:** `--events "frame op a b;..."` (`m x y` mouse, `d`/`u` button, `k`/`K` ImGui key, `t` types
  a character) drives a UI flow before the screenshot.

`soltool` (`src/tools/soltool.cpp`) has command-line checks: `roundtrip`, `jsontest`, `render`, `solvetiles`,
`stats`, `climbcheck`, and others. They are listed in `editor/README.md`.

## Editor architecture

Libraries, as split in `editor/CMakeLists.txt`:

- **`solcore` (`src/core`):** ROM access and the data model, with no UI.
  - `Rom` reads and writes by (bank, CPU address). The ROM is 4 PRG banks of 32 KB (mapper 7 / AxROM,
    CHR-RAM, no CHR-ROM).
  - `roombank.*` / `room.*` decode the bank-3 room data into `RoomBank` / `Room` and encode it back. Encoding
    an unchanged bank must be byte-identical (the `roundtrip_identical` and `json_roundtrip` tests check this).
    The intro and ending rooms are in it too, as IDs `kIntroRoom` ($FD) and `kEndingRoom` ($FE): loops over real room
    IDs stop at `RoomBankLayout::kRoomCount`, loops over everything with room data at `kRoomSlots`. `Document::open`
    drops the ending's unused objects, so an unedited ROM it builds differs there (`tests/ending_objects.hpp`).
  - The other files cover game tables the editor also rewrites: objects, teleporters, climber routes,
    triggers (key/detonator rules), credits, demos, texts, extras, world map and
    what hats/potions, spike balls and climbers are (`object_edits.*`).
  - `patches.*` holds the optional game-code patches (see below). `lint.*` produces the Checks panel's room
    problems.
  - `asm_export.*` / `asm_build.*` write a ROM's edits into the disassembly (File > Export to disassembly,
    `soltool exportasm`). Room pointers, room data and climber routes are generated between
    `; @soledit begin/end <name>` markers; every other changed byte is edited in place in its own line; game
    fixes become `.if FIX_<NAME>` blocks with switches in `bank_val.inc` (`fix_switches` region). The result is
    assembled in a temporary copy and must equal the ROM before any file is written. Don't hand-edit inside the
    markers; test: `asm_export_assembles` (needs `SOLSTICE_DISASM`, default `..`). In a patch's ca65 text
    (`PatchAsmBlock::code`), refer to disassembly names as `{name@XXXX}` so label renames can't break it.
  - `asm_project.*` opens the disassembly folder as a project (File > Open disassembly folder,
    `app/editor_project.cpp`): it assembles a temp copy with an ld65 debug file and reads the labels. A size/mtime
    fingerprint drives the reassemble-on-change watcher. Test: `asm_project_opens`.
  - `layout.*`: where the original game's addresses are now, from those labels (each address moves with the
    nearest address-named label before it; one map per process, empty for a plain ROM). **Write every game
    address the editor uses as an original address through it:** `RomAddr`/`RomEnd` constants (`{bank, 0x9D42}`,
    convert to the address now), `addrOf()` for literals, `addrOfVerified()` where the bytes are compared with the
    original first, `lo()/hi()` for operands inside code checks, and `originalOf()` for addresses read from the ROM
    that the data model keeps. Addresses that could not be placed (`uncertainAddresses()`) turn saving off. Test:
    `layout_follows_moved_code`.
- **`solemu` (`src/emu`):** a headless NES (6502, scanline PPU with sprite-0 hit, mapper 7, no audio).
  - `emu::Nes` is a plain value type: copying it is a save state.
  - It has breakpoints by (bank, PC), `peek`/`poke` and direct PPU state access.
  - It is *more lenient than hardware*: like FCEUX, it performs `$2007` accesses during rendering. It counts
    them instead, in `PpuState::busyAccesses`. Code that is fine in this emulator can still break on a real
    PPU, so check that counter when changing anything timing- or PPU-related.
- **`solrender` (`src/render`):** `RoomRenderer` boots the game once and snapshots it at room entry
  (`kRoomEntryPc`). It then loads any room through the game's own loader for pixel-exact images.
  - `TileSolve` / `tile_solver` derives block tile numbers the way the original developers did, by letting
    the game build the room.
  - `testSpecialBlock` measures main-loop timing with Shadax on a special block.
  - `demo_runner` plays the title-screen gameplay demos.
- **`soldoc` (`src/app/document.*`):** `Document` holds the opened ROM (`base_`), the editable `RoomBank`,
  undo/redo, and `rebuild()`.
  - `rebuild()` = `buildBase()` (the opened ROM plus the enabled game patches) + encode the room bank into it
    → `builtRom()`.
  - Tests use `Document` directly.
- **`soledit` (`src/app`):** the ImGui application. `EditorApp` is split across `editor_*.cpp` by feature
  (panels, objects, world map, text, extras, demos, …). `widgets*` holds the shared controls; `iso.cpp` is the
  isometric projection.

The usual flow for an edit: a UI action → `Document::beginChange()` → change the `RoomBank` →
`rebuild()` → `RoomRenderer` renders the built PRG → the canvas updates. What the canvas shows is what the
game draws.

## Rules for this project

- **Every change to game *code* must be logged in `_misc/GAME_CODE_CHANGES.md`.** Each entry has: patch id,
  bytes (original and patched, bank address and file offset), ca65 asm for the disassembly, verification, and
  history. Game *data* tables the editor rewrites are listed at the top of that file.
- **Game-code patches are optional and reversible.** Each one is a `CodePatch` in `core/patches.cpp`
  (`patchState` / `applyPatch` / `revertPatch`), toggled under Edit > Game fixes and applied in
  `Document::buildBase()`.
  - When a patch's bytes change, keep the old version as its own `CodePatch`, so ROMs saved with it are
    recognised and upgraded on open. `specialTimingPatchV1` is the example.
- **Game behaviour must be checked in the emulator, not assumed.** The existing tests do this by building a
  room into a ROM copy, poking RAM (for example `$07A2=0` and `$07B6=0` to leave title-demo mode, `$15` for the
  current room, `$2D/$31/$35` for Shadax's X/Y/Z) and running frames.
  - A patched ROM should also pass `demo_test`, `teleporter_test` and `objects_test` when run on it.
  - FCEUX passing is not enough: the user also tests on puNES and a real Famicom.
- **Where to find things:**
  - Game-mechanics notes and limits: `_misc/documentation/`, e.g. `room data.txt` and
    `special block limits.txt`.
  - The editor plan: `_misc/editor_research/PLAN.md`.
  - User-facing behaviour: `editor/README.md`. Keep it in sync when features change.
- **ImGui:** widgets with the same label in one window need `PushID` scopes, or ImGui shows a conflicting-ID
  error box.
- **When generating C++ with shell heredocs or Python:** don't let `\n` turn into real newlines inside string
  literals. Prefer the Edit tool for such changes.
