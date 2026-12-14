;; Bank 4 (expanded 256 KB ROM only, EXPANDED_ROM = 1 in bank_val.inc): game tables that had no room to grow, and
;; the routines that read them, moved here from banks 0 and 3 (_misc/documentation/expanded rom.txt). Their old
;; entry points in bank 0 call them through the bank switch; the old code is $FF there now, and the old tables are
;; copies nothing reads.
;; Like every bank, it has the $FE00-$FFF9 block and the vectors: AxROM can power up in any bank, and the NMI or a
;; bank switch can happen while this bank is mapped.

.segment "BANK_04"
.include "copy_bank_ram.inc"
.include "copy_bank_val.inc"
.org $8000  ; for listing file
; 0x020010-0x02800F

.export sub_8000_bank_4_dispatch
.export ofs_816F_climber_route_step



sub_8000_bank_4_dispatch:
;; con_bsw_bank_4: runs the routine con_b4_* in Y; A reaches it unchanged (the bank switch keeps it in
;; ram_004A_bsw_save_A), X too.
    LDA tbl_8010_routine_hi,Y
    PHA
    LDA tbl_800B_routine_lo,Y
    PHA
    LDA ram_004A_bsw_save_A
    RTS



tbl_800B_routine_lo:
    .byte < ( sub_8015_check_hidden_exit - $01 )   ; con_b4_check_hidden_exit
    .byte < ( sub_8073_hide_objects - $01 )        ; con_b4_hide_objects
    .byte < ( sub_80E4_teleport - $01 )            ; con_b4_teleport
    .byte < ( sub_8129_start_demo - $01 )          ; con_b4_start_demo
    .byte < ( sub_8149_read_demo_command - $01 )   ; con_b4_read_demo_command
tbl_8010_routine_hi:
    .byte > ( sub_8015_check_hidden_exit - $01 )
    .byte > ( sub_8073_hide_objects - $01 )
    .byte > ( sub_80E4_teleport - $01 )
    .byte > ( sub_8129_start_demo - $01 )
    .byte > ( sub_8149_read_demo_command - $01 )



sub_8015_check_hidden_exit:
;; bank 0 sub_9CE4_check_hidden_exit, which saved the caller's Y in ram_0008_t04_save_Y before calling this.
; in
    ; A = exit bit (01 SW, 02 SE, 04 NE, 08 NW)
; out
    ; Z = 1: the exit is hidden
    PHA
    LDA ram_current_room
    CMP tbl_8400_staff_checks          ; 6 staff pieces: the room
    BNE bra_802F_check_exit_rules
    PLA
    CMP tbl_8400_staff_checks + $01    ; 6 staff pieces: the exit
    BNE bra_806E_exit_hidden
    LDA ram_staff_pieces
    CMP #$3F    ; all 6
    BEQ bra_806E_exit_hidden
    LDA #$00
    JMP loc_805D_return_result
bra_802F_check_exit_rules:
    LDA #< tbl_8200_exit_rules
    STA ram_0022_temp
    LDA #> tbl_8200_exit_rules
    STA ram_0023_temp
    LDY #$00
loc_8039_exit_rules_loop:
    LDA (ram_0022_temp),Y
    CMP #$FF
    BEQ bra_806D_FF
    CMP ram_current_room
    BNE bra_8062_room_does_not_match
    INY
    LDA (ram_0022_temp),Y
    SEC
    SBC #$C0
    JSR sub_inc_0x007E36_prg_bankswitch
    .byte con_bsw_check_if_bonus_was_picked
    PHA
    PLA
    BEQ bra_8053_match_rule
    LDA #$FF
bra_8053_match_rule:
    INY
    CMP (ram_0022_temp),Y
    BNE bra_8064_next_rule
    INY
    PLA
    SEC
    SBC (ram_0022_temp),Y
loc_805D_return_result:
    PHP
    LDY ram_0008_t04_save_Y
    PLP
    RTS
bra_8062_room_does_not_match:
    INY
    INY
bra_8064_next_rule:
    INY
    INY
    BNE bra_806A_exit_rules_next
    INC ram_0023_temp
bra_806A_exit_rules_next:
    JMP loc_8039_exit_rules_loop
bra_806D_FF:
    PLA
bra_806E_exit_hidden:
    LDY ram_0008_t04_save_Y
    LDA #$FF
    RTS



