# T5L DGUS II configuration files: T5LCFG*.CFG, T5*.CRC, 22*.BIN, SD download

Source: `the DWIN T5L DGUS II Application Development Guide v2.8` (T5L DGUS II Application Development Guide v2.8), sections
3.3.1, 3.3.2.4, 3.3.2.5, 3.3.2.6 and 3.3.3. Machine-readable form: `docs/kb/cfg_file.yaml`.
Everything below is quoted or derived from that text; derived numbers are marked.

## 1. T5LCFG*.CFG — hardware configuration file

Binary, editable in UltraEdit, named `T5LCFG*.CFG`. The 6 characters **T5LCFG** are a fixed
identification mark and must not be modified; `.CFG` is the suffix. Valid names:
`T5LCFG landscape.CFG`, `T5LCFG vertical.CFG`, `T5LCFG_800480.CFG`; `T5L.CFG` is wrong.
The screen identifies files by the leading name number, so download files are named with Arabic numerals
(`32_Background_Image.ICL`, `48_Icon_Library.ICL`).

**Total length: 128 bytes (0x00-0x7F, derived).** The manual never states the file size; its
last table row is 0x72 with length 14, so the documented table ends at 0x7F.

One byte = 8 independent function bits; 1 = on, 0 = off. Downloading an incompatible CFG file may cause
the screen to malfunction. Fields the manual prints on a green background are user-configurable; white
background fields are factory values — contact DWIN instead of guessing. The standard cure for reverse
touch, page sliding, white screen or flicker is downloading the factory CFG file.

### 1.1 Byte map

