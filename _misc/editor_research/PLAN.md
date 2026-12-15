# Solstice WYSIWYG Level Editor — Research Summary & Plan

## 1. What I learned (verified against the ROM)

### ROM / hardware
- iNES mapper **7 (AxROM)**, 128 KB PRG, **CHR-RAM** (no CHR-ROM), single-screen mirroring.
- 4 × 32 KB banks: `bank_00` (game logic, tables), `bank_01` (cutscene text, gfx), `bank_02` (music, pause screen, misc), `bank_FF` (PRG bank 3: **room data**).
  The `$FE00–$FFF9` block (bankswitch trampolines, NMI, room-data readers) is duplicated in every bank.
- The game always reads room data from bank 3 (`sub_inc_0x007ECF_prepare_room_data_pointers`, `read_byte_from_room_data_1/2` hard-code bank 3).

### Room data (bank_FF)
- Pointer tables: `tbl_out_0x018010_room_data_lo` / `_hi`, **253 room IDs ($00–$FC)**, 252 unique (A2 aliases room 00).
- Data spans **$8388–$E56F (~25,060 bytes)**. Bank 3 has essentially **no free space** (longest $FF run = 8 bytes).
  Reclaimable: unused early-room-00 (47 bytes after room 00) + garbage after room 45 (222 bytes).
  Banks 01/02 have ~1.3 KB free each (would need code patches to use for rooms).
- Layout (verified: a parser following the docs consumes every room byte-exactly — `room_parse_check.py`):
  1. palette (3) + size (1)
  2. sprite count (0–3) + 5 bytes each (id, XY half-steps, dir|Z, 2 palette bytes)
  3. walls (4): NW pattern, NE pattern, NW gfx, NE gfx
  4. floor (9): secondary type, primary type, 7 row masks
  5. exits: mask byte + 2 bytes per exit (popcount of bits 0–5)
  6. normal blocks: count + 4 bytes (auto, bit7 of byte 4 set) or 16 bytes (manual 12 tiles)
  7. special blocks: count + 16 bytes, **type 4 (disappearing) = 40 bytes** (after-tiles, priority, before-tiles)