sub_8073_hide_objects:
;; bank 0 sub_9D6F_hide_objects, after its ram_076A_resume_room check.
    LDA #< tbl_8300_object_rules
    STA ram_0022_temp
    LDA #> tbl_8300_object_rules
    STA ram_0023_temp
    LDY #$00
    LDA ram_current_room
    CMP tbl_8400_staff_checks + $02    ; 5 staff pieces: every object of this room is hidden until then
    BNE bra_8093_next_object_rule
    LDA ram_staff_pieces
    AND #$1F
    CMP #$1F    ; 5 pieces
    BEQ bra_80D2_hide_objects_RTS
    LDY #$03
    LDA #$FF
    BNE bra_80B4_hide_slots    ; jmp
bra_8093_next_object_rule:
loc_8093_object_rules_loop:
    LDA (ram_0022_temp),Y
    CMP #$FF
    BEQ bra_80D2_hide_objects_RTS
    CMP ram_current_room
    BNE bra_80C7_object_room_does_not_match
    INY
    LDA (ram_0022_temp),Y
    SEC
    SBC #$C0
    JSR sub_inc_0x007E36_prg_bankswitch
    .byte con_bsw_check_if_bonus_was_picked
    TAX
    BEQ bra_80AC_object_match_rule
    LDA #$FF
bra_80AC_object_match_rule:
    INY
    CMP (ram_0022_temp),Y
    BNE bra_80C9_skip_object_rule
    INY
    LDA (ram_0022_temp),Y
bra_80B4_hide_slots:
    STA ram_000D_temp
    LDX #$01
bra_80B8_slot_loop:
    ROR ram_000D_temp
    BCC bra_80BF_next_slot
    JSR sub_80D3_remove_object
bra_80BF_next_slot:
    INX
    CPX #$04
    BNE bra_80B8_slot_loop
    DEY
    DEY
    DEY
bra_80C7_object_room_does_not_match:
    INY
    INY
bra_80C9_skip_object_rule:
    INY
    INY
    BNE bra_80CF_object_rules_next
    INC ram_0023_temp
bra_80CF_object_rules_next:
    JMP loc_8093_object_rules_loop
bra_80D2_hide_objects_RTS:
    RTS



sub_80D3_remove_object:
;; a copy of bank 0 sub_9E92_remove_object
    LDA #$00
    STA ram_obj_id,X
    STA ram_pos_X_obj,X
    STA ram_pos_Y_obj,X
    TXA
; * 10
    ASL
    ASL
    ASL
    ASL
    STA ram_pos_Z_obj,X
    RTS



sub_80E4_teleport:
;; bank 0 $951F (sub_9482_special_block_check, Shadax on a teleporter block)
; out
    ; C = 1: teleporting (destination set, ram_current_room changed)
    LDX #$00
bra_80E6_teleporter_loop:
    LDA ram_current_room
    CMP tbl_8410_teleporter_pairs,X
    BEQ bra_8100_go_to_second
    CMP tbl_8410_teleporter_pairs + $04,X
    BEQ bra_8105_set_destination
    TXA
    CLC
    ADC #$08
    TAX
    LDA tbl_8410_teleporter_pairs,X
    CMP #$FF
    BNE bra_80E6_teleporter_loop
    CLC
    RTS
bra_8100_go_to_second:
    TXA
    CLC
    ADC #$04
    TAX
bra_8105_set_destination:
    LDA tbl_8410_teleporter_pairs + $01,X
    STA ram_copy_pos_X_obj
    LDA tbl_8410_teleporter_pairs + $02,X
    STA ram_copy_pos_Y_obj
    LDA tbl_8410_teleporter_pairs + $03,X
    STA ram_copy_pos_Z_obj
    LDA #$00
    STA ram_0768_entry_exit
    STA ram_0769_restart_entry_exit
    LDA tbl_8410_teleporter_pairs,X
    STA ram_current_room
    INC ram_0799_death_or_teleport
    SEC
    RTS



sub_8129_start_demo:
;; bank 0 sub_BA8F_start_demo; bank 0 then goes on at bra_BC07_use_command
    LDX ram_07A2_demo_number
    LDA tbl_8510_demo_starting_room - $01,X
    STA ram_current_room
    LDA tbl_8517_demo_entry_exit - $01,X
    STA ram_0768_entry_exit
    STA ram_0769_restart_entry_exit
    LDA tbl_851E_demo_input_lo - $01,X
    STA ram_004D_t01_data
    LDA tbl_8525_demo_input_hi - $01,X
    STA ram_004D_t01_data + $01
    LDA #$00
    STA ram_07A5_demo_input_counter
;; falls through to the next routine (bank 0 had JMP loc_BBE2_read_demo_command)
sub_8149_read_demo_command:
;; bank 0 sub_BBE2_read_demo_command up to bra_BC07_use_command, where bank 0 goes on
; in
    ; ram_004D_t01_data
    LDY #$00
    LDA (ram_004D_t01_data),Y
    CMP #$FE
    BNE bra_815A_store_command
