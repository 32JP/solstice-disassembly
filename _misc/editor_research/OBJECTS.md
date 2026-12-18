# Objects: how they work (research notes)

Findings from the disassembly (`bank_00.asm` object/enemy handlers, `bank_FF.asm` climber routes) and
from running every object in the editor's emulator. Object IDs and names: `bank_val.inc`.

## Room data → game coordinates

Object entry: `id, XY, dirZ, colour1, colour2` (`sub_9AB4_prepare_room_object`, bank 0):

| Field | Game value |
|---|---|
| X (`ram_pos_X_obj`) | high nibble of XY × 8 + 12 (half-block steps; 16 = one block) |
| Y (`ram_pos_Y_obj`) | low nibble of XY × 8 + 12 |
| Z (`ram_pos_Z_obj`) | low nibble of dirZ × 8 + 8 (one nibble = one block level = 8 px) |
| direction | high nibble of dirZ (only bits 0-1 matter): 0 = SE (+low nibble), 1 = SW (+high nibble), 2 = NW, 3 = NE |

Per-object tables indexed by ID-1 (IDs `$01-$41`): `tbl_9C21_climber_route` (initial `ram_0750`, used as route index by
climbers and as a timer otherwise), `tbl_9C62` (animation), `tbl_9BE0` (flags), `tbl_9CA3_object_height` (`ram_0041_obj_height`).
Every placeable object was tested in an empty room: all load and show their sprites (graphics are not
room-specific).

### The direction nibble (high nibble of byte 3)

It is the direction the object starts with, stored in `ram_obj_direction_1` as nibble + `$80` (`$9B45`):

- **Bits 4-5 of the byte (`$10`/`$20`)**: the direction 0-3. Walkers start with it (and it picks their picture), and
  climbers also use it to choose the first route entry. Random walkers, chasers and turning trolls replace it as soon as
  they pick a new direction. Up/down movers, items, pick-up blocks and detonators overwrite it with "not moving" (`$80`).
- **Bits 6-7 (`$40`/`$80`)**: ignored. They land in `$04`/`$08` of `ram_obj_direction_1`, and all code that uses the
  direction masks it with `$03`. The original rooms never set them.
- The other bits of `ram_obj_direction_1` are set by the game, not by the room data: `$80` not moving, `$40` standing on
  an object, `$20` something stands on it (detonators and sinking blocks check it).
- **Blasting bomb `$25`**: never moves, but its direction is not cleared, so `sub_997E_carry_and_push_objects` treats it
  as walking that way and carries what lies on it: a pick-up block dropped on it slides off in the bomb's direction
  (checked in the emulator for all four). The original bombs (rooms `$45` and `$D2`) have direction 0, SE.

## Movement types (handlers `tbl_9EA3/9EE5`)

| Type | IDs | Behaviour |
|---|---|---|
| Random | `$04 $05 $0A $0B $26 $2F $32 $35` | Walks in a random direction for a random time (7-22 frames), new direction when blocked |
| Random on wall | `$03` | Walks straight; picks a random direction only when blocked |
| Turns clockwise | `$01` | Walks straight; when blocked turns to direction+1 (SE→SW→NW→NE) |
| Turns counter-clockwise | `$02` | Same, direction-1 |
| Back and forth | `$0C $0D $0E $27 $30 $33 $36`, platforms `$06 $1A` | Walks in its room-data direction, reverses when blocked |
| Chases player | `$0F $10 $11 $12 $28 $31 $34 $37` | Every 10 frames turns towards the player along the longer axis |
| Wall climber (route) | see below | Follows a fixed waypoint route, climbs walls/blocks in its way |
| Up/down mover | spike balls `$14 $15 $17 $18 $19`, blocks `$08 $16 $24` | Moves between two Z limits (below), ignores direction |
| Falls when stood on | `$07` (block), `$09` (unused: back-and-forth platform) | Sinks while the player stands on it, disappears below Z 7 |
| Pushable | `$13` crystal ball, `$1B` (same, snaps to a block level first) | Moves when pushed |
| Spins in place | `$25` blasting bomb | Animation only, but carries objects on it in its direction (above) |
| Detonators | `$29/$2B/$2D` (+ triggered `$2A/$2C/$2E`) | Static; tied to the key/detonator tables |

### Up/down movers (`$A046`): Z limits

The values of the original game. Tools > Edit objects changes those of the spike balls, what hats and potions are, and
climbers' graphics (`../documentation/object edits.txt`).

| ID | Bottom Z | Top Z | Range |
|---|---|---|---|
| `$14` spike ball | `$10` (16) | `$24` (36) | 2.5 levels |
| `$15` spike ball | `$20` (32) | `$38` (56) | 3 levels |
| `$17` spike ball | `$10` (16) | `$20` (32) | 2 levels |
| `$18` spike ball | `$20` (32) | `$30` (48) | 2 levels |
| `$19` spike ball | `$30` (48) | `$40` (64) | 2 levels |
| `$08` block | `$08` (8) | `$40` (64) | 7 levels |
| `$16` block | `$08` (8) | `$2C` (44) | 4.5 levels |
| `$24` block | `$14` (20) | `$2C` (44) | 3 levels |