| Offset | Len | Field | Encoding | Meaning |
|--------|-----|-------|----------|---------|
| 0x00 | 5 | header | raw | `T5LC1` (0x54 0x35 0x4C 0x43 0x31), fixed. |
| 0x05 | 1 | uart_crc_check | u8.7 | values: 0=close; 1=open. Enables CRC-16 on the UART protocol frames (documented also as CFG 0x05.7). |
| 0x05 | 1 | buzzer_music_select | u8.6 | values: 0=buzzer; 1=music_playback. Buzzer / music playback selection. |
| 0x05 | 1 | load_22_at_power_on | u8.5 | values: 0=no_load; 1=load. Load 22 file initialisation VP at power-on. Read-only through system variable 0x0080 bit 5. |
| 0x05 | 1 | touch_variable_auto_upload | u8.4 | values: 0=off; 1=on. Touch variable automatic upload; also gates auto-upload of 0xFE** function keys. |
| 0x05 | 1 | touch_panel_audio | u8.3 | values: 0=close; 1=open |
| 0x05 | 1 | touch_panel_standby_backlight | u8.2 | values: 0=close; 1=open |
| 0x05 | 1 | display_direction | u8.1 | values: 0b00=0 deg; 0b01=90 deg; 0b10=180 deg; 0b11=270 deg. Full-byte examples: 0x38 = 0 deg, 0x39 = 90 deg, 0x3A = 180 deg, 0x3B = 270 deg (bits 2-6 as used in that example). |
| 0x06 | 1 | pwm_output | u8.7 | values: 0=user_control; 1=pwm_backlight_1khz. PWM backlight brightness control, 1 KHz. |
| 0x06 | 1 | expand_spi_nand_flash | u8.6 | values: 0=not_expanded; 1=expanded |
| 0x06 | 1 | spi_nand_flash_format | u8.5 | Set 1 to start SPI NAND Flash format (data will be cleared). |
| 0x06 | 1 | spi_nand_flash_density | u8.4 | values: 0=1Gbit; 1=4Gbit |
| 0x06 | 1 | erase_all_offchip_flash | u8.3 | Set to 1 to erase all off-chip Flash contents. |
| 0x06 | 1 | ad_return_value_resolution | u8.2 | values: 0=12bit; 1=16bit. Also referenced by system variable AD0-AD7 (0x0032). |
| 0x06 | 1 | os_cpu_8051_encrypt | u8.1 | values: 0=unencrypted; 1=encrypted. Encryption of the OS CPU user 8051 program download; encrypt with the DWIN tool before downloading. |
| 0x06 | 1 | os_core_running_during_sd_download | u8.0 | values: 0=not_allowed; 1=running. OS core running selection during SD download. |
| 0x07 | 1 | music_wae_file_location | u8 | range 0x00-0x3F. WAE file location (00-63); .wae packages are named 0-63. |
| 0x08 | 1 | background_icl_id | u8 | range 0x10-0x3F. Background image ICL file location: write the ICL font ID here (32.ICL -> 0x20). The document also says 0x10-0x3F (16-63) correspond to 12MB-4MB background image size. An empty CFG file leaves the screen black (weak backlight); check this byte first. The power-on value can no longer be specified through 0x00DE. |
| 0x09 | 1 | tp_report_rate | u8 | range 0x01-0xFF. default 0x28. formula: reporting point rate = 400 Hz / value. Touch panel reporting point rate. |
| 0x0A | 2 | uart_baud_rate | u16 big-endian | range max 0x03FF. formula: baud rate = 3225600 / value. Occupies 0x0A 0x0B, written as 0x0A = high byte, 0x0B = low byte (115200 bps -> 0x001C, 9600 bps -> 0x0150). The byte order is implied by the worked examples, never stated. |
| 0x0C | 1 | normal_startup_brightness | u8 | range 0x00-0x64. unit % |
| 0x0D | 1 | standby_brightness | u8 | range 0x00-0x64. unit % |
| 0x0E | 2 | wake_up_time_after_standby | u16 big-endian | range 0x0001-0xFFFF. unit 10 ms. Documented as a 2-byte row at 0x0E; 0x0E 0x0F is called the backlight delay in the summary table. |
| 0x10 | 2 | display_config_en | u16 big-endian | ACCESS: factory. 0x5AA5 = enable the configuration. Configured at the factory; users need not configure it. |
| 0x12 | 1 | pclk_phs | u8 | values: 0=PCLK up; 1=PCLK down. Data latch phase setting. Only effective while 0x10-0x11 = 0x5AA5. |
| 0x13 | 1 | pclk_div | u8 | formula: PCLK frequency (MHz) = 206.4 / PCLK_DIV |
| 0x14 | 1 | h_w | u8 | LCD timing parameter. The manual gives no formula or unit; the values per panel are in the display configuration reference table (3.4) at CFG 0x12-0x1F. |
| 0x15 | 1 | h_s | u8 | LCD timing parameter. The manual gives no formula or unit; the values per panel are in the display configuration reference table (3.4) at CFG 0x12-0x1F. |
| 0x16 | 2 | h_d | u16 big-endian | Horizontal (X axis) resolution. |
| 0x18 | 1 | h_e | u8 | LCD timing parameter. The manual gives no formula or unit; the values per panel are in the display configuration reference table (3.4) at CFG 0x12-0x1F. |
| 0x19 | 1 | v_w | u8 | LCD timing parameter. The manual gives no formula or unit; the values per panel are in the display configuration reference table (3.4) at CFG 0x12-0x1F. |
| 0x1A | 1 | v_s | u8 | LCD timing parameter. The manual gives no formula or unit; the values per panel are in the display configuration reference table (3.4) at CFG 0x12-0x1F. |
| 0x1B | 2 | v_d | u16 big-endian | Vertical (Y axis) resolution. |
| 0x1D | 1 | v_e | u8 | LCD timing parameter. The manual gives no formula or unit; the values per panel are in the display configuration reference table (3.4) at CFG 0x12-0x1F. |
| 0x1E | 1 | tcon_sel | u8 | values: 0=do not need to configure TCON |
| 0x1F | 1 | reserved_1f | raw | Reserved, write 0x00. |
| 0x20 | 1 | tp_set_en | u8 | ACCESS: factory. 0x5A = enable the touch configuration (also gates 0x22 sensitivity). Factory configured; users need not configure it again. |
| 0x21 | 1 | tp_mode | u8 | high nibble: 0=4-wire resistive; 1=GT911/GT9271/GT9110 IC capacitive; 0x2=ILI9881H Incell CTP; 0x3=ILI capacitive (e.g. ILI2117); 0x4=ILI capacitive (e.g. ILI2130); 0x5=Betterlife BL8825; 0x6=Silead GSL1680; 0x7=Hynitron CST340; 0x8=ILI231*/251*; 0xF=5-wire resistive. low nibble: 0=X/Y exchange 0=XY 1=YX (CTP only); 1=Y coordinate 0=0..Ymax 1=Ymax..0; 2=X coordinate 0=0..Xmax 1=Xmax..0; 3=resistive calibration 0=off 1=on (enabled for SD download). Standard 4-wire calibration value 0x08 (any 0x08-0x0F, i.e. bit3=1); no calibration 0x00-0x07; 5-wire calibration 0xF8-0xFF, no calibration 0xF0-0xF7. |
| 0x22 | 1 | tp_sense | u8 | CTP: 0x00-0x1F sensitivity (0x00 lowest, 0x1F highest), default 0x14 (ILI9881 0x01-0x06), 0xFF = no touch. RTP: 0x10-0xFF, smaller = higher precision/lower sensitivity, factory 0x40. Only effective while 0x20 = 0x5A. |
| 0x23 | 1 | tp_freq | u8 | range 0x00-0x14. Fixed touch frequency 0x01-0x14 (ILI9881H only); 0x00 = frequency hopping. |
| 0x24 | 1 | cko_set_en | u8 | 0x5A = enable the configuration. |
| 0x25 | 1 | cko_en | u8 | 0x5A = enable the CKO output function (P3.0). |
| 0x26 | 1 | cko_div | u8 | formula: frequency (MHz) = 825.7536 / CKO_DIV |
| 0x27 | 1 | buzz_set_en | u8 | 0x5A = enable the configuration. |
| 0x28 | 1 | buzz_freq_div1 | u8 | formula: buzzer frequency (KHz) = 825.7536 / (BUZZ_Freq_DIV1 * BUZZ_Freq_DIV2). The extracted text garbles this formula; it is printed as BUZZ_Freq_DIV1) KHz.825753. 6 / BUZZ_Freq_DIV1. Factory DIV1 = 0x6E. |
| 0x29 | 2 | buzz_freq_div2 | u16 big-endian | Factory DIV1 = 0x6E, DIV2 = 0x0BB8 -> 2.5 KHz. |
| 0x2B | 2 | buzz_freq_duty | u16 big-endian | formula: high level duty ratio = BUZZ_Freq_Duty / BUZZ_Freq_DIV2. Factory 0x00F0 = 8% high level duty ratio; this byte determines buzzer volume. |
| 0x2D | 1 | buzz_time | u8 | default 0xA. unit 10 ms. Buzzing time after touch. |
| 0x2E | 1 | init_file_set_en | u8 | 0x5A = start configuring the power-on initialisation variable file ID. |
| 0x2F | 1 | init_file_id | u8 | default 0x16. Power-on initialisation variable file ID. Factory default 0x16 (= 22, the 22.bin slot). |
| 0x30 | 1 | sysclk_set_en | u8 | 0x5A means this configuration is valid. |
| 0x31 | 1 | ssclk_adj_set | u8 | range -2 (0xFE) to +2 (0x02). default 0. unit 1/224. System clock adjustment. PLL/CPU main frequency and baud rate constant per value: 0xFE 818.3808/204.5952 MHz/6393600; 0xFF 822.0672/205.5168/6422400; 0x00 825.7536/206.4384/5451200; 0x01 829.4400/207.3600/6480000; 0x02 833.1364/208.2816/6508800 (as printed; the 0x00 baud constant 5451200 looks like a source typo for 6451200). |
| 0x32 | 1 | picture_replace_en | u8 | 0x5A enables picture replacement: image commands first look in the replacement ICL, else in the ICL at 0x08. |
| 0x33 | 1 | replace_icl_id | u8 | ID of the ICL file that saves the replaced pictures; 0x00 = no replacement (closed). |
| 0x34 | 12 | reserved_34 | raw | source prints offset 0x30. ADDRESS UNCERTAIN: the table row reads "Reserved 0x30, length 16". That cannot be literal - 0x30-0x33 are already assigned (sysclk / picture replace) and 0x40-0x43 hold SD folder settings - so the only free range is 0x34-0x3F (12 bytes). Treat as reserved/padding; the source is wrong here. |
| 0x40 | 2 | sd_set_en | u16 big-endian | 0x5AA5 = set the SD download folder name once; saved in screen Flash, not lost after power off. |
| 0x42 | 1 | folder_name_len | u8 | range 0x01-0x08. Character length of the download folder name. |
| 0x43 | 8 | folder_name | text | Up to 8 ASCII chars, only 0-9 a-z A-Z - _ . Invalid characters fall back to "DWIN_SET". Effective after power off + restart. |
| 0x4B | 37 | reserved_4b | raw | Reserved, write 0x00 (0x4B-0x6F). |
| 0x70 | 1 | power_on_backlight_delay_en | u8 | 0x5A starts the power-on backlight delay lighting time configuration. |
| 0x71 | 1 | power_on_backlight_delay | u8 | range 0x00-0xFF. default 0xA. unit 10 ms. Delay before the backlight lights up; factory 0x0A = 100 ms. |
| 0x72 | 14 | reserved_72 | raw | Listed as "Undefined / Reserved, write 0x00" (0x72-0x7F). |

