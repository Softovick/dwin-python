# Экранные контролы (14.bin)

Каждый виджет ниже доступен в YAML через `type:` (имя или код).
Смещения полей — байты от начала 32-байтовой записи display или записи touch.
Имена в колонке `Type` принимаются напрямую; псевдонимы в скобках — необязательные сокращения.

## `variable_icon` (`icon`)

- Код: `0x00`; запись: 32 bytes; `Len_Dsc`: 10

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `v_min` | 0x0C | 2 | u16 |
| `v_max` | 0x0E | 2 | u16 |
| `icon_min` | 0x10 | 2 | u16 |
| `icon_max` | 0x12 | 2 | u16 |
| `icon_lib` | 0x14 | 1 | u8 |
| `mode` | 0x15 | 1 | u8 |
| `layer_mode` | 0x16 | 1 | u8 |
| `icon_gamma` | 0x17 | 1 | u8 |
| `pic_gamma` | 0x18 | 1 | u8 |
| `filter_set` | 0x19 | 1 | u8 |

## `animation_icon` (`animation`)

- Код: `0x01`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `reset_icon_en` | 0x0C | 2 | u16 |
| `v_stop` | 0x0E | 2 | u16 |
| `v_start` | 0x10 | 2 | u16 |
| `icon_stop` | 0x12 | 2 | u16 |
| `icon_start` | 0x14 | 2 | u16 |
| `icon_end` | 0x16 | 2 | u16 |
| `icon_lib` | 0x18 | 1 | u8 |
| `mode` | 0x19 | 1 | u8 |
| `layer_mode` | 0x1A | 1 | u8 |
| `icon_gamma` | 0x1B | 1 | u8 |
| `pic_gamma` | 0x1C | 1 | u8 |
| `time` | 0x1D | 1 | u8 |
| `display_mode` | 0x1E | 1 | u8 |
| `filter_set` | 0x1F | 1 | u8 |

## `slider_display` (`slider`)

- Код: `0x02`; запись: 32 bytes; `Len_Dsc`: 12

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `v_begin` | 0x08 | 2 | u16 |
| `v_end` | 0x0A | 2 | u16 |
| `x_begin` | 0x0C | 2 | u16 |
| `x_end` | 0x0E | 2 | u16 |
| `icon_id` | 0x10 | 2 | u16 |
| `y` | 0x12 | 2 | u16 |
| `x_adj` | 0x14 | 1 | u8 |
| `mode` | 0x15 | 1 | u8 |
| `icon_lib` | 0x16 | 1 | u8 |
| `icon_mode` | 0x17 | 1 | u8 |
| `vp_data_mode` | 0x18 | 1 | u8 |
| `layer_mode` | 0x19 | 1 | u8 |
| `icon_gamma` | 0x1A | 1 | u8 |
| `pic_gamma` | 0x1B | 1 | u8 |
| `filter_set` | 0x1C | 1 | u8 |

## `artistic_variables`

- Код: `0x03`; запись: 32 bytes; `Len_Dsc`: 9

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `icon0` | 0x0C | 2 | u16 |
| `icon_lib` | 0x0E | 1 | u8 |
| `icon_mode` | 0x0F | 1 | u8 |
| `integer_digits` | 0x10 | 1 | u8 |
| `decimal_digits` | 0x11 | 1 | u8 |
| `vp_mode` | 0x12 | 1 | u8 |
| `alignment` | 0x13 | 1 | u8 |
| `layer_mode` | 0x14 | 1 | u8 |
| `icon_gamma` | 0x15 | 1 | u8 |
| `pic_gamma` | 0x16 | 1 | u8 |
| `filter_set` | 0x17 | 1 | u8 |

## `image_animation`

- Код: `0x04`; запись: 32 bytes; `Len_Dsc`: 5

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `fixed` | 0x06 | 2 | u16 |
| `pic_begin` | 0x08 | 2 | u16 |
| `pic_end` | 0x0A | 2 | u16 |
| `frame_time` | 0x0C | 1 | u8 |
| `icl_lib_id` | 0x0D | 1 | u8 |
| `pic_end_exp` | 0x0E | 2 | u16 |
| `reserved` | 0x10 | 16 | raw |

