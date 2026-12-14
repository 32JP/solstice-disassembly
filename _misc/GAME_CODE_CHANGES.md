# Changes to the original game code

This file lists every change the level editor makes to Solstice's **game code** (as opposed to room
data). Keep it up to date whenever a patch is added, changed or removed.

- Room data edits (bank 3 / `bank_FF.asm` room region) are *not* listed here.
- **Expanded 256 KB ROM** (`EXPANDED_ROM = 1`, `_misc/documentation/expanded rom.txt`): so far it adds banks 4-7
  (each `$FF` + the `$FE00-$FFF9` block + vectors) and sets header byte 4 to `$10`; banks 0-3 are unchanged. Code
  moved into bank 4 in later phases gets its own entries in the table below.
- Game **data tables** the editor rewrites outside the room region (no code changes):
  credit checkpoints `tbl_9674_credit_checkpoints` (bank 0, follows placed credits) and wall-climber routes
  `tbl_E648_climber_route_lo`/`tbl_E65A_climber_route_hi` + route data `$E66C-$E6E3` (bank 3, repacked when routes are edited),
  and the key/detonator tables `tbl_9D42_exit_rules` (exits, `$9D42-$9D6E`, 11 entries) and `tbl_9DD3_object_rules`
  (objects, `$9DD3-$9DF7`, 9 entries) in bank 0 (Room/Objects tab "Hidden exits"/"Hidden objects";
  unused entries after the `$FF` end mark are filled with `$FF`).
  Gameplay demos: rooms `tbl_BAB2`, exits `tbl_BAB9_demo_entry_exit`, pointers `tbl_BAC0_demo_input_lo`/`tbl_BAC7_demo_input_hi` and the input
  commands `$BACE-$BB9F` (bank 0, repacked from the start, unused bytes filled with `$FF`; Tools > Gameplay demos).
  In-game text (Tools > Edit text; formats in `documentation/in-game text.txt`):
  bank 1 cut-scene text pointers `tbl_87B2_cutscene_text_lo`/`tbl_87BC_cutscene_text_hi` entries 1-9 and the texts `$87C6-$8A91` (repacked
  in their original order), the portrait palettes' text & border colours (`_off003_8AD7`/`8AF7`/`8B17`/`8B37`,
  bytes 5-7), the "The end" screen `tbl_BDBF_the_end_screen_text` (`$BDBF-$BE15`) and the ending credits `$BE76-$C03F`; bank 0
  palettes `tbl_BC70_the_end_palette` (ending) and `tbl_BC90_title_palette_2` (title credits); bank 2 the hidden message `$8000-$806F`, the
  staff message `tbl_8786_staff_pieces_text` (`$8786-$87D9`), title credit pointers `tbl_A635_title_credits_lo`/`tbl_A639_title_credits_hi` entries 0-2 and
  pages `$A63D-$A785` (packed against `$A786`, page 2 first), game over `tbl_A7D5` (`$A7D5-$A81D`), continue
  `tbl_A85E_continue_text` (`$A85E-$A895`), big picture text pointers `tbl_AA8A`/`tbl_AABD` and texts `$AAF0-$AB87`, and the
  big picture palettes (16 bytes after each block's 25 attribute bytes, `$A942-$AA89`). Fixed-size texts are
  padded with `$FF`.
  Extras (Tools > Extras; addresses in `documentation/extras.txt`): bank 0 palettes `tbl_B7D9_palette_1` (only
  Shadax's sprite palette is edited), `tbl_B7F9_palette_2` (pause menu), `tbl_86D5_intro_ending_room_palette` (intro & ending rooms),
  `tbl_BC30_presents_palette_before` and `tbl_BC50_presents_palette_after` (presents screen; `tbl_BC30_presents_palette_before` is also the game over and continue palette); bank 2 the
  presents screen tilemaps `_off010_B2E8_49_presents_company` (`$B2E8-$B317`) and `_off010_B318_4A_presents_word` (`$B318-$B31D`) and the cheat
  sequence `tbl_BC3F_cheat_combination` (`$BC3F`, up to 64 entries; unused entries up to `$BC7E` are `$FF`, which
  the original already has there).
- **Operands of existing instructions** the editor rewrites (values only, the code is unchanged):
  `CMP #room` at `$9D81` (5 staff pieces room, `sub_9D6F_hide_objects`), `CMP #room` at `$9CEA` and `CMP #exit` at
  `$9CEF` (6 staff pieces room and exit, `sub_9CE4_check_hidden_exit`), all bank 0. `$FF` as the room turns a check off
  (room IDs end at `$FC`). Tools > Extras: bank 0 `LDA #potions` at `$8D1A` (operand `$8D1B`, starting potions),
  `ADC #potions` at `$814B` (`$814C`, added after a continue and when all staff pieces are found), `LDA #lives` at
  `$8D45` (`$8D46`, starting lives) and `$812A` (`$812B`, lives after a continue); bank 2 `CMP #length` at `$BC1A`
  (`$BC1B`, cheat sequence length), `LDA #lives` at `$BC1E` (`$BC1F`) and `LDA #potions` at `$BC23` (`$BC24`), the
  cheat's lives and potions; bank 2 `LDA #` at `$B025`, `$B02A` and `$B034` in `ofs_out_0x013018_1B_load_presents_tiles` (operands
  `$B026` Y, `$B02B` tile, `$B035` X of the presents screen's sprite). The ASM export writes these values into the original instruction lines (in place).
- The editor's renderer patches its **emulator copy** only (never the saved ROM): `sub_9D6F_hide_objects` → `RTS` and
  `sub_9CE4_check_hidden_exit` → a stub hiding a chosen set of exits, to draw objects/exits that change state see-through.
- **In the disassembly** (File > Export to disassembly, `editor/src/core/asm_export.cpp`): each fix's code is an
  `.if FIX_<NAME>` block in `bank_00.asm` between `; @soledit begin fix_<id>_<n> at <file offsets>` / `; @soledit end ...`
  markers, with the fixed code (the ca65 source below, kept in `patches.cpp` as `asmBlocks`) and the original lines in
  `.else`. The switches are in `bank_val.inc` (`; @soledit begin fix_switches`): `FIX_KEY_EXIT_TILES`,
  `FIX_SPECIAL_TIMING`; 1 = fixed code, 0 = original code. The export assembles the result and checks it is the ROM
  the editor saves, so the ca65 source and the patch bytes cannot drift apart unnoticed. In fix #2 the fixed code's
  labels are `bra_8942_fix` / `bra_8965_fix` (the original lines keep `bra_8943_check_reload` etc.).
- Each patch is defined in `editor/src/core/patches.cpp` with its original and new bytes. The editor
  only applies a patch when every byte it touches still has the original value, so a modified
  disassembly is never overwritten blindly (Edit > Game fixes shows the state).
- Addresses are CPU addresses inside the given 32 KB PRG bank; "file offset" includes the 16-byte iNES header.

| # | Patch | Bank | Bytes changed | Applied | In disassembly |
|---|-------|------|---------------|---------|----------------|
| 1 | Stable tiles for key-locked exits | 0 (`bank_00.asm`) | 62 new + 12 at call sites | Automatically by the editor when a room needs it, or Edit > Game fixes | By File > Export to disassembly: `.if FIX_KEY_EXIT_TILES` blocks (5) |
| 2 | Special block check after the screen is back on | 0 (`bank_00.asm`) | 57 (reordered, `$8931-$8969`; version 2 since 2026-12-01) | Optional: Edit > Game fixes, or "Turn on the game fix" in the Special tab (can be turned off again) | By File > Export to disassembly: `.if FIX_SPECIAL_TIMING` block |

---

## 1. Stable tiles for key-locked exits

- **Patch id:** `key-exit-tiles` (`keyExitTilePatch()` in `editor/src/core/patches.cpp`)
- **Added:** 2026-11-21
- **Status:** written into the ROM by the editor on save when enabled; written into `bank_00.asm` by File > Export to
  disassembly (switch `FIX_KEY_EXIT_TILES` in `bank_val.inc`).

### Problem

While building a room, the loader allocates CHR tiles for blocks from a counter (`ram_0000_t04`,
starting at `$81`) in this order: normal blocks (`sub_A9E1_build_normal_blocks`), then the threshold graphics of the
SE/SW exits (`sub_AA64_SW_SE_exit_tiles`, 4 tiles per visible front exit), then special blocks (`sub_A826_build_special_blocks`).
Special blocks store fixed tile numbers in the room data.

When a key or detonator hides a SE/SW exit ("Keys and detonators" table `tbl_9D42_exit_rules`), the exit's 4
tiles are not allocated, so every special block's tiles land 4 numbers lower than the numbers in the
room data and are drawn with the wrong tiles. In the original game this garbles the teleporter in
room `$B2` until key `$D2` is picked up. Rooms with key-locked front exits: `$B2`, `$B0`, `$A6`,
`$EB`, `$45` (only `$B2` has special blocks). NW/NE exits are not affected.

### Fix

A hidden front exit is marked with `$FE` (instead of the usual `$FF` for "no exit") in
`ram_0772_SW_exit_state` (SW) / `ram_0774_SE_exit_state` (SE). The exit-graphics step then advances the tile counter by 4
without drawing, so tile numbers are the same whether the exit is open or closed. Both `$FE` and
`$FF` are negative, so every existing `BMI` check behaves as before; the values are only used during
the room build (`sub_8E09_start_room` clears the buffer afterwards).

### Bytes

| Bank 0 address | File offset | Original | Patched | Meaning |
|---|---|---|---|---|
| `$AA64` | `0x002A74` | `AD 72 07` (`LDA ram_0772_SW_exit_state`) | `20 D3 FC` (`JSR $FCD3`) | SW exit graphics step |
| `$AA92` | `0x002AA2` | `AD 74 07` (`LDA ram_0774_SE_exit_state`) | `20 E5 FC` (`JSR $FCE5`) | SE exit graphics step |
| `$AD0C` | `0x002D1C` | `20 E4 9C` (`JSR sub_9CE4_check_hidden_exit`) | `20 B9 FC` (`JSR $FCB9`) | SE exit visibility check |
| `$AD84` | `0x002D94` | `20 E4 9C` (`JSR sub_9CE4_check_hidden_exit`) | `20 C6 FC` (`JSR $FCC6`) | SW exit visibility check |
| `$FCB9-$FCF6` | `0x007CC9-0x007D06` | 62 × `FF` (unused) | new code below | |

`$FCB9-$FCFF` is unused (`$FF`) in the original bank 0; `$FCF7-$FCFF` stays free.

### New code (ca65 syntax, for the disassembly)

```asm
; Stable tiles for key-locked exits -- see _misc/GAME_CODE_CHANGES.md #1
; bank 0, $FCB9 (previously unused $FF bytes)

sub_FCB9_check_SE_exit:         ; replaces JSR sub_9CE4_check_hidden_exit at $AD0C
    JSR sub_9CE4_check_hidden_exit                ; Z = 1 if the exit is hidden
    BNE @done
    LDA #$FE                    ; hidden: remember it for sub_AA64_SW_SE_exit_tiles
    STA ram_0774_SE_exit_state
    LDA #$00                    ; Z = 1 again for the caller's BEQ
@done:
    RTS

sub_FCC6_check_SW_exit:         ; replaces JSR sub_9CE4_check_hidden_exit at $AD84
    JSR sub_9CE4_check_hidden_exit
    BNE @done
    LDA #$FE
    STA ram_0772_SW_exit_state
    LDA #$00
@done:
    RTS

sub_FCD3_SW_exit_tiles:         ; replaces LDA ram_0772_SW_exit_state at $AA64
    LDA ram_0772_SW_exit_state
    CMP #$FE
    BNE @done
    LDA ram_0000_t04            ; hidden exit: skip the 4 tiles it would have used
    CLC
    ADC #$04
    STA ram_0000_t04
@done:
    LDA ram_0772_SW_exit_state                ; same A and flags as the original LDA (for the BMI after it)
    RTS

sub_FCE5_SE_exit_tiles:         ; replaces LDA ram_0774_SE_exit_state at $AA92
    LDA ram_0774_SE_exit_state
    CMP #$FE
    BNE @done
    LDA ram_0000_t04
    CLC
    ADC #$04
    STA ram_0000_t04
@done:
    LDA ram_0774_SE_exit_state
    RTS
```

Call sites in `bank_00.asm`: `JSR sub_9CE4_check_hidden_exit` -> `JSR sub_FCB9_check_SE_exit` at `$AD0C` and
`JSR sub_FCC6_check_SW_exit` at `$AD84`; `LDA ram_0772_SW_exit_state` -> `JSR sub_FCD3_SW_exit_tiles` at `$AA64`;
`LDA ram_0774_SE_exit_state` -> `JSR sub_FCE5_SE_exit_tiles` at `$AA92`. All replacements are 3 bytes, so no
other code moves.

### Verification

`editor/tests/tile_solver_test.cpp` (section 8): with the patch, all 253 rooms render identically
to the unpatched game with key-locked exits both open and closed, except room `$B2` with its exit
closed, whose teleporter is now drawn correctly; the tile counter before the special blocks is the
same in both states for every key-locked room.

---

## 2. Special block check after the screen is back on

- **Patch id:** `special-check-timing` (`specialTimingPatch()` in `editor/src/core/patches.cpp`)
- **Added:** 2026-11-30; **changed** 2026-12-01 (version 2, see "History" below)
- **Status:** optional; written into the ROM by the editor on save when enabled, and the original
  bytes are written back when it is turned off again. Written into `bank_00.asm` by File > Export to disassembly
  (switch `FIX_SPECIAL_TIMING` in `bank_val.inc`).

### Problem

The main loop runs at 30 fps. In its first frame (bank 0 `$8890`-`$896A`) it waits for the sprite 0
hit just below the room (`$8916`), turns rendering off (`$8922`) and, while the screen is blank, runs
`sub_B979_write_sprite_chr`, copies and hides sprites, then the special block check for Shadax and its effect
(`sub_9482_special_block_check`: bank 3 `con_bsw_find_special_block` walks the special block list until it finds his block, about 115
cycles per block before it; an escalator then moves him), and the death / teleport step
(`sub_9694_check_death_or_teleport`). Only then does it turn rendering back on with `$2006` = `$2340` (`$8959-$8969`).

All that has to finish before the NMI at line 241 (about 4,500-5,200 cycles after the sprite 0 hit,
depending on the room's graphics under the sprite). With Shadax on an escalator late in the list,
or dying on one, it does not: rendering comes back on in the next frame with `$2006` pointing into
the middle of the screen, so the room jumps, garbage sprites appear and the game loses a frame.
Details and measurements: `documentation/special block limits.txt`.

### Fix

Turn rendering back on before the special block check, then run the check and the death /
teleport step. Nothing after `$896A` needs them earlier: the main loop waits for the next NMI there
anyway, and the next stretch with the screen off (after the second frame's sprite 0 hit, `$8992`)
is far away.

The bonus / detonator flag write in the same bytes (`ram_079C_picked_bonus` -> `con_bsw_set_bonus_picked_flag`,
bank 2 `$8065`) **stays before** rendering is turned on: the flags are bits in CHR-RAM (`$1FC8+`) read
and written through `$2006/$2007`, and a real PPU breaks `$2007` accesses while it renders.

The 57 bytes are three pieces, reordered from check, bonus, on to **bonus, on, check**:

- *check* (23 bytes): `sub_9482_special_block_check`, `sub_9694_check_death_or_teleport`, `JMP loc_87F4_reload_room`. Its two branches stay inside it; its
  final `BCC +3` now lands on `$896A` (the wait for the NMI) instead of on *bonus*.
  `JMP loc_87F4_reload_room` (a room reload after dying or teleporting) starts with `sub_B6A7`, which waits for the
  NMI that turns rendering off.
- *bonus* (17 bytes): its `BEQ +12` skips to the next piece, which is now *on*.
- *on* (17 bytes): `$2006` = `$2340`, `$2001` = `ram_for_2001 & $EF`. `STA $2001` moves from `$8967` to `$8950`.

### Bytes

| Bank 0 address | File offset | Original | Patched |
|---|---|---|---|
| `$8931-$8969` | `0x000941-0x000979` | `A9 00 85 46 A2 00 20 82 94 18 AD 99 07 F0 03 20 94 96 90 03 4C F4 87` `AD 9C 07 F0 0C 38 E9 C0 20 26 FE 36 A9 00 8D 9C 07` `A9 23 8D 06 20 A9 40 8D 06 20 A5 FE 29 EF 8D 01 20` | `AD 9C 07 F0 0C 38 E9 C0 20 26 FE 36 A9 00 8D 9C 07` `A9 23 8D 06 20 A9 40 8D 06 20 A5 FE 29 EF 8D 01 20` `A9 00 85 46 A2 00 20 82 94 18 AD 99 07 F0 03 20 94 96 90 03 4C F4 87` |

### New code (ca65 syntax, for the disassembly)

```asm
; Special block check after the screen is back on -- see _misc/GAME_CODE_CHANGES.md #2
; bank 0, $8931 (after INC ram_07B7_sprite_chr_ready at $892E); same instructions, new order
    LDA ram_079C_picked_bonus                ; was at $8948: bonus/detonator flag (uses $2007),
    BEQ bra_8942                ;   still with the screen off
    SEC
    SBC #$C0
    JSR sub_inc_0x007E36_prg_bankswitch
    .byte con_bsw_set_bonus_picked_flag
    LDA #$00
    STA ram_079C_picked_bonus
bra_8942:
    LDA #> $2340                ; was at $8959: rendering back on
    STA $2006
    LDA #< $2340
    STA $2006
    LDA ram_for_2001
    AND #$EF
    STA $2001
    LDA #$00                    ; was at $8931: now runs with the screen on
    STA ram_0046_sprite_chr_addr_lo
    LDX #$00
    JSR sub_9482_special_block_check                ; special block check for Shadax + its effect (no PPU access)
    CLC
    LDA ram_0799_death_or_teleport
    BEQ bra_8965
    JSR sub_9694_check_death_or_teleport                ; dying / teleporting (no PPU access)
bra_8965:
    BCC bra_896A_infinite_loop
    JMP loc_87F4_reload_room
bra_896A_infinite_loop:         ; unchanged from here
```

### Verification

`editor/tests/special_limits_test.cpp`: a copy of a user's room (7x7, 16 escalators on the
checkerboard). Without the patch, Shadax on the 16th escalator keeps the screen off for up to 7,693
cycles and the picture shifts in 37 of 56 main-loop passes; with 3 trolls 5 of the 16 escalators
cause it. With the patch: none of the 16 (with or without trolls), the longest screen-off stretch is
2,769 cycles (the second frame's fixed work), and the main loop keeps all 75 passes in 150 frames
(30 fps). The gameplay demo, teleporter and object tests also pass on a patched ROM (the recorded
demos follow the same paths, so the game logic is unchanged).

PPU access: the editor's emulator counts `$2007` reads/writes while rendering is on (`PpuState::busyAccesses`;
it performs them anyway, like FCEUX, where a real PPU corrupts them). With a detonator triggered while
Shadax rides the 16th escalator, the flag bit is set and there are 0 such accesses with and without the
patch (version 1 had 3, at bank 2 `$8065-$8074`). Over 12,000 frames of the title screen's gameplay
demos the count is the same with and without the patch.

### History

- **Version 1** (2026-11-30): moved only the last 17 bytes (*on*) to the front, so the bonus /
  detonator flag write ran with rendering on. FCEUX 2.6.6 / 2.8.0 allow that; on a real Famicom
  (EverDrive N8 Pro) and in puNES v0.111 detonators stopped working (the flag never set, hidden exits
  never opened, the detonator not triggered when re-entering the room) and the walls / background got
  garbage, because the `$2007` accesses during rendering hit the wrong VRAM addresses. Reported by the
  user 2026-12-01. Version 1 bytes: `A9 23 8D 06 20 A9 40 8D 06 20 A5 FE 29 EF 8D 01 20` followed by the
  original first 40 bytes. The editor recognises a ROM saved with version 1 (`specialTimingPatchV1()`),
  restores those bytes and turns version 2 on; saving writes version 2.
- **Version 2** (2026-12-01): the current bytes above. Confirmed by the user 2026-12-01 on a real Famicom
  (EverDrive N8 Pro) and in puNES v0.111: detonators and escalators both work, and a ROM saved with version 1
  upgraded to version 2 in the editor works too.

---

## Not code changes (for reference)

- **Exit reveal in the editor's emulator:** to render and number tiles the way the original data was
  made, the editor sets the status byte of every `tbl_9D42_exit_rules` entry to `$01` in its *private emulator
  copy* of the ROM. This never reaches a saved ROM.
- **Shadax hidden in the editor:** outside room `$00` the renderer clears Shadax's object ID (`ram $073C`,
  slot 0) in its emulator while the captured frames run, so the game does not draw him. RAM only; never saved.
- **Block tile numbers:** derived by trapping the game's empty helper `sub_inc_0x007F0B_bank_3_no_op` ($FEFB) in the
  emulator; this changes room data only, not code.
- **Clear all room data:** changes data and two operands, no instructions. Bank 0: `tbl_9D42_exit_rules` and `tbl_9DD3_object_rules`
  filled with `$FF` (no rules), staff check room operands at `$9D81` and `$9CEA` set to `$FF` (never matches), demo
  tables at `$BAB2`-`$BACD` (room `$00`, exit `$01`, one pointer per demo) and input data from `$BACE`
  (`FE 01 FE 40 FF` x 7, rest `$FF`), teleporter table `tbl_9564_teleporter_pairs` (`$9564`-`$957C`) filled with `$FF` (no pairs; the teleporter table window also rewrites these bytes, data only). Bank 3: room pointers and room data below `$E56F`, climber route
  pointers/data `$E648`-`$E6E3` (each route just `$FF`).
