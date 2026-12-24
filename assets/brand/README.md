# Banner and social image

| File | Use |
|---|---|
| `banner-light.png` | README banner, shown on both of GitHub's themes, 2560 x 1000 |
| `banner-dark.png` | Spare dark version, not used in the README, 2560 x 1000 |
| `social-preview.png` | Link preview, 1280 x 640. Upload it on GitHub under Settings > General > Social preview |
| `source/brand.html` | Editable source for all three |

**Idea:** the report sheet is the shop. A small business gets looked over like a building in a home inspection, and the findings are numbered in the order to fix them: 1 a fake invoice in the letter slot, 2 the computer with your files, 3 a key someone still has.

## Export

Edit `source/brand.html`, then run this from the repository root with Chrome (use the full path to Chrome if `chrome` isn't found). Replace `/path/to/repo` with the full path to your copy.

```bash
SRC="file:///path/to/repo/assets/brand/source/brand.html"
OUT="/path/to/repo/assets/brand"
chrome --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=1280,500 --screenshot="$OUT/banner-light.png" "$SRC?light"
chrome --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=1280,500 --screenshot="$OUT/banner-dark.png" "$SRC?dark"
chrome --headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size=1280,640 --screenshot="$OUT/social-preview.png" "$SRC?social"
```

Colours and type come from [the design spec](../../docs/design/spec.md).

## Licences

- The drawing and logo mark are original to this project and covered by its [MIT License](../../LICENSE). No stock images or icons are used.
- The lettering is Public Sans, under the [SIL Open Font License 1.1](../../docs/design/prototype/fonts/OFL.txt). The source loads the copy in `docs/design/prototype/fonts/`.