### 1.2 0x05 — the most-used byte

The manual's worked example (load 22 init + touch auto-upload + touch audio on, standby backlight off,
direction 0°) gives binary `0011 1000` = **0x38**; adding CRC gives `1011 1000` = **0xB8**.

### 1.3 Worked values

- Baud rate: `3225600 / baud`, max 0x03FF, big-endian in 0x0A-0x0B — 115200 bps = 0x001C, 9600 bps = 0x0150.
- Display direction on DMG85480C050-03W: 0x38 (0°), 0x39 (90°), 0x3A (180°), 0x3B (270°).
- Background ICL named 32.ICL needs 0x20 at 0x08; an empty CFG file leaves the screen black (weak backlight).
- Backlight screensaver: 0x05 = 0x3C, 0x0C = normal brightness, 0x0D = standby brightness, 0x0E-0x0F = wake
  delay in 10 ms units. After standby the first touch only wakes the backlight, the second triggers the control.
- LCD parameters 0x12-0x1F only take effect while 0x10-0x11 = 0x5AA5; touch parameters 0x22-0x23 only while
  0x20 = 0x5A.
- 4-wire RTP calibration: 0x21 = 0x08 (any 0x08-0x0F); 5-wire RTP calibration 0xF8-0xFF; no calibration
  0x00-0x07 / 0xF0-0xF7.