; FE
    INY
    LDA (ram_004D_t01_data),Y
    STA ram_07A5_demo_input_counter
    JMP loc_8163_next_command
bra_815A_store_command:
    STA ram_07A3_demo_command
    INY
    LDA (ram_004D_t01_data),Y
    STA ram_07A4_demo_wait_y
loc_8163_next_command:
    LDA ram_004D_t01_data
    CLC
    ADC #$02
    STA ram_004D_t01_data
    BCC bra_816E_demo_command_RTS
; if overflow
    INC ram_004D_t01_data + $01
bra_816E_demo_command_RTS:
    RTS



ofs_816F_climber_route_step:
;; bank 3 ofs_out_0x01E602_1A_climber_route_step (con_bsw_climber_route_step now maps bank 4)
    LDY ram_0750_obj_route_or_timer,X
    LDA tbl_8D30_climber_route_lo,Y
    STA ram_0026_temp
    LDA tbl_8D42_climber_route_hi,Y
    STA ram_0027_temp
    LDY ram_0764_obj_route_step,X
loc_817F_read_step:
    LDA (ram_0026_temp),Y
    ROL
    ROL
    ROL
    ROL
    AND #$03
    STA ram_000D_temp
    LDA ram_obj_direction_1,X
    AND #$03
    CMP ram_000D_temp
    BEQ bra_8196_same_direction
    INY
    JMP loc_817F_read_step
bra_8196_same_direction:
    LDA (ram_0026_temp),Y
    ASL
    ASL
    PHP
    AND #$7F
    STA ram_000D_temp
    LDA ram_pos_X_obj,X
    PLP
    BMI bra_81A6_compare_y
    LDA ram_pos_Y_obj,X
bra_81A6_compare_y:
    AND #$FC
    CMP ram_000D_temp
    BNE bra_81C4_climber_RTS
    INY
    LDA (ram_0026_temp),Y
    CMP #$FF
    BNE bra_81B7_restart_route
    LDY #$00
    LDA (ram_0026_temp),Y
bra_81B7_restart_route:
    ROL
    ROL
    ROL
    ROL
    AND #$03
    STA ram_obj_direction_1,X
    TYA
    STA ram_0764_obj_route_step,X
bra_81C4_climber_RTS:
    RTS



    .res $3B, $FF    ;; free ($81C5-$81FF); the tables start at $8200
; @soledit begin bank4_tables
;; Tables the editor writes (the next export replaces this text). Each has a fixed place and size: the code above
;; uses them where they are, and the space after each table's end mark is free for more entries.
tbl_8200_exit_rules:   ; room, item, state, exit bit; $FF ends the table
    .byte $B1, $D2, $00, $08
    .byte $B2, $D2, $00, $02
    .byte $A4, $D4, $00, $08
    .byte $B0, $D4, $00, $02
    .byte $A5, $D4, $00, $08
    .byte $A6, $D4, $00, $02
    .byte $EB, $D3, $00, $01
    .byte $D2, $FE, $00, $04
    .byte $45, $FF, $00, $02
    .byte $47, $FF, $00, $08
    .byte $F7, $FD, $00, $04
    .res $D4, $FF
tbl_8300_object_rules:   ; room, item, state, object slot bits; $FF ends the table
    .byte $E4, $FE, $00, $01
    .byte $E4, $FE, $FF, $02
    .byte $D2, $FE, $FF, $02
    .byte $0C, $D1, $00, $03
    .byte $46, $FF, $00, $01
    .byte $46, $FF, $FF, $02
    .byte $45, $FF, $FF, $01
    .byte $FA, $FD, $00, $01
    .byte $FA, $FD, $FF, $02
    .res $DC, $FF
tbl_8400_staff_checks:   ; 6 staff pieces: room, exit bit; 5 staff pieces: room ($FF = off)
    .byte $F3, $08, $E0
    .res $0D, $FF
tbl_8410_teleporter_pairs:   ; pairs of room, X, Y, Z; $FF ends the table
    .byte $B2, $1C, $1C, $10
    .byte $C3, $4E, $0C, $10
    .byte $7B, $0C, $0C, $10
    .byte $7C, $0C, $0C, $10
    .byte $ED, $0C, $0C, $10
    .byte $EE, $1C, $1C, $10
    .res $E8, $FF
tbl_8510_demo_starting_room:   ; demos 1-7 (demo 7 is never played)
    .byte $0A, $11, $70, $B8, $2B, $C5, $F7
tbl_8517_demo_entry_exit:   ; 1 SW, 2 SE, 4 NE, 8 NW
    .byte $08, $01, $08, $01, $08, $02, $01