## `icon_rotation` (`rotation`)

- Код: `0x05`; запись: 32 bytes; `Len_Dsc`: 12

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `icon_id` | 0x08 | 2 | u16 |
| `icon_xc` | 0x0A | 2 | u16 |
| `icon_yc` | 0x0C | 2 | u16 |
| `xc` | 0x0E | 2 | u16 |
| `yc` | 0x10 | 2 | u16 |
| `v_begin` | 0x12 | 2 | u16 |
| `v_end` | 0x14 | 2 | u16 |
| `al_begin` | 0x16 | 2 | u16 |
| `al_end` | 0x18 | 2 | u16 |
| `vp_mode` | 0x1A | 1 | u8 |
| `lib_id` | 0x1B | 1 | u8 |
| `mode` | 0x1C | 1 | u8 |
| `filter_set` | 0x1D | 1 | u8 |

## `bit_icon`

- Код: `0x06`; запись: 32 bytes; `Len_Dsc`: 12

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `vp_aux` | 0x08 | 2 | u16 |
| `act_bit_set` | 0x0A | 2 | u16 |
| `display_mode` | 0x0C | 1 | u8 |
| `move_mode` | 0x0D | 1 | u8 |
| `icon_mode` | 0x0E | 1 | u8 |
| `icon_lib` | 0x0F | 1 | u8 |
| `icon0s` | 0x10 | 2 | u16 |
| `icon0e` | 0x12 | 2 | u16 |
| `icon1s` | 0x14 | 2 | u16 |
| `icon1e` | 0x16 | 2 | u16 |
| `x` | 0x18 | 2 | u16 |
| `y` | 0x1A | 2 | u16 |
| `dis_mov` | 0x1C | 2 | u16 |
| `filter_set` | 0x1E | 1 | u8 |

## `icon_page_tran` (`page_transition`)

- Код: `0x07`; запись: 32 bytes; `Len_Dsc`: 9

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `icon_lib` | 0x08 | 1 | u8 |
| `disp_mode` | 0x09 | 1 | u8 |
| `filter_set` | 0x0A | 1 | u8 |
| `move_mode` | 0x0B | 1 | u8 |
| `icon_id` | 0x0C | 2 | u16 |
| `area` | 0x0E | 8 | area |
| `reserved` | 0x16 | 9 | raw |

## `icon_overlay` (`overlay`)

- Код: `0x08`; запись: 32 bytes; `Len_Dsc`: 9

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `wide_x` | 0x0C | 2 | u16 |
| `wide_y` | 0x0E | 2 | u16 |
| `dim_set` | 0x10 | 1 | u8 |
| `disp_mode` | 0x11 | 1 | u8 |
| `filter_set` | 0x12 | 1 | u8 |
| `vp_page` | 0x13 | 1 | u8 |
| `reserved` | 0x14 | 4 | raw |

## `batch_variable_icon` (`batch_icon`)

- Код: `0x09`; запись: 32 bytes; `Len_Dsc`: 6

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `vp1` | 0x08 | 2 | u16 |
| `vp2` | 0x0A | 2 | u16 |
| `data_num` | 0x0C | 2 | u16 |
| `icon_source` | 0x0E | 1 | u8 |
| `icon_lib` | 0x0F | 1 | u8 |
| `icon_id` | 0x10 | 2 | u16 |
| `reserved` | 0x12 | 14 | raw |

## `data_variables` (`data`)

- Код: `0x10`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `color` | 0x0C | 2 | u16 |
| `lib_id` | 0x0E | 1 | u8 |
| `font_size` | 0x0F | 1 | u8 |
| `alignment` | 0x10 | 1 | u8 |
| `integer_digits` | 0x11 | 1 | u8 |
| `decimal_places` | 0x12 | 1 | u8 |
| `variable_data_type` | 0x13 | 1 | u8 |
| `len_unit` | 0x14 | 1 | u8 |
| `string_unit` | 0x15 | 11 | text |

