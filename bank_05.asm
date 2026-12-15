;; Bank 5 (expanded 256 KB ROM only, EXPANDED_ROM = 1 in bank_val.inc): the key and credit pictures, moved here from bank 3
;; to the same addresses (bank 2's ofs_out_0x01258C_19_draw_item_picture reads them with this bank's number), so bank 3 has
;; room for more room data. The rest is free space.
;; Like every bank, it has the $FE00-$FFF9 block and the vectors: AxROM can power up in any bank, and the NMI or a
;; bank switch can happen while this bank is mapped. Code here is reached through sub_inc_0x007E36_prg_bankswitch.

.segment "BANK_05"
.include "copy_bank_ram.inc"
.include "copy_bank_val.inc"
.org $8000  ; for listing file
; 0x028010-0x03000F

.export tbl_0x01E6F4_key_icon
.export tbl_0x01F154_credit_icon



    .res $66E4, $FF    ;; free ($8000-$E6E3)



tbl_0x01E6F4_key_icon:
    .incbin "incbin/chr/FF___E6E4_F143.chr"



tbl_0x01F154_credit_icon:
    .incbin "incbin/chr/FF___F144_FDFF.chr"
;; the picture loader reads $DB tiles (to $FEF3): past $FDFF it gets the $FE00 block, the same bytes as in bank 3



.out .sprintf("Free bytes in bank 05: 0x%04X [%d]", ($FE00 - *), ($FE00 - *))



.segment "BANK_05_i"
;; .org: the code above is assembled at absolute addresses (.org $8000), and that carries into this segment. The
;; original banks fill up to $FE00 exactly, so they need no .org here.
.org $FE00
con_include_bank = $05
.include "copy_bank___FE00_FFF9.asm"



.segment "VECTORS_05"
    .word ram_jmp_xxxx
    .word vec_inc_0x007E10_RESET
    .word $FE26 ; this game doesn't use IRQ