- Things the docs don't cover (found in data/code):
  - **Wall gfx bit 7** = suppress the decoration overlay (windows/torches are OR'ed onto the base wall in `sub_B0F2_merge_NE_wall_graphics`/`sub_B12D_merge_NW_wall_graphics`); low bits = wall set. This explains the $81…$96 values.
  - **Special block type bit 6** (`$41`, `$43`, `$46` seen in 11 blocks, rooms `$50`, `$B1`, `$C8`) = **object priority**: objects are drawn over the block. The room loader keeps the full type in `$1C` and the behaviour in `$07` = type `AND #$BF`; with the bit set it skips `STA $0380,Y` (bank 0 `$A9BF`/`$AB37`/`$AB7A`), so the block's tiles never cover objects. Only for escalators, large spikes and teleporters: the per-frame scan compares the whole type with `$04`/`$05`, so a disappearing or appearing block with the bit breaks. Resolved 2026-12-01 (editor: "object priority" in the Special tab).
  - **Disappearing block "priority" bytes** (the middle 12 of its 40): object depth of each tile shown after it disappears, written into the depth map at `$05D4` (bank 3 `sub_8304_write_block_depths`). An object is drawn over a tile when its depth is at least the tile's: `$00` = always over, `$FF` = always behind. The originals have the depth of what is behind the block, filled in by the game's design helper (bank 0 `$A87C-$A882`); the editor regenerates them the same way, or keeps them `$00` with "object priority after touching".
- Usage maxima in the original: 3 sprites, 33 normal blocks, 13 special blocks, 112 distinct object IDs.

### Rendering is procedural (key finding for WYSIWYG)
- Wall tiles are decompressed into RAM `$0200`, mirrored (`tbl_FD00_mirror`) for the NE wall, decorations OR'ed in, then uploaded to CHR-RAM.
- Blocks are composited **in painter's order by read-modify-write of CHR-RAM** (`$2007` reads + mask/OR in `sub_A8E6_merge_special_block_tile`), allocating new tiles on the fly. This is why too many auto blocks "run out of tiles" and corrupt.
- Block screen position (from `sub_8334_block_screen_position`): `col = 2·(lo−hi) + tbl_8356_room_origin_column[size]`, `row = lo + hi + tbl_836F_room_origin_row[size] − z`, each block 4×3 tiles.

**Conclusion:** re-implementing the renderer by hand would be large and never quite exact. The editor should render rooms by **running the game's own room-build code in an embedded NES emulator core** and reading back nametable + CHR-RAM + palette + OAM. That gives pixel-exact results, including tile-overflow glitches, and makes in-editor play-testing almost free.

### Other room-related data (bank_00)
- Teleporter pairs (`;Teleporters`), credit checkpoints (8), keys/detonators exit table, sprite show/hide table, 5- and 6-staff-piece checks (constants inside code), room size/PPU position table (`tbl_C12C`), intro/ending rooms (bank_FF `$E57F`, `$E598`), gameplay demo inputs (`tbl_BAB2`…).

## 2. Architecture

```
┌───────────── Editor (UI) ──────────────┐
│ Room browser / world map │ Iso canvas │ Properties │
└───────────────┬──────────────────────────┘
        Document model (rooms + global tables, undo/redo)
        │                         │
  Codec (ROM ⇄ model ⇄ ASM)   Render service
                                └ NES core (6502 + PPU state + mapper 7)
                                  runs game's room loader on a patched ROM image
```

- **Codec**: decode/encode rooms and bank_00 tables; re-pack bank 3 and regenerate pointer tables. Must round-trip the original ROM **byte-identically** (first milestone / regression test).
- **Render service**: boot ROM once to a gameplay snapshot; per render: restore snapshot → patch PRG bank 3 with encoded room → set `ram_current_room` → call room loader → run until built → capture PPU. Results cached per room hash.
- **Overlay layer**: iso grid, block/sprite/exit gizmos, hit-testing using the projection above; editing happens on the model, the emulator image is re-rendered (target < 50 ms).
- **Outputs**: (a) patch `_solstice.nes` directly for quick tests, (b) write the room region of `bank_FF.asm` and bank_00 tables back as generated, commented ASM so the disassembly stays the source of truth and still builds with `assemble.bat/sh`.

## 3. Status (2026-12-05)

The editor covers everything planned for ROM editing. Milestones 1-6 are done (5, export, as phase 1 below); 7
(packaging) is not. Details of each feature are in `editor/README.md`; game-code patches in `GAME_CODE_CHANGES.md`.

**Done:**
- **Codec:** rooms ROM ⇄ model ⇄ JSON byte-identical, 269 reclaimable bytes, shared room data.
- **Rendering:** built-in emulator runs the game's own loader for all 253 IDs (~13 ms/room); tile solver
  reproduces all 297 original special blocks; exact CHR budget with automatic overflow handling.
- **Room editing:** blocks, special blocks (incl. disappearing-block parts, object priority), objects, exits,
  walls, floor, palette, size; multi-select, duplicate, draw order, undo/redo, copy/paste, checks (lint),
  refusal of impossible edits (heights, Shadax on teleporter arrival, objects inside blocks).
- **Global tables:** teleporters, credit checkpoints, keys/detonators/staff checks, climber routes, gameplay
  demos (FCEUX .fm2 import), in-game texts, extras (potions, lives, palettes, presents screen, cheat).
- **World map:** view and editing mode (link, move, resize, add/remove rooms).
- **Play-testing:** Run in emulator (F5) from any room.
- **Optional game fixes:** stable tiles for key-locked exits, special-block timing v2 (confirmed on puNES and a
  real Famicom 2026-12-01).
- **Export to disassembly:** see phase 1.
- **Tests:** 17 ctest suites, including FCEUX movie replays and emulator checks of game behaviour.

**Dropped items** (decided 2026-12-05):
- Canvas markers and dragging for exits: the world map's edit mode and the Exits section already do this.
- Floor-row painting on the canvas: the Floor section works well as it is.
- Tile picker for manual tiles: the automatic tiles are good; it would only help rooms packed more tightly than
  the editor allows (original $DF). Not needed for now.
- FCEUX side-by-side check of rendered rooms: the user's testing shows the editor matches FCEUX and real hardware.

**Packaging (milestone 7, 2026-12-05):** two GitHub repositories, `solstice-disassembly` (this folder; credits cyneprepou4uk,
no license because the original has none) and `solstice-editor` (MIT). No ROM is stored: CI assembles it from the
disassembly (`_misc/tools/assemble.py`, any OS). The disassembly's workflow checks the SHA-1; the editor's builds and
tests on Windows, Linux and macOS and publishes release archives for `v*` tags.

## 4. Next phases

What is missing is the link to the disassembly: today the editor's output is only a ROM, so every edit is lost
to the disassembly, and code changes made in the disassembly can't be combined with editor edits.

State of the disassembly (label counts, 2026-12-05):

| File | Code/table labels | Without a name (address only) |
|---|---|---|
| `bank_00.asm` (game logic) | 417 | 237 |
| `bank_01.asm` (cut-scenes, gfx) | 64 | 16 |
| `bank_02.asm` (music, pause, misc) | 347 | 60 |
| `bank_FF.asm` (room data) | 16 + room labels | 5 |
| `bank___FE00_FFF9.asm` | 20 | 1 |
| `bank_ram.inc` | ~1,680 | all but 77 |

### Phase 0 — Version control (before anything else) — **done 2026-12-05**
Two repositories now: the root (disassembly, `_misc`, `FCEUX/movies`; branch `master`) and `editor/` (branch
`main`), each with a first commit. ROMs are ignored in both. Original reasoning: Renaming hundreds of labels and generating asm are mass edits; they need a
baseline to diff against and to roll back to.
- `.gitignore`: `editor/build/`, the user's test ROMs (`*_edited*.nes`, `*.deb`, …), assembler leftovers.
- First commit: the original disassembly + editor + docs, exactly as now (assembles to the original SHA-1).

### Phase 1 — Export edits to the disassembly (ROM → ASM) — **done 2026-12-05**
Implemented as File > Export to disassembly (`editor/src/core/asm_export.cpp`, `soltool exportasm`, test
`asm_export_assembles`). As built:
- Generated regions with markers: `room_pointers`, `room_data` (labels `room_data_XX`, notes from
  `_misc/documentation/room data notes.txt`), `climber_routes`.
- Every other changed byte (teleporters, credits, triggers, demos, texts, extras, staff-check operands, …) is
  edited **in place** in its own `.byte`/`.word`/instruction-operand line; labels and comments stay. A changed
  opcode or branch is refused.
- Game fixes as `.if FIX_<NAME>` blocks with the original code in `.else`; switches in `bank_val.inc`.
- The result is assembled in a temporary copy and must equal the editor's ROM before any file is written.
- Verified on the original ROM (no-op after the first conversion) and five edited user ROMs.

Original plan:
Goal: Save writes the edits into the `.asm` files, and `assemble.bat` then produces **the same ROM byte for byte**
as the editor's Save ROM.
- **Anchor regions by marker comments, not label names** (`; @soledit begin rooms` … `; @soledit end rooms`).
  The first export finds each region by its CPU address (the listing prefix has it, e.g. `07:E648`), replaces it
  with generated plain asm and inserts the markers; later exports replace between the markers. This keeps the
  exporter independent of label renames in phase 3.
- **Order** (each one verified by assembling and comparing with `builtRom()`):
  1. Room data + pointer tables in `bank_FF.asm` (biggest and self-contained). Generated asm keeps the room
     labels (`_off000_XXXX_NN` → stable names such as `room_data_NN`), shared rooms point at the same label, and
     each room has readable comments (sizes, blocks, objects with `con_obj_id_*` names; the unused IDs in
     `bank_val.inc` need uncommenting).
  2. Climber routes (bank 3).
  3. Bank 0/1/2 data tables: teleporters, credits, triggers + staff-check operands, demos, texts, extras.
  4. Game-code patches as `.if` blocks with a switch per patch at the top of the file (e.g.
     `PATCH_SPECIAL_TIMING = 1`), so they stay optional in the disassembly too; with all switches 0 the result is
     the original ROM.
- **Tests:** export the original ROM → assemble → original SHA-1; export edited test documents → assemble → equal
  to `builtRom()`; run `demo_test`, `teleporter_test`, `objects_test` on the result.
- Needs ca65/ld65 + Lua 5.3 at test time (in the repo for Windows); the test is skipped if they are missing.

### Phase 2 — Work with the disassembly directly
**Progress (2026-12-05):** File > Open disassembly folder assembles the folder (ca65 `-g`, ld65 `--dbgfile`) and
edits that ROM; Ctrl+S saves with the phase 1 export (which already checks assemble = editor's ROM); a file watcher
(size + mtime, 1 s) assembles again on outside changes and asks first when there are unsaved edits (keep them on top
/ discard / not now). The moved-label check (`core/asm_project.*`, test `asm_project_opens`) found the mislabelled
`loc_B954_continue_nmi_2`, renamed in `_misc/tools/renames/03_label_name_fixes.txt`. **Tables by label: done.**
`core/layout.*` moves every original address the editor uses (tables, code checks, patch sites and the bytes they
write, emulator breakpoints, the export's fix blocks) by the nearest address-named label before it; data the
editor keeps holds original addresses. Only an address with no label of its own inside a stretch that changed size
blocks saving. Test `layout_follows_moved_code` moves code in banks 0-2 and checks data, renders, a demo, the fixes
and a saved edit. Phase 2 is complete.
Goal: open the disassembly folder as a project, edit rooms, save back to `.asm`, and also allow hand-written code
changes in the `.asm` files.
- **Open:** assemble the project (ca65/ld65 with `--dbgfile`) into a temporary ROM and load that. **Save:** phase 1
  export, then assemble again and check the result equals the editor's ROM; report any difference.
- **Find tables by label instead of fixed address.** The editor hard-codes ~40 addresses (`$9D42`, `$9674`,
  `$E648`, `$BAB2`, the patch sites, …). Once code is edited by hand, anything can move. Read the addresses from
  the ld65 debug file by label name; keep the fixed addresses as the fallback for plain ROMs. This needs those
  labels to have stable names first (start of phase 3).
- A "Rebuild" button and a file watcher: when an `.asm` file changes outside the editor, reassemble and re-render.
- Limits to state clearly: the emulator renderer and the tile solver depend on the game's loader code; hand
  edits to that code are the user's responsibility (the emulator will still show what the code does).

### Phase 3 — Improve the disassembly (ongoing, can be interleaved)
**Progress (2026-12-05):** the real disassembly is converted to the export's marker format; tooling done
(`_misc/tools/rename_labels.py`); first batch of editor labels done (`_misc/tools/renames/01_editor_tables.txt`,
39 names: room loader, tile allocation, exit/object rules, teleporters, credits, demos, palettes, texts). Game fix
code refers to labels as `{name@XXXX}`, so renames never break the export. Second batch
(`02_editor_ram_and_loop.txt`, 21 names): the RAM the editor reads and pokes (entry exit, exit states,
death/teleport flag, picked bonus, demo number/command, held direction; `$15`, `$2D/$31/$35`, `ram_obj_id` were
already named), the bank-2 tilemap drawer and its tables, the climber route pointers and three game-loop labels.
**Step 1 is done.** Breakpoints in the middle of routines (`$8894`, `$A818`, ...) stay addresses; the routines
around them are named.
**Area pass 1, room loading & rendering (2026-12-05):** `04_room_loading.txt`, 50 names read from the code of
`sub_A754_load_room` and what it calls: walls, floor, exits, normal/special block building, CHR tile reuse and
allocation, the solid map, the graphics/origin tables and the RAM they use (room size, wall/floor bytes, block
header, `ram_07B3-07B5` grid position). Not named yet: `$0300`/`$0380` (shared by several uses), the CHR tile
work buffers `$9D-$D4`, `sub_B580_init_solid_map` and `sub_B49E_draw_floor_cell`.
**Area pass 2, objects & collision (2026-12-05):** `05_objects_and_collision.txt`, 30 names: the per-frame object
update, carry/push after a move, the one-step move (C = moved), gravity, the solid-map index and solid-below
check, the shared handler AIs (wall climber, up/down, fall when stood on, back and forth), the climber-route and
height tables, and the object RAM (height, route/timer, route step, push directions, object under Shadax,
`ram_0783_player_dying`). The ~65 per-ID handlers keep their labels (they already have comments). Not named yet:
the per-direction block checks `sub_A585`/`A5DB`/`A631`/`A687`, `sub_A54C`, `sub_A6FA`, `ram_0748_obj_bump_count` (pass 3
named all but the last).
**Area pass 3, Shadax movement & physics (2026-12-05):** `06_movement_and_physics.txt`, 18 names: the four
blocked-in-a-direction checks (directions 0-3 = +Y, +X, -Y, -X), the level mask, solid above/at Z/under an
object, the walk animation tables and timer, the draw-order sort, and the intro/ending room loaders. Found:
`$0772-$077F` (named for the SW/SE exit states at room load) is reused during play as a nametable update
(`sub_96DF_write_block_tiles`). Still unnamed: `ram_0748_obj_bump_count` (the other two in pass 4).
**Area pass 4, keys/detonators/teleporters (2026-12-05):** `07_keys_teleporters_blocks.txt`, 12 names. The exit
and object rules were already named and commented (batch 01). New: the special-block effects (teleporter branch,
changing-block timer and update, vanished/appeared block bits per room), `sub_957D_use_credit` and the used-credit
bits, `sub_9310_pick_up_or_drop` and the carried slot, and `ram_076A_resume_room` ($FF when the room is re-entered
from the item screen, keeping its objects).
**Area pass 5, cut-scenes & text (2026-12-05):** `08_cutscenes_and_text.txt`, 22 names: seven bank-switched calls
(`con_bsw_*` and their routines: font, logo and presents tiles, game over text, title credits, "The end" screen,
one ending-credits line), the cut-scene text drawer, the big letters, the static-screen sequence and its timing
table, the ending credits scroll and the title page counter. The text tables were named in batch 01.
**Area pass 6, title/pause/menus (2026-12-05):** `09_title_pause_menus.txt`, 18 names: the top-level flow (presents,
title, story and its two room scenes, ending room scene, play, demo start), the pause screen, the item message,
the item picture and staff-pieces screen calls, palette fade in/out and stop music.
**Area pass 7, music & sound (2026-12-05):** `10_music_and_sound.txt`, 45 names. The driver runs six voices (music
on pulse 1, pulse 2, triangle, noise; effects on noise and pulse 1), each with its own byte reader and control-byte
table: named the voice blocks, the six command tables, the song start tables per channel, the note period tables,
and per voice the data pointer, note timer and on/off flag.
**Area pass 8, NMI & bank switching (2026-12-05):** `11_nmi_and_bank_switching.txt`, 16 names: the seven NMI
handlers (by what each one uploads), the sprite CHR upload and its flag, the con_bsw jump, the fixed-bank read
helpers and the bank-switch save slots.
**First round of area passes done (2026-12-05).** Counts after it: sub/loc/tbl labels with a name: bank 0 266,
bank 1 30, bank 2 86, bank FF 8, fixed bank 7; still address-only: 129 / 13 / 48 / 5 / 0. RAM: 114 named, ~1,500
address-only. Each pass lists what it left unnamed; a second round can take those and the RAM per subsystem.
**Second round, batch 1 (2026-12-05):** `12_round2_bank0.txt`, 44 names from bank 0's leftovers: `ram_0300_solid_map`
and its init/set/clear routines and level tables (the pause screen reuses that RAM after `sub_8CD6` saves it to
CHR-RAM), the wall and exit-door drawing helpers and tables, room start, the sprite CHR upload address, the random
number seed, fade timing, the pause map's room drawer and the seven enemy walk-frame tables. Left: the pause map's
line drawing (`$9127`-`$92AE`), the story/ending sprite scenes (`$83F1`-`$86D0`), `sub_B49E`, `sub_AE74`,
`sub_AF64`, the floor-mask helpers `sub_B033`/`sub_B04B`, `sub_BE1F` and its tables, `$0380`, `ram_0748_obj_bump_count`.
**Second round, batch 2 (2026-12-05):** `13_round2_bank_switched.txt`, 49 names: every remaining numbered
bank-switched call except `con_bsw_17` (bzk: a broken loader). Bank 1 keeps an off-screen copy of the room's 20
nametable rows (tiles from `$0480`, drawing depth from `$05D4`) and a library of 8-byte tile pixel masks
(`tbl_F0EB_tile_masks`; `ram_0380_tile_mask_index` per CHR tile) that decide what covers what; also the object sprite
placement, the potion cursor, the story/ending scene sprites, finding the special block under an object, redrawing a
changing block and the climber route step.

**Second round, batch 3 (2026-12-05):** `14_round2_screens_and_ram.txt`, 17 names: the pause screen's scroll
picture and its counters (keys, lives, staff pieces, potions), the font loader and the CHR data in bank 2 (font,
logo, "presents", story-scene sprites), bank 3's copies of bank 0's block-position helper and room-origin tables,
and the RAM of bank 1's room map copy plus the objects' bump counter. The editor's tool windows (Extras, Edit text,
demos, teleporters, rules) now open inside the app window when it is small (`ui::firstUseWindow`); before, the
Extras window ran past the right edge at 1000×700.

**Second round, batch 4 (2026-12-05):** `15_round2_map_and_scenes.txt`, 55 names. The pause map is a 64×64-pixel
bitmap in CHR-RAM: `sub_9206_clear_map_chr` fills it, room outlines are set in bit plane 0 and floors and exits
cleared in plane 1 (pixel, dot, square and diagonal-edge helpers), and `sub_9127_draw_map_neighbour` draws the next
room by calling the room drawer again, up to 6 deep, with the OAM buffer as its stack. The story and ending room
scenes move up to 5 sprite actors (X at `$0300`, then Y, attributes, frame, mirror, frame delay and steps left at
`$0305`-`$031E`) from per-scene tables. Start skips the story (`sub_87C6_check_start_to_skip`,
`ram_07A6_skip_scene`), except once all staff pieces are collected; `$076E`/`$076F`/`$0770` are the B, Select and
Start press histories (bit 7 now, bit 6 last frame).

**Second round, batch 5 (2026-12-05):** `16_round2_leftovers.txt`, 25 names: the floor drawing helpers (a cell's
primary/secondary tiles, the diamond-edge masks for the floor CHR built at `$0600`), the solid-map opening of an exit
and the NE exit's PPU address, the sprite-0 setup for the status-bar split, the title logo (21 columns of 8 tiles
written vertically), the pause screen's 10×9 tile block, BCD adder, stats text, potion bottle CHR, and bank 3's
block-depth writer. The second round's list of leftovers is now done except `con_bsw_17` and `tbl_A57C` (bzk: a
broken loader that reads past its data) and `tbl_8AD7` in bank 2. Most RAM is still address-only.

