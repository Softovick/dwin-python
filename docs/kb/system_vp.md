# System Variable Interface (chapter 5)

Range **0x0000-0x0FFF** (system area); 0x1000-0xFFFF is user variable space. Data:
[`system_vp.yaml`](system_vp.yaml) — 54 registers. `D7`, `D6:4`, ... count bytes down from the MSB.

## Register overview (`len` in words)

| VP | Name | Len | R/W | Notes |
|----|------|-----|-----|-------|
| 0x0000 | Reserved | 4 | - | |
| 0x0004 | System_Reset | 2 | W | `55AA 5AA5` = reset CPU (power-off equivalent) |
| 0x0006 | OS_Update_CMD | 2 | W | DWIN OS / 8051 program download over UART2 |
| 0x0008 | NOR_FLASH_RW_CMD | 4 | W | read (0x5A) / write (0xA5) NOR flash LIB database |
| 0x000C | UART2 config | 2 | W | baud divisor + CRC switch; not kept over power off |
| 0x000E | Ver_App | 1 | R | 0x00, CTP driver version |
| 0x000F | Ver | 1 | R | GUI version (high byte), DWIN OS version (low byte) |
| 0x0010 | RTC | 4 | R/W | Y M D W h m s, all hex |
| 0x0014 | PIC_Now | 1 | R | current page ID |
| 0x0015 | GUI_Status | 1 | R | 0x0000 free, 0x0001 processing 13/14.bin |
| 0x0016 | TP_Status | 4 | R/W | touch coordinates + state, see below |
| 0x001A-0x0030 | Reserved | 23 | - | |
| 0x0031 | LED_Now | 1 | R | high=0x5A AD refreshed, low=brightness 0-0x64 |
| 0x0032 | AD0-AD7 | 8 | R | one word per AD; 12-bit: mV = v*3300/4095 |
| 0x003A-0x0079 | Reserved | 64 | - | |
| 0x007A / 0x007B | LCD_HOR / LCD_VER | 1 | R | resolution |
| 0x007C-0x007F | Reserved | 4 | - | |
| 0x0080 | System_Config | 2 | R/W | CFG 0x05 mirror, see below |
| 0x0082 | LED_Config | 2 | W | on/off brightness + 10 ms delay |
| 0x0084 | PIC_Set | 2 | R/W | `5A 01 <pic>` page switch |
| 0x0086 / 0x0088 | PWM0/PWM1_Set | 2 | R/W | carrier = 825.7536 MHz/(div*precision) |
| 0x0092 / 0x0093 | PWM0/PWM1_Out | 1 | R/W | duty width |
| 0x009C | RTC_Set | 4 | W | 0x5AA5 arms, 0x009D-0x009F = 6 hex fields |
| 0x00A0 | WAE_Music_Play_Set | 2 | R/W | also buzzer time in 8 ms units |
| 0x00AA | 16 MB FLASH op | 6 | R/W | modes 0x02/0x03/0x04/0x05/0x06/0x10, 32 KB blocks |

## Touch state (0x0016)

Word 0 = `[0x5A][state]`, word 1 = X, word 2 = Y, word 3 = 0x0000. State: 0x00 release, 0x01 first
press, 0x02 lift, 0x03 pressing.

```
read : 5A A5 04 83 00 16 03
reply: 5A A5 0A 83 00 16 03 5A 02 02 55 00 E5     ; updated, lifted, X=0x0255 Y=0x00E5
reset: 5A A5 05 82 00 16 00 00                     ; clears the 0x5A update mark
```

The mark stays 0x5A until something writes it; any other value also works as a consumed marker.
Chapter 5 documents **no** display-pushed upload frame for 0x0016 - only this 0x83 reply (a push would
need 0x0080 bit 4 auto-upload plus a variable-change event).

`0x0080` D0 bits: 7 serial CRC (RO), 6 reserved, 5 load 22 file (RO), 4 auto upload, 3 touch audio,
2 backlight standby, 1:0 orientation (00/01/10/11 = 0/90/180/270 deg). Not saved on power off.

## Touch control access (0x00B0) and global stop (0x00FC)

0x00B0 is 36 words: key(`0x5AA5`) · page ID · `[seq ID][code]` · mode · 64-byte data.

```
off   5A A5 0B 82 00B0 5A A5 00 00 02 01 00 00   ; page 0, touch seq 2, code 0x01
on    ...                                  00 01
read  ...                                  00 02   ; into SRAM at 0xB4
write ...                                  00 03   ; from 0xB4, same format and length
```

Modes 0x02/0x03 move a full stored touch instruction. Wait for 0x00B0 to read back 0x0000 (one 20 ms
refresh) before the next access, otherwise only one command lands. Basic (non-popup) touches cannot be
toggled and the sequence ID is counted after subtracting them.

`0x00FC`: `55AA 5A5A` stops refresh/OS core **and** touch (0x8000-0xFFFF is then free for ED4
download); `0000 0000` restores.

## Other interfaces (`len` words)

```
0x00D4 TP operation simulation   5  W      0x00DE Background ICL switch      2  W
0x00D8 Pointer icon overlay      4  W      0x00E0 Memory CRC check            2  R/W
0x00DC Music WAE file switch     2  W      0x00E2 Export monochrome bitmap    6  R
0x00F0 Music flow data play      4  W      0x00F4 Painting (removed after V45) 8  W
0x00FE UART1 high-speed download 2  W      0x0100 FSK bus interface         512  R/W
0x0300 Dynamic curve interface 128  R/W    0x0380 Curve CH1 auto read         2  W
0x0382 Curve CH2-8 auto read    14  W      0x0390 Reserved                  112  -
0x0400 Network communication   256  R/W    0x0500 Multi-media               192  R/W
0x05C0 External memory          64  R/W    0x0600 Reserved                 2304  -
0x0F00 Variable change indication 2  R     0x0F02 Reserved                  254  -
```

Curve: CH0 buffer 0x1000-0x17FF, 2K words per channel, buffers writable directly by refreshing the
0x0300-0x030F pointer/length (high word pointer, low word length; length 0 blanks the curve).
`0x0F00`: `[0x5A][VP][len]` = last changed variable; writing `5A <VP> <len>` makes the display push it
as a 0x83 frame. Needs 0x0080 bit 4.

## Source defects recorded, not guessed

- Length column wrong for 0x8A-0x91 (10 vs 8), 0x94-0x9B (9 vs 8), 0xA4-0xA9 (8 vs 6), 0xE8-0xEF
  (14 vs 8), 0x600-0xEFF (2404 vs 2304). 0xA2-0xA3 are missing entirely.
- 0xDC is defined as the WAE switch **and** listed as "Reserved 4" after the 0xDE section; 0x86's PWM0
  example names 0x0088/0x0093 (copy-paste from PWM1) while rows 0x92/0x93 hold the duty values.
- 0xF4 colour reads "D10:D8 ... D6=RED D5=GREEN D4=BLUE": three colour bytes, mis-numbered.
- 0xE2 is marked read-only although writing 0x5A starts the export; 0x00D4 is sized 5 words but only
  0xD4-0xD7 are defined (0xD8 is the pointer overlay); 0x001A is called "TP key status" elsewhere.