- Power-on init file: 0x2E = 0x5A, 0x2F = file ID (factory 0x16 = 22, i.e. 22.bin). The manual's note "(9)"
  mistakenly writes "0x2F at CFG 0x0F".
- Custom SD folder: 0x40-0x41 = 0x5AA5, 0x42 = length 1-8, 0x43… = e.g. `RGZN_SET`; effective after a re-power.
- Power-on backlight delay: 0x70 = 0x5A, 0x71 = delay in 10 ms units (factory 0x0A = 100 ms, 0xFF = 2.55 s).
- CFG 0x05 is mirrored through system variable 0x0080 (bit-granular read/write), but a protocol write is not
  stored across power cycles.

### 1.4 Factory / read-only fields

- 0x10-0x11 `Display_Config_En` (0x5AA5) — configured at the factory, users need not configure it.
- 0x20 `TP_Set_En` (0x5A) — factory.
- 0x05.5 `load_22_at_power_on` — read-only through the system variable interface.
- Anything the manual prints on a white background is factory-supplied (LCD timing, touch mode).

## 2. T5*.CRC — post-download CRC check file

`T5*.CRC` makes the screen perform a CRC32 check after the SD card download. File length
**512 bytes (0x00-0x1FF, derived)** — the last row is 0x0150 with length 176.