## `text_display` (`text`)

- Код: `0x11`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `color` | 0x0C | 2 | u16 |
| `area` | 0x0E | 8 | area |
| `text_length` | 0x16 | 2 | u16 |
| `font0_id` | 0x18 | 1 | u8 |
| `font1_id` | 0x19 | 1 | u8 |
| `font_x_dots` | 0x1A | 1 | u8 |
| `font_y_dots` | 0x1B | 1 | u8 |
| `encode_mode` | 0x1C | 1 | u8 |
| `hor_dis` | 0x1D | 1 | u8 |
| `ver_dis` | 0x1E | 1 | u8 |
| `undefined` | 0x1F | 1 | u8 |

## `rtc_display_text` (`rtc`)

- Код: `0x12`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `sub_type` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `color` | 0x0C | 2 | u16 |
| `lib_id` | 0x0E | 1 | u8 |
| `font_width` | 0x0F | 1 | u8 |
| `string_code` | 0x10 | 16 | text |

## `rtc_display_watch` (`watch`)

- Код: `0x12`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `sub_type` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `icon_hour` | 0x0C | 2 | u16 |
| `icon_hour_central_x` | 0x0E | 2 | u16 |
| `icon_hour_central_y` | 0x10 | 2 | u16 |
| `icon_minute` | 0x12 | 2 | u16 |
| `icon_minute_central_x` | 0x14 | 2 | u16 |
| `icon_minute_central_y` | 0x16 | 2 | u16 |
| `icon_second` | 0x18 | 2 | u16 |
| `icon_second_central_x` | 0x1A | 2 | u16 |
| `icon_second_central_y` | 0x1C | 2 | u16 |
| `icon_lib` | 0x1E | 1 | u8 |
| `undefined` | 0x1F | 1 | u8 |

## `hex_data` (`hex`)

- Код: `0x13`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `color` | 0x0C | 2 | u16 |
| `mode` | 0x0E | 1 | u8 |
| `lib_id` | 0x0F | 1 | u8 |
| `font_x` | 0x10 | 1 | u8 |
| `string_code` | 0x11 | 15 | text |

## `text_scroll` (`scroll`)

- Код: `0x14`; запись: 32 bytes; `Len_Dsc`: 12

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `rolling_mode` | 0x08 | 1 | u8 |
| `rolling_dis` | 0x09 | 1 | u8 |
| `adjust_mode` | 0x0A | 1 | u8 |
| `run_control` | 0x0B | 1 | u8 |
| `color` | 0x0C | 2 | u16 |
| `area` | 0x0E | 8 | area |
| `font0_id` | 0x16 | 1 | u8 |
| `font1_id` | 0x17 | 1 | u8 |
| `font_x_dots` | 0x18 | 1 | u8 |
| `font_y_dots` | 0x19 | 1 | u8 |
| `encode_mode` | 0x1A | 1 | u8 |
| `text_dis` | 0x1B | 1 | u8 |
| `speed_set` | 0x1C | 1 | u8 |
| `undefined` | 0x1D | 3 | raw |

## `data_window` (`window`)

- Код: `0x15`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `v_min` | 0x08 | 2 | u16 |
| `v_max` | 0x0A | 2 | u16 |
| `num_i` | 0x0C | 1 | u8 |
| `num_f` | 0x0D | 1 | u8 |
| `num_digit` | 0x0E | 1 | u8 |
| `display_mode` | 0x0F | 1 | u8 |
| `x` | 0x10 | 2 | u16 |
| `y` | 0x12 | 2 | u16 |
| `step_adj` | 0x14 | 2 | u16 |
| `font0_x_dots` | 0x16 | 1 | u8 |
| `font0_y_dots` | 0x17 | 1 | u8 |
| `font0_color` | 0x18 | 2 | u16 |
| `font1_x_dots` | 0x1A | 1 | u8 |
| `font1_y_dots` | 0x1B | 1 | u8 |
| `font1_color` | 0x1C | 2 | u16 |
| `font_lib` | 0x1E | 1 | u8 |
| `undefined` | 0x1F | 1 | u8 |

