/* BLDR maps [0x2200,0x7e600) into DDR. WebUSB narrows CODE before linking. */
ENTRY(apx_spi_entry)
MEMORY {
    CODE (rwx) : ORIGIN = 0x02010418, LENGTH = 0xc9e8
    WORK (rw) : ORIGIN = 0x02001000, LENGTH = 0xf000
}
SECTIONS {
 .entry : { KEEP(*(.text.entry)) } > CODE
 .text : { *(.text .text.*) } > CODE
 .rodata : { *(.rodata .rodata.*) } > CODE
 .data : ALIGN(4) { __data_start = .; *(.data .data.* .sdata .sdata.*) __data_end = .; } > CODE
 __data_source = LOADADDR(.data);
 .bss (NOLOAD) : ALIGN(8) { __bss_start = .; *(.bss .bss.* .sbss .sbss.* COMMON) __bss_end = .; } > WORK
 .noinit (NOLOAD) : ALIGN(8) { *(.noinit .noinit.*) } > WORK
 .extra_bss (NOLOAD) : ALIGN(32) { __extra_bss_start = .; *(.extra_bss .extra_bss.*) __extra_bss_end = .; } > WORK
 .heap (NOLOAD) : ALIGN(8) { __heap_start = .; . += 4096; __heap_end = .; } > WORK
 .stack (NOLOAD) : ALIGN(16) { __stack_bottom = .; . += 16384; __stack_top = .; } > WORK
 .large_buffer (NOLOAD) : ALIGN(32) { __large_buffer_start = .; *(.large_buffer) __large_buffer_end = .; } > WORK
 __display_dma_start = .; __display_dma_end = .;
 __jpeg_buffer_start = .; __jpeg_buffer_end = .;
 /DISCARD/ : { *(.eh_frame*) *(.comment) *(.note*) }
}
ASSERT(apx_spi_entry == ORIGIN(CODE), "wrong SPI entry")
