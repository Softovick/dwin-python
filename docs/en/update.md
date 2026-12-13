# UART update: order and recovery

The writer uses this order, verified on a T5L1 panel:

1. `wait_idle` — refuse if VP `0x00AA` still reports a previous operation.
2. `stop_refresh` — freeze the GUI.
3. Write the **full `14.bin` first** (delay 20 ms), then reset and wait for VP `0x000F`.
4. Show the notice page immediately (it is already in the new `14.bin`), then write
   `keep_slots` (the notice title font) and show the page again with the new font.
5. Write `13`, `22`, other fonts and image libraries.
6. Update the progress VP after every 32 KiB block and reset at the end.

The page is shown once with the font still in the panel (blank or boxes on a panel that
never ran the project) and redrawn after `keep_slots`; the blank interval is therefore
only the `14.bin` write itself.

`14.bin` must be the first flash write. Writing any other slot before it can leave the
parser/flash controller in a state where the next `14.bin` block never completes. The old
notice-only-14 pass is not used by the updater.

The delay is in 1 ms units; 20 ms is enough for a block. `6000 ms` is only for a slot the
GUI redraws from and should not be the default.

## If `0x00AA` stays `0x5A02`

An aborted write can leave the panel in a broken flash state:

* `0x00AA` remains `0x5A02` and every further block times out;
* writing `0x00AA = 0` clears the flag only cosmetically, writes still hang;
* UART reset (`0x0004`) is ignored while the flash operation is stuck;
* the panel may show its boot logo or a frozen page.

**Recovery: power-cycle the display.** Do not retry UART writes before the power cycle.
If `14.bin` was partially written and the panel no longer boots, restore it from an SD card
(`DWIN_SET` + the panel's own `T5LCFG.CFG`). Do not write a CFG that was not taken from this
panel: LCD timing and touch-controller bytes are panel-specific.

The updater refuses to start when `0x00AA` is busy (`wait_idle`), so a second operation
cannot stack on a half-finished one.