**RAM pass 1 (2026-12-05):** `17_ram_game_state.txt`, 19 names: main-loop timers and state (picked-up item, potion
flash, pick-up delay, death timer, standing-on-object history, music playing, demo wait, split `$2000` value, cheat
input count), the next sprite tile, the object level mask, the block row/column counters, the wall/floor graphics
pointer and the two 16-byte CHR tile buffers at `$BD`/`$CD`. Of ~1,490 address-only RAM names, about 390 are used in
the code at all; about 200 of those are the music driver's per-voice copies (`$0065`-`$009C`, `$0120`-`$01BF`,
`$07BD`-`$07EC`), the natural next RAM pass. `$0772`-`$077F` hold the SW/SE exit states and the Z of the SW exit while
a room loads, but in play the pending changing-block write (PPU address `$0773`/`$0772`, 12 tiles from `$0774`), so they
need names that say both.

**RAM pass 2 (2026-12-05):** `18_ram_music_driver.txt`, 232 names: every per-voice variable of the music and sound
driver. Each voice runs its own copy of the driver code, so the copies were matched instruction by instruction to
pulse 1's to pair the variables (voice order: pulse 1, pulse 2, triangle, noise, sfx noise, sfx pulse 1). Roles: data
pointer, call stack (`con_se_cb_jsr`/`rts`, 3 levels at `$07BD`/`$07CF`), repeat start and count, note, period,
transpose, detune, fixed note length, ADSR or table volume envelope (`$0120`-`$0142`, `$01B1`-`$01BF`), release timing
(`con_se_cb_93`/`94`), trill (`con_se_cb_8C`), portamento (`8D`), duty (`8E`), vibrato (`8F`), the unused pitch attack
(`91`) and the last `$4003`-type write.