| Offset | Len | Field | Encoding | Meaning |
|--------|-----|-------|----------|---------|
| 0x04 | 4 | crc_result | u32 big-endian | Final result of the CRC32 check over the data at the specified check positions, computed in sequence. |
| 0x08 | 7 | reserved_0008 | raw | Write 0x00. |
| 0x0F | 1 | os_core_code_verification | u8 | values: 0x5A=check; other=skip. 0x5A = perform the CRC check of the OS core code, the rest means skip the check. |
| 0x10 | 2 | lib_check_00 | raw | Entry 0 of the 32 LIB check entries: low byte = ID of the LIB file to be checked, high byte = number of files checked starting at that ID, 0x00 = end of LIB file check. |
| 0x12 | 62 | lib_check_01_31 | raw x31 | The remaining 31 defined positions (0x0012-0x004F). |
| 0x50 | 2 | font_check_00 | raw | Entry 0 of the 128 font check entries: low byte = font file ID, high byte = number of files to be checked from that ID, 0x00 = end of font file check. Off-chip NOR Flash font size is 256 KB each; off-chip NAND Flash font size is 8 MB and the last file should not be used or verified (bad blocks). |
| 0x52 | 254 | font_check_01_127 | raw x127 | The remaining 127 defined positions (0x0052-0x014F). |
| 0x150 | 176 | reserved_0150 | raw | Write 0x00. |

**Algorithm:** CRC32, polynomial X32+X26+X23+X22+X16+X12+X11+X10+X8+X7+X5+X4+X2+X+1 (0x04C11DB7).

**Coverage:** the header says "specify the check position data, and perform the final result of CRC32 check
in sequence". That sequence is: the OS core code (when 0x000F = 0x5A), then the LIB files named by ID/count
pairs starting at 0x0010, then the font files named by ID/count pairs starting at 0x0050. Each 2-byte entry
is *low byte = first file ID, high byte = number of consecutive files*; a 0 count ends that list. Font files
are 256 KB each on off-chip NOR Flash and 8 MB each on off-chip NAND Flash (the last NAND file should not be
used or verified, because of bad blocks). The single CRC32 result of the whole sequence is stored at 0x0004.

The manual does not state the CRC32 initial value, input/output reflection or final XOR; nor whether the
4 header bytes are included (assumed excluded — the header is the fixed magic `CRC\x10`); nor the byte order
of the stored result (assumed big-endian).

The OS core code region is not spelled out in this table either; system variable 0x00E0 documents it as
starting at 0x1000 with a byte length of 0x0001-0x7000.

## 3. CTPCFG*.CFG — capacitive touch panel burning file

Same section of the manual; recognised by `CTPS` (0x43 0x54 0x50 0x53). Derived length
**3844 bytes (0x00-0xFFF)**; the last package's data ends at 0x0E04 + 508.

