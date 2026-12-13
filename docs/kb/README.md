# Knowledge base

Machine-readable tables extracted from the DWIN vendor manuals. The PDFs are not
bundled; the YAML files here are the source of truth used by the compiler and by
`docs/en|ru/widgets.md`.

| File | Content |
|---|---|
| `system_vp.yaml` / `.md` | all 54 system variable registers of chapter 5, with sub-fields and examples |
| `touch_widgets.yaml` / `.md` | the 13 touch control types of chapter 6: record sizes, every field offset, the TP_Code scheme |
| `display_widgets.yaml` / `.md` | the 28 display control types of chapter 7: type byte, `Len_Dsc`, field offsets, the basic-graphics command set |
| `cfg_file.yaml` / `.md` | `T5LCFG*.CFG` byte map, `T5*.CRC` container, `CTPCFG`, `22.bin`, SD-card procedure, file-name table |
| `icl_format.yaml` / `.md` | `DGUS_3` image library container, per-image header, padding rules, legacy `.ico`, font formats |

The `.yaml` files are the source of truth for the compiler's field offsets; the `.md` files are
readable summaries. Where the manual contradicts the hardware, `docs/development.md` lists the
measured behaviour.