**Sound commands (2026-12-05):** `19_sound_commands.txt`, 106 names: the driver's data commands get the names of what
they do (`con_se_cb_repeat_start`/`repeat_end`, `fixed_length`, `transpose`, `detune`, `write_apu`,
`adsr_envelope`, `envelope_mode`, `trill`, `portamento`, `duty`, `vibrato`, `skip_transpose`, `volume_table`,
`release_min_length`, `release_before_end`; `$91`, the unused pitch attack, stays commented out), and so do their
handlers in each voice's copy. Noise and sfx noise use `$86`/`$87` to turn the noise mode bit
(`ram_0099_noise_mode`, `ram_009A_sfx_noise_mode`) on and off.

**RAM pass 3 (2026-12-05):** `20_ram_remaining.txt`, 16 names: the title screen's Start switch and wait, the pause
statistics (`ram_0334_stats_text` with the visited-rooms and percentage digits, also read by bank 1's "The end"
screen), the wall graphics pointer, the floor row bit and the shared work buffer at `$9D`. What is still address-only
is mostly temporaries (`$0D`-`$12`, `$22`-`$27`, ...), offsets into named arrays (`$0330` is a row of the solid map,
`$003B` an entry of the draw order) and RAM that holds different things at different times (`$0772`-`$077F`, `$DD`/`$DE`,
`$E5`), which are better explained by comments than by one name.