| Offset | Len | Field | Encoding | Meaning |
|--------|-----|-------|----------|---------|
| 0x04 | 2 | ctp_ic | u16 big-endian | values: 1=GT911/GT9110H |
| 0x06 | 1 | pack_num | u8 | range 0x01-0x08. Number of configured packets. |
| 0x07 | 1 | pack_delay | u8 | range 0x01-0xFF. unit 1 ms. Delay after one packet before configuring the next packet. |
| 0x08 | 24 | reserved_0008 | raw | Reserved, write 0x00. |
| 0x20 | 480 | pack_1 | raw | Configuration package 1: number of registers, starting register address, register data. |
| 0x200 | 512 | pack_2 | raw | Configuration package 2 (larger data area than package 1). |
| 0x400 | 2560 | packs_3_to_8 | raw x6 | Packages 3-8, 512 bytes each, laid out like package 2; package 8 is at 0x0E00 with data at 0x0E04 (508 bytes). |

Package 1 has room for 476 register bytes, packages 2-8 for 508; the source does not explain why.

## 4. 22*.BIN — variable initialisation file

Variables power up as 0. 22.bin gives them initial values; it is enabled by **CFG 0x05 bit 5** (1 = load),
and CFG 0x2E/0x2F can point the loader at a different file ID (factory 0x16 = 22). DGUS generates the file
automatically when the project is generated.

- Storage slot: the 22 font location; typical name `22_Config.bin`.
- Layout: flat array of 16-bit words, one word per variable address, MSB first — no header, no metadata.
- It loads the content of variable space 0x2000-0xFFFF at power-on and initialises the 0x1000-0xFFFF space.
- **Offset formula: `byte_offset = VP_word_address * 2`.** Stated explicitly by the manual: "DGUS variable
  address is in word, while in UltraEdit 22.bin is edited by byte. Therefore, when modifying the VP 0x2000
  word initial value, you should modify 0x4000 byte address in UltraEdit."
- Known region: bytes 0x0800-0x09FF hold the cloud device-description block (VPs 0x0400-0x04FF); the firmware
  handles it even when the 22 init function is disabled.
- Editing rules: copy the file to the desktop before editing (saving/generating the project overwrites the
  edits), then put it back into DWIN_SET before downloading.
- Caveat: the manual's WAV example copies audio "to the start address of the 22 file at 0x1000" while the VP
  start address is 0x8000. That contradicts the ×2 formula (0x8000 should be byte 0x10000); the formula wins.

## 5. SD card download

All download files must sit flat in a folder named `DWIN_SET` in the **root** of the card. Sub-folders inside
DWIN_SET cannot be read. Only a FAT32 card with 4 KB sectors (SD or SDHC, 1-16 GB) is accepted;
non-DWIN-official cards should be formatted under DOS with `format/q <drive>:/fs:fat32/a:4096` — right-click
formatting is generally not a complete FAT32 format. Hot swap is not supported; a power failure during
download can black-screen the panel.

### Ordered procedure

1. Power off the screen.
2. Create a DWIN_SET folder in the SD card root directory and copy every download file into it (13*.BIN touch, 14*.BIN display, 22*.BIN init, T5LCFG*.CFG, T5*.CRC, ICL/font/WAE/LIB/UIC files).
3. Insert the SD card into the screen.
4. Power on. The screen detects the card and checks for a DWIN_SET folder in the root directory.
5. The screen shows a blue screen with the download progress and writes the files to FLASH; keep the power supply stable (a power failure can cause a black screen).
6. Wait for the blue screen message "SD card process END!".
7. Power off the screen.
8. Remove the SD card.
9. Power on again - the project is now running from the screen's FLASH.

The download shows a blue screen; `SD card process END!` marks success, and "0 files" during the blue-screen
phase usually means the card is not formatted correctly. `DWprj.hmi` is the only file DGUS can open for
editing and must not be renamed or deleted, but it is not needed for the download itself.

The folder name can be changed through CFG 0x40-0x4A (8 ASCII characters from 0-9, a-z, A-Z, - and _;
anything else falls back to `DWIN_SET`), effective after a re-power.

## 6. Download file naming rules