tbl_851E_demo_input_lo:
    .byte $30, $57, $8C, $AB, $CA, $F3, $30
tbl_8525_demo_input_hi:
    .byte $85, $85, $85, $85, $85, $85, $85
    .res $04, $FF
tbl_8530_demo_input:   ; button or $FE wait, then distance/time; $FF ends a demo
    .byte $FE, $0A, $FE, $0A, $01, $2C, $04, $3C, $80, $3C, $04, $4C, $FE, $0A, $40, $4C
    .byte $08, $3C, $01, $4C, $08, $24, $80, $00, $08, $1C, $FE, $0A, $40, $00, $FE, $0A
    .byte $80, $00, $08, $0C, $FE, $14, $FF, $FE, $0A, $FE, $0A, $08, $5C, $FE, $0A, $80
    .byte $00, $01, $5C, $FE, $0C, $40, $00, $08, $3C, $80, $00, $08, $1C, $80, $00, $08
    .byte $10, $FE, $0A, $80, $00, $02, $4E, $FE, $0A, $04, $14, $40, $00, $08, $0A, $FE
    .byte $5C, $04, $10, $FE, $BE, $80, $00, $04, $18, $FE, $5A, $FF, $FE, $01, $FE, $0A
    .byte $01, $5C, $01, $5C, $01, $1C, $04, $5C, $04, $1C, $02, $00, $02, $0C, $80, $00
    .byte $08, $0C, $FE, $14, $40, $00, $FE, $14, $FE, $32, $FF, $FE, $01, $FE, $5A, $80
    .byte $00, $08, $0C, $FE, $01, $80, $00, $02, $2C, $FE, $03, $80, $00, $02, $1C, $FE
    .byte $64, $80, $00, $02, $0C, $04, $1C, $FE, $32, $FF, $FE, $01, $FE, $1E, $80, $00
    .byte $08, $0C, $FE, $0A, $80, $00, $01, $2C, $FE, $0A, $80, $00, $01, $4C, $FE, $0A
    .byte $80, $00, $01, $5C, $04, $1C, $FE, $1E, $01, $6C, $FE, $14, $80, $00, $01, $20
    .byte $FE, $4B, $FF, $FE, $01, $FE, $14, $02, $3C, $04, $3C, $02, $00, $FE, $01, $FE
    .byte $32
    .res $072F, $FF
tbl_8D30_climber_route_lo:   ; routes $00-$11
    .byte $54, $67, $70, $8C, $8F, $94, $99, $94, $9C
    .byte $A3, $A8, $B0, $B5, $BA, $BD, $BD, $C2, $C7
tbl_8D42_climber_route_hi:
    .byte $8D, $8D, $8D, $8D, $8D, $8D, $8D, $8D, $8D
    .byte $8D, $8D, $8D, $8D, $8D, $8D, $8D, $8D, $8D
tbl_8D54_climber_route_data:   ; bits 6-5 direction, 4-0 coordinate / 4; $FF ends a route
    .byte $17, $37, $47, $67, $17, $37, $47, $67, $17, $37, $47, $67, $1B, $57, $37, $47
    .byte $3B, $67, $FF, $33, $07, $43, $63, $1B, $33, $63, $43, $FF, $13, $33, $1B, $53
    .byte $6B, $43, $13, $33, $1B, $53, $6B, $43, $13, $33, $1B, $53, $6B, $43, $13, $33
    .byte $1B, $53, $6B, $47, $63, $2B, $43, $FF, $1B, $43, $FF, $33, $13, $63, $43, $FF
    .byte $0F, $2F, $47, $67, $FF, $37, $63, $FF, $0F, $27, $63, $43, $33, $63, $FF, $43
    .byte $63, $2B, $0F, $FF, $1B, $63, $57, $27, $1B, $2B, $53, $FF, $0B, $43, $2B, $63
    .byte $FF, $53, $73, $1B, $3B, $FF, $6B, $33, $FF, $13, $33, $4B, $6B, $FF, $47, $2F
    .byte $0F, $67, $FF, $0B, $2B, $43, $63
    .res $0135, $FF
; @soledit end bank4_tables

;; free space up to the $FE00 block
    .res $6F00, $FF



.segment "BANK_04_i"
;; .org: the code above is assembled at absolute addresses (.org $8000), and that carries into this segment. The
;; original banks fill up to $FE00 exactly, so they need no .org here.
.org $FE00
con_include_bank = $04
.include "copy_bank___FE00_FFF9.asm"



.segment "VECTORS_04"
    .word ram_jmp_xxxx
    .word vec_inc_0x007E10_RESET
    .word $FE26 ; this game doesn't use IRQ