**Mesen labels (2026-12-05):** `_misc/tools/make_labels.py` assembles a temporary copy with ca65 `-g` / ld65
`--dbgfile` and writes `_solstice.mlb` in Mesen 2's label format: 2,520 PRG labels (`NesPrgRom:<offset>`, the bank
taken from the ld65 module that defines the label) and 1,676 RAM names (`NesInternalRam`). Mesen keeps one label per
name and one per address, so names that repeat across banks (address-style names, the `$FE00` block in every bank)
get a `_b00`..`_bFF` suffix and extra names at one address go into the label's comment. Every offset was checked
against the file offsets in bzk's listing. With `--rom` it first checks that the disassembly assembles to that ROM.
Loaded in Mesen 2 by the user (2026-12-06): it works.

**Song data (2026-12-06):** `21_song_data.txt`, 102 names: every part called with `con_se_cb_jsr` (`sub_84_*`),
jump target (`loc_88_*`), volume table (`off_92_*`) and sound-effect voice part (`_off022_*`) gets the song (or
effect) and voice that use it, found by following the references from each song's voice starts (e.g.
`sub_84_DB1D_story_noise`, `sub_84_E14B_gameplay_pulses`, `off_92_E1C5_gameplay_volume`). The logo and title songs
share all their parts (named `title`). The other address-only data labels are pointer-table targets named by
table and index (`_off010` tilemaps, `_off011` item texts, `_off013` scene sprite frames, `_off014` item pictures in
bank 2; `_off015` sprite frames in bank 1; `_off006`-`_off009` in bank 0).