## `dgusii_text` (`dgus_text`)

- Код: `0x16`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `color` | 0x0C | 2 | u16 |
| `undefined` | 0x0E | 2 | raw |
| `area` | 0x10 | 8 | area |
| `text_length` | 0x18 | 2 | u16 |
| `lib_id` | 0x1A | 2 | u16 |
| `display_mode` | 0x1C | 1 | u8 |
| `hor_dis` | 0x1D | 1 | u8 |
| `ver_dis` | 0x1E | 1 | u8 |
| `align_mode` | 0x1F | 1 | u8 |

## `roll_character` (`roll`)

- Код: `0x17`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `adj_mod` | 0x08 | 1 | u8 |
| `data_mod` | 0x09 | 1 | u8 |
| `vp_string` | 0x0A | 2 | u16 |
| `v_min` | 0x0C | 2 | u16 |
| `v_max` | 0x0E | 2 | u16 |
| `display_mode` | 0x10 | 1 | u8 |
| `speed_set` | 0x11 | 1 | u8 |
| `font_id` | 0x12 | 2 | u16 |
| `x` | 0x14 | 2 | u16 |
| `y` | 0x16 | 2 | u16 |
| `line_height0` | 0x18 | 1 | u8 |
| `line_height1` | 0x19 | 1 | u8 |
| `line_height2` | 0x1A | 1 | u8 |
| `line_height3` | 0x1B | 1 | u8 |
| `dim_no_select` | 0x1C | 1 | u8 |
| `height_sel` | 0x1D | 1 | u8 |
| `font1_2` | 0x1E | 1 | u8 |
| `font3_4` | 0x1F | 1 | u8 |

## `gtf_icon_font` (`gtf`)

- Код: `0x18`; запись: 32 bytes; `Len_Dsc`: 11

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `gtf_id` | 0x08 | 2 | u16 |
| `font_id` | 0x0A | 2 | u16 |
| `x` | 0x0C | 2 | u16 |
| `y` | 0x0E | 2 | u16 |
| `area` | 0x10 | 8 | area |
| `hor_dis` | 0x18 | 1 | u8 |
| `ver_dis` | 0x19 | 1 | u8 |
| `display_mode` | 0x1A | 1 | u8 |
| `undefined` | 0x1B | 1 | u8 |

## `real_time_curves` (`curve`)

- Код: `0x20`; запись: 32 bytes; `Len_Dsc`: 11

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `mode` | 0x06 | 1 | u8 |
| `display_flags` | 0x07 | 1 | u8 |
| `area` | 0x08 | 8 | area |
| `y_central` | 0x10 | 2 | u16 |
| `vd_central` | 0x12 | 2 | u16 |
| `color` | 0x14 | 2 | u16 |
| `mul_y` | 0x16 | 2 | u16 |
| `chanel` | 0x18 | 1 | u8 |
| `dis_hor` | 0x19 | 1 | u8 |
| `pixel_scale` | 0x1A | 1 | u8 |
| `reserved` | 0x1B | 1 | u8 |

## `basic_graphics` (`graphics`)

- Код: `0x21`; запись: 32 bytes; `Len_Dsc`: 8

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `area` | 0x08 | 8 | area |
| `dashed_line_en` | 0x10 | 1 | u8 |
| `dash_set` | 0x11 | 4 | raw |
| `pixel_scale` | 0x15 | 1 | u8 |
| `undefined` | 0x16 | 10 | raw |

## `process_bar` (`bar`)

