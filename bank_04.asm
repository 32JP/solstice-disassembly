;; Bank 4 (expanded 256 KB ROM only, EXPANDED_ROM = 1 in bank_val.inc): free space for game
;; tables and code moved out of banks 0-3.
;; Like every bank, it has the $FE00-$FFF9 block and the vectors: AxROM can power up in any bank, and the NMI or a
;; bank switch can happen while this bank is mapped. Code here is reached through sub_inc_0x007E36_prg_bankswitch.

.segment "BANK_04"
.include "copy_bank_ram.inc"
.include "copy_bank_val.inc"
.org $8000  ; for listing file
; 0x020010-0x02800F



.out .sprintf("Free bytes in bank 04: 0x%04X [%d]", ($FE00 - *), ($FE00 - *))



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
