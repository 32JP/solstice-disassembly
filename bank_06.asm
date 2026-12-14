;; Bank 6 (expanded 256 KB ROM only, EXPANDED_ROM = 1 in bank_val.inc): free space.
;; Like every bank, it has the $FE00-$FFF9 block and the vectors: AxROM can power up in any bank, and the NMI or a
;; bank switch can happen while this bank is mapped. Code here is reached through sub_inc_0x007E36_prg_bankswitch.

.segment "BANK_06"
.include "copy_bank_ram.inc"
.include "copy_bank_val.inc"
.org $8000  ; for listing file
; 0x030010-0x03800F



.out .sprintf("Free bytes in bank 06: 0x%04X [%d]", ($FE00 - *), ($FE00 - *))



.segment "BANK_06_i"
;; .org: the code above is assembled at absolute addresses (.org $8000), and that carries into this segment. The
;; original banks fill up to $FE00 exactly, so they need no .org here.
.org $FE00
con_include_bank = $06
.include "copy_bank___FE00_FFF9.asm"



.segment "VECTORS_06"
    .word ram_jmp_xxxx
    .word vec_inc_0x007E10_RESET
    .word $FE26 ; this game doesn't use IRQ