- Код: `0x23`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `xe` | 0x0C | 2 | u16 |
| `ye` | 0x0E | 2 | u16 |
| `border_color` | 0x10 | 2 | u16 |
| `fg_color` | 0x12 | 2 | u16 |
| `bg_color` | 0x14 | 2 | u16 |
| `v_max` | 0x16 | 2 | u16 |
| `v_min` | 0x18 | 2 | u16 |
| `mode` | 0x1A | 1 | u8 |
| `direction` | 0x1B | 1 | u8 |
| `data_type` | 0x1C | 1 | u8 |
| `reserved` | 0x1D | 1 | u8 |
| `vp_rt` | 0x1E | 2 | u16 |

## `zone_scrolling` (`zone`)

- Код: `0x24`; запись: 32 bytes; `Len_Dsc`: 7

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `xe` | 0x0C | 2 | u16 |
| `ye` | 0x0E | 2 | u16 |
| `dis_move` | 0x10 | 2 | u16 |
| `mode_move` | 0x12 | 1 | u8 |

## `qr_code` (`qr`)

- Код: `0x25`; запись: 32 bytes; `Len_Dsc`: 6

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `unit_pixels` | 0x0C | 2 | u16 |
| `fix_mode` | 0x10 | 1 | u8 |
| `reserved` | 0x11 | 1 | u8 |

## `brightness`

- Код: `0x26`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `area` | 0x08 | 8 | area |
| `reserved` | 0x10 | 16 | raw |

## `data_transmit` (`transmit`)

- Код: `0x30`; запись: 32 bytes; `Len_Dsc`: 13

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `auto_com_en` | 0x08 | 1 | u8 |
| `reserved` | 0x09 | 1 | u8 |
| `predefined_data` | 0x0A | 22 | raw |

## `video`

- Код: `0x31`; запись: 32 bytes; `Len_Dsc`: 8

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `vp` | 0x06 | 2 | u16 |
| `x` | 0x08 | 2 | u16 |
| `y` | 0x0A | 2 | u16 |
| `wide_x` | 0x0C | 2 | u16 |
| `wide_y` | 0x0E | 2 | u16 |
| `fps_video` | 0x10 | 1 | u8 |
| `type_video` | 0x11 | 1 | u8 |
| `file_id_icl` | 0x12 | 2 | u16 |
| `file_id_wae` | 0x14 | 2 | u16 |
| `reserved` | 0x16 | 10 | raw |

# Сенсорные контролы (13.bin)

Каждый виджет ниже доступен в YAML через `type:` (имя или код).
Смещения полей — байты от начала 32-байтовой записи display или записи touch.
Имена в колонке `Type` принимаются напрямую; псевдонимы в скобках — необязательные сокращения.

## `data_input`

- Код: `0xFE00`; запись: 64 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `v_type` | 0x13 | 1 | u8 |
| `n_int` | 0x14 | 1 | u8 |
| `n_dot` | 0x15 | 1 | u8 |
| `cursor_x` | 0x16 | 2 | u16 |
| `cursor_y` | 0x18 | 2 | u16 |
| `color` | 0x1A | 2 | u16 |
| `lib_id` | 0x1C | 1 | u8 |
| `font_hor` | 0x1D | 1 | u8 |
| `cursor_color` | 0x1E | 1 | u8 |
| `hide_en` | 0x1F | 1 | u8 |
| `marker_fe` | 0x20 | 1 | u8 |
| `kb_source` | 0x21 | 1 | u8 |
| `pic_kb` | 0x22 | 2 | u16 |
| `area_kb` | 0x24 | 8 | area |
| `position_x` | 0x2C | 2 | u16 |
| `position_y` | 0x2E | 2 | u16 |
| `marker_fe` | 0x30 | 1 | u8 |
| `limite_en` | 0x31 | 1 | u8 |
| `v_min` | 0x32 | 4 | u32 |
| `v_max` | 0x36 | 4 | u32 |
| `return_set` | 0x3A | 1 | u8 |
| `return_vp` | 0x3B | 2 | u16 |
| `return_data` | 0x3D | 2 | u16 |
| `layer_gama` | 0x3F | 1 | u8 |

## `popup_menu`