| Pattern | Slot | Max size (bytes) | Notes |
|---------|------|------------------|-------|
| `T5L_UI*.BIN` | kernel firmware | - | Underlying kernel firmware program. |
| `T5L_OS*.BIN` | kernel firmware | - | Underlying kernel firmware program. |
| `DWINOS*.BIN` | DWIN OS program | - | DWIN OS program; the code must start at 0x1000. |
| `T5L51*.BIN` | OS CPU 8051 program | - | Standard 8051 platform program; may be encrypted or unencrypted when downloading (CFG 0x06.1). |
| `T5L*.BIN` | program configuration or initialization | - | LCD screen TCON configuration or initialization procedure. |
| `<ID 0-79>(optional name).LIB` | NOR Flash data base | 4096 | Each ID maps to 2 KWords in the 160 KWord on-chip NOR FLASH database; used for user data or DWIN OS program library files. 2 KWords = 4096 bytes per ID (derived). |
| `<font ID 00-47>(optional name).BIN/.DZK/.HZK/.GTF` | font file | 12582912 | Font files 4-12 MB; font ID 00-47; 0# ASCII font library is pre-installed. Single font subspace is 256 KB. |
| `12*.BIN` | DGUS input method file | - | Fixed storage in the 12 font location. |
| `13*.BIN` | DGUS touch control file | 262144 | Fixed storage in the 13 font location. Size limit 256 KB. |
| `14*.BIN` | DGUS display control file | 262144 | Fixed storage in the 14 font location. Size limit 256 KB, DGUS II format. |
| `22*.BIN` | DGUS variables initialization file | - | Fixed storage in the 22 font location; see bin22. |
| `<font ID>(optional name).ICL` | JPEG image and icon library | 12582912 | Must be a DGUSIII-format ICL. Multi-FLASH: one ICL per Flash. DGUS2 V4.0+ kernels require ICL generated by DGUS V7.623+. |
| `<font ID>(optional name).WAE` | music file | 16777216 | DGUSII format, generated by DWIN tools. Occupies 16 MB; WAE packages are numbered 0-63, contained .wav entries 0-255. |
| `<config module ID 0x0000-0xFFFF>(optional name).UIC` | UI configuration file | 32768 | Each ID corresponds to 32 KB; multi-FLASH: one module per Flash. |
| `T5LCFG*.CFG` | hardware configuration file | 128 | Configures CRC status, baud rate, touch sound, touch upload mode, display direction, etc. |
| `T5*.CRC` | CRC check file | - | Performs a CRC32 check after the SD card download. |
| `*.INI` | resistive touch calibration data | - | Downloaded once after a V60+ kernel update on RTP screens (screen is black without it); not part of the CFG table. |

Flash is split into a 4-12 MB font library space (256 KB per font/icon/config slot) and a 4-12 MB
background-image space. A single image inside an ICL must stay under 248 KB (T5L1) / 760 KB (T5L2) before
compression, 256 KB / 768 KB after DGUS compression. NAND Flash expansion must be soldered in the
expanded-Flash-3 position and uses font IDs 0xC0-0xFF, 8 MB each.

## 7. Open questions in the source

- **64 / 128 / 255 variables per page:** no CFG byte carries this. The manual only describes the modes
  (2 KB / 4 KB / 8 KB of variable space per page = 64 / 128 / 255 variables, which limits 14.BIN to 128, 64
  or 32 pages in a 16 MB part) and treats the choice as a DGUS software / project setting.
- `0x34-0x3F`: the table row "Reserved, 0x30, length 16" contradicts the already-assigned 0x30-0x33 and the
  SD folder block at 0x40; only 0x34-0x3F is free, so the row is read as 12 reserved bytes.
- CFG total length (128 bytes) and CRC file length (512 bytes) are inferred, never stated.
- CRC32 initial value / reflection / final XOR are undocumented; only the polynomial is given.
- CTPCFG package 1 (476 register bytes) vs packages 2-8 (508) is unexplained.
