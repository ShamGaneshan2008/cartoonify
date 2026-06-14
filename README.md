<div align="center">

<img src="https://img.shields.io/badge/python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/OpenCV-4.8+-green?style=for-the-badge&logo=opencv&logoColor=white"/>
<img src="https://img.shields.io/badge/license-MIT-orange?style=for-the-badge"/>
<img src="https://img.shields.io/badge/styles-6-purple?style=for-the-badge"/>

<br/>
<br/>

```
  ██████╗ █████╗ ██████╗ ████████╗ ██████╗  ██████╗ ███╗   ██╗██╗███████╗██╗   ██╗
 ██╔════╝██╔══██╗██╔══██╗╚══██╔══╝██╔═══██╗██╔═══██╗████╗  ██║██║██╔════╝╚██╗ ██╔╝
 ██║     ███████║██████╔╝   ██║   ██║   ██║██║   ██║██╔██╗ ██║██║█████╗   ╚████╔╝ 
 ██║     ██╔══██║██╔══██╗   ██║   ██║   ██║██║   ██║██║╚██╗██║██║██╔══╝    ╚██╔╝  
 ╚██████╗██║  ██║██║  ██║   ██║   ╚██████╔╝╚██████╔╝██║ ╚████║██║██║        ██║   
  ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝    ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝╚═╝╚═╝        ╚═╝  
```

**Turn any photo into a cartoon, anime illustration, pencil sketch, watercolor, or neon art.**  
Smart preprocessing. Six art styles. Zero fuss.

</div>

---

## What it does

Feed it a photo. Get back art. The pipeline automatically corrects exposure, removes noise, and boosts saturation before any style is applied — so it looks good even on bad input.

```bash
python cartoonify.py photo.jpg --style anime
```

No config files. No API keys. Runs entirely on your machine with OpenCV.

---

## Install

```bash
pip install opencv-contrib-python numpy
```

> ⚠️ You need `opencv-contrib-python`, **not** `opencv-python`. The pencil, sketch, and watercolor filters only exist in the contrib build. If you get an `AttributeError` on `cv2.pencilSketch`, this is why.

---

## Quick start

```bash
# Default style — classic cartoon
python cartoonify.py photo.jpg

# Pick a specific style
python cartoonify.py photo.jpg --style anime

# Save to a specific path
python cartoonify.py photo.jpg --style neon --output neon_result.png

# Generate all 6 styles at once
python cartoonify.py photo.jpg --all

# View the result in a window right after saving
python cartoonify.py photo.jpg --style watercolor --show

# Speed run — skip preprocessing and sharpening
python cartoonify.py photo.jpg --style sketch --no-enhance --no-sharpen
```

---

## Styles

| Style | Technique | Best for |
|:---:|---|---|
| 🎨 `classic` | Adaptive threshold edges + multi-pass bilateral filter | Portraits, everyday photos |
| 🌸 `anime` | XDoG ink lines + k-means flat colour shading | Faces, characters, landscapes |
| ✏️ `sketch` | Grayscale pencil sketch via OpenCV pencilSketch | Architecture, line-heavy scenes |
| 🖍️ `pencil` | Coloured pencil variant of sketch | Portraits with texture |
| 🎨 `watercolor` | Soft bleeding watercolor wash | Nature, scenery, still life |
| 🌆 `neon` | Glowing cyan/magenta edges on a darkened base | Urban, night shots, stylised art |

---

## How the pipeline works

Every image — regardless of style — goes through the same preprocessing chain before anything artistic happens:

```
Input image
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  1. Smart Resize      Cap at 1920px on longest edge     │
│  2. CLAHE             Per-region exposure correction     │
│  3. Saturation Boost  +25% in HSV so colours pop        │
│  4. NL-Means Denoise  Remove JPEG artifacts first        │
└─────────────────────────────────────────────────────────┘
    │
    ▼
  Style (classic / anime / sketch / pencil / watercolor / neon)
    │
    ▼
  Unsharp-mask sharpening pass
    │
    ▼
Output image  (JPEG @ 97 quality  /  PNG @ compression 3)
```

**Why this matters:**  
Most cartoon scripts apply effects directly to the raw image. If the photo is slightly underexposed, the edges come out muddy. If it has JPEG compression artifacts, those turn into noisy false edges. The preprocessing step fixes that before the style runs, which is most of what makes the output look clean.

### Preprocessing in detail