- Код: `0xFE01`; запись: 48 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `vp_mode` | 0x13 | 1 | u8 |
| `pic_menu` | 0x14 | 2 | u16 |
| `area_menu` | 0x16 | 8 | area |
| `menu_position_x` | 0x1E | 2 | u16 |
| `marker_fe` | 0x20 | 1 | u8 |
| `menu_position_y` | 0x21 | 2 | u16 |
| `translucent` | 0x23 | 1 | u8 |

## `incremental_adjustment`

- Код: `0xFE02`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `vp_mode` | 0x13 | 1 | u8 |
| `adj_mode` | 0x14 | 1 | u8 |
| `return_mode` | 0x15 | 1 | u8 |
| `adj_step` | 0x16 | 2 | u16 |
| `v_min` | 0x18 | 2 | u16 |
| `v_max` | 0x1A | 2 | u16 |
| `key_mode` | 0x1C | 1 | u8 |

## `drag_adjustment`

- Код: `0xFE03`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `adj_mode` | 0x13 | 1 | u8 |
| `area_adj` | 0x14 | 8 | area |
| `v_begin` | 0x1C | 2 | u16 |
| `v_end` | 0x1E | 2 | u16 |

## `return_key_code`

- Код: `0xFE05`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `tp_mode` | 0x13 | 1 | u8 |
| `key_code` | 0x14 | 2 | u16 |
| `hold_time` | 0x16 | 1 | u8 |

## `ascii_text_input`

- Код: `0xFE06`; запись: 64 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `vp_len_max` | 0x13 | 1 | u8 |
| `scan_mode` | 0x14 | 1 | u8 |
| `lib_id` | 0x15 | 1 | u8 |
| `font_hor` | 0x16 | 1 | u8 |
| `font_ver` | 0x17 | 1 | u8 |
| `cursor_color` | 0x18 | 1 | u8 |
| `color` | 0x19 | 2 | u16 |
| `scan_area_start_x` | 0x1B | 2 | u16 |
| `scan_area_start_y` | 0x1D | 2 | u16 |
| `scan_return_mode` | 0x1F | 1 | u8 |
| `marker_fe` | 0x20 | 1 | u8 |
| `scan_area_end_x` | 0x21 | 2 | u16 |
| `scan_area_end_y` | 0x23 | 2 | u16 |
| `kb_source` | 0x25 | 1 | u8 |
| `pic_kb` | 0x26 | 2 | u16 |
| `area_kb` | 0x28 | 8 | area |
| `marker_fe` | 0x30 | 1 | u8 |
| `area_kb_position_x` | 0x31 | 2 | u16 |
| `area_kb_position_y` | 0x33 | 2 | u16 |
| `display_en` | 0x35 | 1 | u8 |
| `layer_gama` | 0x36 | 1 | u8 |

## `gbk_input`

- Код: `0xFE06`; запись: 64 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `vp_len_max` | 0x13 | 1 | u8 |
| `scan_mode` | 0x14 | 1 | u8 |
| `lib_gbk1` | 0x15 | 1 | u8 |
| `lib_gbk2` | 0x16 | 1 | u8 |
| `font_scale1` | 0x17 | 1 | u8 |
| `font_scale2` | 0x18 | 1 | u8 |
| `cursor_color` | 0x19 | 1 | u8 |
| `color0` | 0x1A | 2 | u16 |
| `color1` | 0x1C | 2 | u16 |
| `py_display_mode` | 0x1E | 1 | u8 |
| `scan_return_mode` | 0x1F | 1 | u8 |
| `marker_fe` | 0x20 | 1 | u8 |
| `scan0_area_start_x` | 0x21 | 2 | u16 |
| `scan0_area_start_y` | 0x23 | 2 | u16 |
| `scan0_area_end_x` | 0x25 | 2 | u16 |
| `scan0_area_end_y` | 0x27 | 2 | u16 |
| `scan1_area_start_x` | 0x29 | 2 | u16 |
| `scan1_area_start_y` | 0x2B | 2 | u16 |
| `scan_dis` | 0x2D | 1 | u8 |
| `zero` | 0x2E | 1 | raw |
| `kb_source` | 0x2F | 1 | u8 |
| `marker_fe` | 0x30 | 1 | u8 |
| `pic_kb` | 0x31 | 2 | u16 |
| `area_kb` | 0x33 | 8 | area |
| `area_kb_position_x` | 0x3B | 2 | u16 |
| `area_kb_position_y` | 0x3D | 2 | u16 |
| `scan_mode2` | 0x3F | 1 | u8 |