**Comments pass (2026-12-06):** our comments start with `;;` (bzk's notes are `; bzk` or plain `;`). Each bank file
starts with an overview (bank 0 with a map of its sections by address), bank 0 has a header comment before each
section (main loop, pause map, items, objects, movement, room loader, solid map, PPU/NMI, random/demos, screens),
the `$FE00` block explains the shared bank-switch and NMI entry, and `bank_ram.inc` starts with a RAM map and notes
the RAM at `$0772`-`$077F` that has two uses. `22_main_loop.txt` names `loc_884A_main_loop`. ROM unchanged.

**Pointer-table data (2026-12-06):** `23_pointer_table_data.txt`, 450 names: every `_offNNN_ADDR_II` label keeps
its table, address and index and gets what the entry is: demos by starting room, floor / block / wall graphics and
wall tile sets by the editor's names, cut-scene screens, palettes, portraits and CHR, the pause-screen tilemaps
(staff, lives, keys, item pictures, presents screen), item texts and pictures, title credit pages, scene sprites, and
the 133 object sprite frames (`tbl_C040_sprite_frame_lo`). The frames were identified by drawing them: 16 x 24 pixels
in 3 rows of four 8-byte streams; walking frames are base + direction x 2 or x 3. No address-only `_off` labels remain.

**Branch and jump labels (2026-12-06):** `24_bank0_branches.txt` (339) and `25_other_branches.txt` (259) name every
remaining `bra_XXXX`, `loc_XXXX` and `sub_XXXX` by what happens there, keeping the address. The music driver's labels
are named by voice and role (`bra_C3E3_pulse_1_envelope`), matched across the six voice copies by their code. No
address-only code or data labels remain in the disassembly. ROM unchanged.
- **First, the labels the editor depends on** (needed by phase 2): every table and patch site the editor reads or
  writes, the room loader, special-block code, tile allocation, object/sprite tables. Most of this is already
  understood and written down in the editor's code and `_misc/documentation/`; this step moves that knowledge
  into the disassembly as names and comments.
- **Then by area,** one subsystem per pass, each pass a commit that still assembles to the original SHA-1:
  room loading & rendering → objects & collision → Shadax movement & physics → keys/detonators/teleporters →
  cut-scenes & text → title/pause/menus → music & sound (bank 2) → NMI/bank switching.
- **RAM:** name the variables per subsystem at the same time (`bank_ram.inc`; ~1,600 are address-only).
- **Tooling:** `_misc/tools/rename_labels.py` (whole-word, refuses collisions, assembles before and after and
  writes only if the ROM is identical; `--also` updates docs and editor sources); one rename list per batch in
  `_misc/tools/renames/`; the `.nl` files for FCEUX come from `preparations.lua` as now (Mesen labels
  could be added).
- Keep `bzk` comments; mark our comments so they can be told apart.

### Recommended order
Phase 0 → phase 1 (rooms, then routes, then tables, then patches) → phase 3's first step (editor labels) →
phase 2 → the rest of phase 3, alongside the small editor items. Reasons:
- Phase 1 gives the most value soonest: edits stop living only in ROM files, and it is mostly mechanical because
  every encoder already exists and the check (assemble = editor's ROM) is exact.
- Phase 2 needs phase 1's exporter and stable table labels; doing it earlier would mean hard-coded addresses
  that break the first time code moves.
- Full documentation of the disassembly has no end; doing it last lets it run in the background without blocking
  anything, and the marker-based exporter means renames never break exports.

## 5. Tools needed

| Purpose | Tool |
|---|---|
| Editor language/UI (recommended) | C++17, **SDL2 + Dear ImGui (docking)**, CMake — native, fast emulator, one binary on Win/Linux/Mac |
| Alternatives | Rust + egui/eframe; C# + Avalonia; (Python + PySide6 is quicker to write but too slow for play-testing) |
| Libraries | nlohmann/json (project files), stb_image_write (exports), tinyfiledialogs or ImGui file dialog |
| Assembler | cc65 suite (ca65/ld65) — present for Windows; install `cc65` package on Linux/macOS; Lua 5.3 for `preparations.lua` |
| Reference / debugging | FCEUX (present) with Lua scripts for room-warp and screenshot capture; Mesen as a second debugger |
| Research scripts | Python 3 (present) |
| Version control | Git — two repositories (root disassembly + docs, `editor/`), first commits 2026-12-05 |
| CI (optional) | GitHub Actions matrix build for the three OSes |

## 6. Research notes kept from the milestone log

- **Room-entry hook:** bank 0 `$8E3A`; the renderer boots once (~0.7 s), snapshots there, sets `ram_current_room`
  ($15), swaps in the edited PRG and runs the loader; the capture is 4 frames after the screen turns on (sprites
  are placed 3 frames late).
- **Projection** (bank 0 `sub_ACA8_block_screen_position`): `col = 2(lo−hi) + tbl_C0FA_room_origin_column[size]`, `row = lo+hi + tbl_C113_room_origin_row[size] − z + 4`;
  object box `x = 8C+9+8(lo−hi)`, `y = 8R+28+4(lo+hi)−8z`.
- **Tile solver:** the game passes each composited special-block tile (and disappearing blocks' after-tiles and
  priorities) to the empty helper `sub_inc_0x007F0B_bank_3_no_op` (`$FEFB`, called from `$A854/$A882/$A9A9/$AB64`) just before
  reading the stored byte; trapping it reproduces all 297 originals, but only with key-locked exits revealed (the
  renderer's private copy patches the exit-reveal table `$9D42` to status `$01`). Tile counter `ram_0000_t04` from
  `$81`, allocation `sub_AC01_allocate_chr_tile`, overflow check at `$A81B`; 127 block tiles (`$81–$FF`) per room.
- **Key-locked front exits** allocate 4 threshold tiles (`sub_AA64_SW_SE_exit_tiles`) between normal and special blocks; the
  "stable tiles" fix keeps the counter in step (`GAME_CODE_CHANGES.md`).
- **Manual-tile check:** trap at `sub_AB4F_build_block_tile` + probe up to `$AB5D`, built tile in RAM `$BD–$CC`.
- **For the ASM export:** trigger staff-check operands are at bank 0 `$9CEA`/`$9CEF`/`$9D81`; climber routes are
  `_off016_E66C_00` … `tbl_E65A_climber_route_hi` in `bank_FF.asm` (shared routes point at one label); room data written with
  `con_obj_id_*` names needs the "(unused)" constants in `bank_val.inc` uncommented.
- **Object byte 3's direction bits** (resolved 2026-12-15): bits 4-5 are the starting direction, bits 6-7 are ignored
  (`OBJECTS.md`, "The direction nibble").
- **Room IDs above `$FC`** (resolved 2026-12-15): not usable as the game is. `$FD` works once the pointer tables are moved
  and two pause map bytes changed; `$FE` is the ending; `$FF` plays but breaks the pause map and cannot have rules. So 254
  rooms at most without rewriting the 8-bit room ID (`_misc/documentation/expanded rom.txt`, "More rooms"). The editor
  does not offer this.