**CLAHE (Contrast Limited Adaptive Histogram Equalization)**  
Applied to the L channel in LAB colour space. Unlike a global brightness curve, CLAHE works on small tiles, so it handles mixed lighting — a dark interior with a bright window — without blowing out highlights or crushing shadows.

**Saturation boost**  
After exposure correction, colours are lifted 25% in HSV. Flat cartoon regions look washed out at normal saturation; this counters that before the style runs.

**NL-Means denoising**  
Non-local means denoising compares pixel neighbourhoods across the whole image to remove noise, rather than just averaging with nearby pixels like a blur would. JPEG artifacts, sensor noise, and banding all get cleaned here.

### Edge detectors by style

| Style | Detector | Why |
|---|---|---|
| `classic` | Adaptive threshold | Local thresholding handles uneven lighting well |
| `anime` | XDoG (Extended Difference of Gaussians) | Subtracts two Gaussians at very different scales — what's left is clean ink-line edges |
| `sketch` / `pencil` | OpenCV pencilSketch | Built-in domain-transform filter tuned for drawn line output |
| `neon` | Canny with auto-threshold | Thresholds derived from the image median so it adapts per photo |

### Color treatment by style

| Style | Approach |
|---|---|
| `classic` | Multi-pass bilateral filter (4×) smooths colour while preserving hard edges |
| `anime` | K-means quantization to 10 colours → flat shading → 2-pass bilateral |
| `watercolor` | OpenCV domain-transform watercolor filter |
| `neon` | Darkened bilateral base (30%) + dual-channel glow overlay |

---

## CLI reference

```
usage: cartoonify.py [-h] [--style STYLE] [--output OUTPUT]
                     [--all] [--no-enhance] [--no-sharpen] [--show]
                     image

positional arguments:
  image               Path to the input image (JPG, PNG, WEBP, BMP)

options:
  -h, --help          Show this help message and exit

  --style, -s         Art style to apply. One of:
                        classic | anime | sketch | pencil | watercolor | neon
                      Default: classic

  --output, -o        Output file path.
                      Default: <stem>__<style>.jpg

  --all               Run all 6 styles and save each as a separate file.
                      Output names: <stem>__classic.jpg, <stem>__anime.jpg, etc.

  --no-enhance        Skip CLAHE + saturation boost + denoising.
                      Useful if your input is already clean or you need speed.

  --no-sharpen        Skip the final unsharp-mask pass.

  --show              Open the result in a display window after saving.
                      Press any key to close.
```

---

## Output format

| Format | Setting |
|---|---|
| JPEG | Quality 97 (vs OpenCV default of 95) |
| PNG | Compression level 3 (fast write, reasonable size) |
| Default filename | `<original_stem>__<style>.jpg` |
| Batch (`--all`) | One file per style, same naming pattern |

---

## What's next

Things worth adding if you want to push it further:

- **`--strength` flag** — expose the bilateral sigma and XDoG threshold as a single 0–1 dial so you can tune intensity per style without touching the code
- **Face-aware mode** — detect faces with a DNN detector and apply heavier smoothing to skin, sharper edges to eyes and hair; this is what makes phone cartoon filters look better than most OpenCV scripts
- **Folder batch mode** — `--input-dir` / `--output-dir` to process a whole photo dump at once
- **Side-by-side output** — stitch the original and result horizontally before saving, useful for sharing comparisons
- **Video support** — frame-by-frame processing with `cv2.VideoCapture`; drop `--no-enhance` since denoising every frame is slow
- **Custom palette** — `--palette "#ff0000,#00ff00,..."` to force k-means to specific colours; makes the anime style usable for brand work
- **GPU acceleration** — most filters have `cv2.cuda` equivalents; 5–10× speedup on NVIDIA hardware

---

## Requirements

| Package | Version |
|---|---|
| Python | 3.10+ |
| opencv-contrib-python | ≥ 4.8 |
| numpy | ≥ 1.24 |

---

## Project structure

```
cartoonify/
├── cartoonify.py       # Everything lives here — single file, no dependencies beyond OpenCV
├── README.md
└── examples/           # Drop sample outputs here if you want
    ├── photo__classic.jpg
    ├── photo__anime.jpg
    ├── photo__sketch.jpg
    ├── photo__pencil.jpg
    ├── photo__watercolor.jpg
    └── photo__neon.jpg
```

---

## License

MIT — do whatever you want with it.