## `synchrodata_return`

- Код: `0xFE08`; запись: 48 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `tp_on_mode` | 0x11 | 1 | u8 |
| `vp1s` | 0x12 | 2 | u16 |
| `vp1t` | 0x14 | 2 | u16 |
| `zero` | 0x16 | 1 | raw |
| `len1` | 0x17 | 1 | u8 |
| `marker_fe` | 0x18 | 1 | u8 |
| `tp_on_continue_mode` | 0x19 | 1 | u8 |
| `vp2s` | 0x1A | 2 | u16 |
| `vp2t` | 0x1C | 2 | u16 |
| `zero` | 0x1E | 1 | raw |
| `len2` | 0x1F | 1 | u8 |
| `marker_fe` | 0x20 | 1 | u8 |
| `tp_off_mode` | 0x21 | 1 | u8 |
| `vp3s` | 0x22 | 2 | u16 |
| `vp3t` | 0x24 | 2 | u16 |
| `zero` | 0x26 | 1 | raw |
| `len3` | 0x27 | 1 | u8 |
| `reserved` | 0x28 | 8 | raw |

## `rotation_adjustment`

- Код: `0xFE09`; запись: 48 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `data_format` | 0x13 | 1 | u8 |
| `center_x` | 0x14 | 2 | u16 |
| `center_y` | 0x16 | 2 | u16 |
| `r0` | 0x18 | 2 | u16 |
| `r1` | 0x1A | 2 | u16 |
| `a0` | 0x1C | 2 | u16 |
| `v_begin` | 0x1E | 2 | u16 |
| `marker_fe` | 0x20 | 1 | u8 |
| `a1` | 0x21 | 2 | u16 |
| `v_end` | 0x23 | 2 | u16 |

## `sliding_adjustment`

- Код: `0xFE0A`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `adj_mode` | 0x13 | 1 | u8 |
| `step_dis` | 0x14 | 1 | u8 |

## `page_sliding`

- Код: `0xFE0B`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `pic_front` | 0x11 | 2 | u16 |
| `gest_pic_next` | 0x13 | 2 | u16 |
| `pic_area_ys` | 0x15 | 2 | u16 |
| `pic_area_ye` | 0x17 | 2 | u16 |
| `push_speed_set` | 0x19 | 1 | u8 |
| `push_dis_set` | 0x1A | 2 | u16 |
| `fb_en` | 0x1C | 1 | u8 |
| `end_carton_speed` | 0x1D | 1 | u8 |

## `slide_icon_sel`

- Код: `0xFE0C`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `adj_mode` | 0x13 | 1 | u8 |
| `tp_page_id_icon` | 0x14 | 2 | u16 |
| `reserved` | 0x16 | 10 | raw |

## `bit_button`

- Код: `0xFE0D`; запись: 32 bytes

| Поле | Смещение | Размер | Вид |
|---|---:|---:|---|
| `pic_id` | 0x00 | 2 | u16 |
| `tp_area` | 0x02 | 8 | area |
| `pic_next` | 0x0A | 2 | u16 |
| `pic_on` | 0x0C | 2 | u16 |
| `tp_code` | 0x0E | 2 | u16 |
| `marker_fe` | 0x10 | 1 | u8 |
| `vp` | 0x11 | 2 | u16 |
| `bit_pos` | 0x13 | 1 | u8 |
| `adj_mode` | 0x14 | 1 | u8 |
