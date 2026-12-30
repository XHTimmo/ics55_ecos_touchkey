ENTRY(_start)
MEMORY { ram (rwx) : ORIGIN = 0, LENGTH = 64K }
SECTIONS {
  .text : { KEEP(*(.text.start)) *(.text .text.*) } > ram
  .rodata : { *(.rodata* .srodata*) } > ram
  .data : { *(.data* .sdata*) } > ram
  .bss (NOLOAD) : { *(.bss* .sbss* COMMON) } > ram
  ASSERT(_start == 0 && . <= 0xf000, "Invalid reset address or stack overlap")
}