So `$18` and `$19` are not duplicates: same graphics and code, but `$19` moves one level (16 units) higher
than `$18`. A mover placed outside its range first travels into it.

### Wall climbers: why some are "room XX only" / "odd"

All climbers share four handlers (`$9FDA` spider, `$9FE0` troll, `$9FE6` ghost, `$9FEC` skeleton). The only
difference between IDs is `tbl_9C21_climber_route`, which selects one of 18 **waypoint routes** in bank FF
(`tbl_E648/E65A`, data at `$E66C-$E6E3`, code `ofs_out_0x01E602_1A_climber_route_step`). A route entry is
`direction (bits 6-5) | coordinate/4 (bits 4-0)`: the object walks in that direction until its X (SW/NE)
or Y (SE/NW) equals the coordinate, then takes the next entry; `$FF` loops back. When it is blocked it
climbs (Z+1).

The coordinates are absolute, made for the layout of the room each climber is used in. Placed anywhere
else, the object turns at the wrong spots or never reaches its next waypoint and keeps walking/climbing
into a wall - the "odd" behaviour. In their original rooms all of them work, including the ones
documented as "odd":

| ID | Kind | Route | Used in (original) |
|---|---|---|---|
| `$1C` | Troll | `$00` | `$8A` |
| `$1D` | Ghost | `$01` | `$AC` |
| `$1E` | Skeleton | `$02` | `$AC` |
| `$1F` | Troll | `$03` | `$A4` |
| `$20` | Ghost | `$04` | `$BF` |
| `$21` | Skeleton | `$05` | `$BF` |
| `$22` | Skeleton | `$06` | `$07`, `$B9` |
| `$23` | Ghost | `$07` (same data as `$05`) | `$B1`, `$C5` |
| `$38` | Troll | `$08` | `$CE` |
| `$39` | Troll | `$09` | `$05` |
| `$3A` | Troll | `$0A` | `$05` |
| `$3B` | Ghost | `$0B` | `$23` |
| `$3C` | Ghost | `$0C` | `$3A` |
| `$3D` | Ghost | `$0D` | `$F4` |
| `$3E` | Skeleton | `$0E` | `$F7` |
| `$3F` | Skeleton | `$0F` (same data as `$0E`) | `$F7` |
| `$40` | Spider | `$10` | `$DD` |
| `$41` | Ghost | `$11` | `$3B` |

Exact behaviour (`$E5F2`): the handler keeps the current entry index (`ram_0764`). Each frame it skips
forward to the first entry whose direction equals the object's current direction; when the object's X
(SW/NE) or Y (SE/NW), `AND #$FC`, equals that entry's value, it moves to the next entry (`$FF`: entry 0)
and takes that entry's direction. So the first entry used is the first one with the object's room-data
direction, and entry *i*'s value is where the climber turns into entry *i+1*'s direction.

Each step (one handler run) first does that turn check and then moves 2 pixels, so:
- walking towards smaller coordinates the turn happens at value + 2 (the first even position whose
  `AND #$FC` equals the value), walking towards larger ones at the value itself;
- the starting position is checked before the first step, but after a turn the climber always moves
  once before the next check (a climber placed exactly on a turning point turns once, then walks on).

Height (`$9FEF`): when the move is blocked (`sub_A37C_move_object`, carry clear) the climber does not move but
`INC`s its Z, so it climbs straight up a block face 1 pixel per step until the way is clear. After a
successful move it falls (`sub_A4EF_object_gravity`) when nothing is under it, accelerating (`ram_gravity_hi` -= 10 per
step, at most -100; 10 additions to `ram_gravity_lo` per step, one pixel down per borrow), so it walks
off block edges in a curve (drops 0, 1, 1, 2, 2, 2, 3... pixels per step).

Collision uses the room's collision map at `$0300` (16x16 cells of 8 pixels, one bit per Z level).
In editor terms an object at game X/Y covers `[X-8, X)` x `[Y-8, Y)`, a block cell n covers
`[16n, 16n+16)` and block level b covers game Z `[8b+8, 8b+16)`. Climbers are 3 levels tall (`tbl_9CA3_object_height`
= `$17` -> `tbl_A549_height_level_mask` = `$07`); from Z `$38` up only level 6 is tested (`sub_A54C_object_level_mask`). They stand on
something only at whole levels below Z `$40` (`sub_A6EF_check_solid_below`). Disappearing special blocks are solid for
them; appearing blocks are not there yet.

The editor follows these rules to draw routes at the right height (`followClimberTerrain`), and the
test `climbers_match_game` (`soltool climbcheck`) runs every room with climbers in the emulator and
compares the climbers' X/Y/Z each frame with the editor's model. All match except a few frames in the
middle of falls (`$3B`, `$CE`) and room `$A4`, where another object keeps pushing the climber back.
Other objects and Shadax also block climbers in the game; the editor ignores them.

Many entries marked unused in the code/data log are reached once a climber has run long enough (route
`$00` in room `$8A` uses all 18). The route data fills its 120 bytes exactly.

