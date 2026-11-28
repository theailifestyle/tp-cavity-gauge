# Universal Sliding Ceramic Toilet Paper Cavity Gauge

A compact, zero-support, 5-part 3D-printed sliding measuring jig for accurately measuring any recessed vintage ceramic toilet paper holder in one pass — **with zero offset math**.

Insert the gauge flush against the ceramic tile, slide the right carriage out to the opposite wall, push the coplanar left/right dimple feeler arms until their Ø11 mm nubs drop into the ceramic roller dimples, slide the center back-wall probe until it touches the back of the recess, and read all four dimensions directly off the bold pointer arrows.

![Build Plate Preview](images/plate_preview.png)

## Ready for MakerWorld

- **[`tp_cavity_gauge_makerworld.3mf`](tp_cavity_gauge_makerworld.3mf)** — Pre-sliced Bambu Studio Print Profile ready to upload straight to MakerWorld (**Bambu Lab P2S 0.4 mm nozzle**, `0.16 mm High Quality`, Bambu PLA Basic, **25.1 g**, **no supports**, **no brim**).
- **`models/`** — Raw CAD multi-body `.3mf`, `.step` (for remixing), and `.stl` files.
- **`cad/design.py`** — Fully parametric Python (`build123d`) CAD source.

## What It Measures (Direct Zero-Offset Readouts)

| Measurement | Range | Resolution | Pointer Arrow |
| --- | --- | --- | --- |
| **Inner Cavity Width (`W`)** | `105 – 140 mm` | `1 mm` ticks (`5 / 10 mm` bold) | `▼` on `Right_Carriage` |
| **Left Dimple Depth (`L`)** | `10 – 26 mm` | `1 mm` ticks (`5 mm` bold) | `▶` on `Base_Rail` |
| **Right Dimple Depth (`R`)** | `10 – 26 mm` | `1 mm` ticks (`5 mm` bold) | `◀` on `Right_Carriage` |
| **Back-Wall Depth (`Back`)** | `25 – 75 mm` | `1 mm` ticks (`5 / 10 mm` bold) | `▶` on `Base_Rail` |

![Assembled Top View](images/assembled_top.png)

## Included Parts (All Print Flat on `Z = 0`, Zero Supports)

1. **`Base_Rail`** — `184 mm` front ceramic bezel bar with `105–140 mm` width scale, `45°` horizontal X-dovetail rail, fixed Left Depth housing, center Back-Wall dovetail slot, and bold `▶` pointers for `L` and `Back`.
2. **`Right_Carriage`** — Slides smoothly along `Base_Rail` with a built-in compliant friction beam, bold `▼` width pointer (with center hairline groove), and bold `◀` pointer for `R`.
3. **`Left_Depth_Arm`** — Coplanar sliding arm with Ø11.0 mm circular ceramic dimple feeler nub (`10–26 mm` scale).
4. **`Right_Depth_Arm`** — Coplanar mirror twin inside `Right_Carriage` (`10–26 mm` scale, catches unequal left/right dimple depths).
5. **`Back_Depth_Probe`** — Center sliding depth stick (`25–75 mm` scale).

## Recommended Print Settings

- **Nozzle**: `0.4 mm`
- **Layer Height**: `0.16 mm` (keeps the `45°` sliding dovetails silky and the `1 mm` ticks sharp)
- **Wall Generator**: Arachne
- **Supports**: **None** (all dovetails are self-supporting `45°`)
- **Brim**: **None**
- **Material**: PLA or PETG (`~25 g` total)
- **Optional Pro Tip**: Wipe a dark Sharpie or acrylic paint pen over the debossed numbers/ticks and lightly clean the flat top face with isopropyl alcohol for high-contrast, steel-rule legibility.

## Assembly

1. Slide **`Right_Carriage`** onto **`Base_Rail`** from the **right end**.
2. Slide **`Left_Depth_Arm`** and **`Right_Depth_Arm`** into their top dovetail slots **from the back** (thumb tabs going in first so the Ø11 mm round dimple nubs stay on the ceramic side).
3. Slide **`Back_Depth_Probe`** into the center slot **from the front** (probe tip first).