The editor draws a climber's route from its placed position (one colour per climber, chosen away from the
room's palette), and Edit route mode (R) lets you drag the turning points or edit the entries. Routes are
shared by every climber with the same route number (and route numbers sharing data: `$05`/`$07`,
`$0E`/`$0F`), so an edit applies in every room that uses it; the Objects tab lists those rooms.

### Other "only used in room XX" notes

- `$03` Troll (room `$18`), `$37` Leg monster (room `$56`): normal objects - the note only says where they
  appear. `$03` differs from `$04` only in choosing a new random direction when blocked instead of on a timer.
- `$1B` crystal ball (room `$E2`): like `$13`, but first snaps its Z to a whole block level.

## Credits

Credit checkpoints `tbl_9674_credit_checkpoints` (bank 0): 8 × `room, X, Y, Z`, where X/Y are the credit's game X/Y
(nibble × 8 + 12) and Z is Shadax's respawn height: `$18` on the floor, `$18 + 8 × (z + 1)` on top of a
block at level z (room `$A8`: block at z 4 → `$40`). The editor keeps this table in sync with placed credits.

## Items that should be unique

Hats `$C0-$CF`, magic boots `$D0`, potions `$DB-$EA`, staff pieces `$D5-$DA`: collecting one marks that ID as collected, so a
copy elsewhere disappears too. The original game uses this on purpose for Hat `$C2` in rooms `$36`, `$3E`
and `$3F`. Credits `$EB-$F2` must be unique (each has one checkpoint entry).

## Objects hidden by keys, detonators and the staff (`sub_9D6F_hide_objects`, bank 0)

Called from the room loader (`$A78E`) after the objects are loaded. The room's objects fill game slots
1..n in room-data order (`sub_9AB4`), and hiding a slot clears its object ID (`sub_9E92_remove_object`).

- Room `$E0` (operand of `CMP` at `$9D80`): every object is hidden until all five staff pieces
  (`ram_staff_pieces & $1F == $1F`) are collected.
- `tbl_9DD3_object_rules`, 4-byte entries `room, item, state, slot bits`, `$FF` ends. The item's collected state
  (`$00` not collected, `$FF` collected) is compared with `state`; on a match the slots in `slot bits`
  are hidden. Bit 0 = slot 1 (the room's first object), bit 1 = slot 2, bit 2 = slot 3. So `state $00`
  means "hidden until collected" and `$FF` "hidden once collected".
  Checked in the emulator: room `$0C` (key `$D1`, bits `$03`) hides its objects 1 and 2. The comment in
  `bank_00.asm` that lists `$03` as "slots 2 & 3" does not match the code.

- When the five pieces are collected, `sub_9D6F_hide_objects` returns at once for room `$E0`, so `tbl_9DD3_object_rules` is not
  used there.

## Exits hidden by keys, detonators and the staff (`sub_9CE4_check_hidden_exit`, bank 0)

Called once per wall exit with A = the exit's bit (`$01` SW, `$02` SE, `$04` NE, `$08` NW); returns
Z = 1 to hide it.

- Room `$F3` (operand of `CMP` at `$9CEA`): the exit given at `$9CEF` (`$08` = NW) is hidden until all
  six staff pieces (`ram_staff_pieces == $3F`) are collected. For that room the table below is not read.
- `tbl_9D42_exit_rules`, 4-byte entries `room, item, state, exit bit`, `$FF` ends (11 entries). The first entry of
  the room whose state matches the item's collected state decides: that exit is hidden, every other
  exit shown. So a room can have several rules, but only one is in effect at a time.

Items in both tables are bonus IDs (the code subtracts `$C0` and checks the "picked up" flag): keys
`$D1-$D4`, and the detonators: `$FE` = detonator #1 (objects `$29`/`$2A`), `$FF` = #2 (`$2B`/`$2C`),
`$FD` = #3 (`$2D`/`$2E`). A detonator room holds the detonator and its triggered version at the same
spot (triggered first); `tbl_9DD3_object_rules` hides the triggered one until the detonator is triggered and the
detonator after it.

The tables are directly followed by code (`sub_9D6F_hide_objects`, `sub_9DF8_update_objects`), so they cannot hold more entries
than the original 11 and 9.

## In the editor

- Room tab, Exits: "Hidden exits" (6 staff pieces check with its exit, key/detonator exit rules).
  Objects tab: "Hidden objects" (5 staff pieces check, key/detonator object rules with object
  checkboxes). Moving or removing a staff-piece check asks for confirmation, since only one room can
  have each. Rules follow their objects when objects are removed or reordered.
- Triggered detonators are not drawn and cannot be selected: adding a detonator adds its triggered
  detonator right before it with the two rules above, moving it moves both, removing it removes both.
- Objects and exits that change state are drawn half transparent (View > Hidden objects and exits):
  the renderer (emulator copy only) skips `sub_9D6F_hide_objects` and hides objects itself, and replaces
  `sub_9CE4_check_hidden_exit` with a stub to render the room once with those exits open and once closed. Hovering an
  object shows what changes it.
