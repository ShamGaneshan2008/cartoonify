# cartoonify

Advanced multi-style image-to-art converter built on OpenCV. Turns any photo into a cartoon, anime, sketch, watercolor, pencil drawing, or neon illustration — with smart preprocessing that adapts to each image before applying effects.

---

## Features

- **6 art styles** — classic cartoon, anime, sketch, pencil, watercolor, neon
- **Smart preprocessing** — CLAHE exposure correction, saturation boost, NL-means denoising
- **Adaptive edge detection** — XDoG, auto-threshold Canny, adaptive threshold (style-matched)
- **K-means color quantization** — flat anime-style shading with posterized palettes
- **Batch mode** — generate all 6 styles in one command
- **High-quality output** — JPEG @ 97, PNG @ compression 3, final sharpening pass
- **Zero dependencies beyond OpenCV + NumPy**

---

## Installation

```bash
pip install opencv-contrib-python numpy
```

> `opencv-contrib-python` is required (not `opencv-python`) — the `pencilSketch` and `watercolor` filters live in the contrib build.

---

## Usage

```bash
# Default style (classic)
python cartoonify.py photo.jpg

# Pick a specific style
python cartoonify.py photo.jpg --style anime

# Save to a custom path
python cartoonify.py photo.jpg --style neon --output my_neon.png

# Generate all 6 styles at once
python cartoonify.py photo.jpg --all

# Show result in a window after saving
python cartoonify.py photo.jpg --style watercolor --show

# Skip preprocessing (faster, lower quality)
python cartoonify.py photo.jpg --style sketch --no-enhance --no-sharpen
```

---

## Styles

| Style | Description | Best for |
|---|---|---|
| `classic` | Adaptive threshold edges + multi-pass bilateral filter | Portraits, general photos |
| `anime` | XDoG ink lines + k-means flat color shading | Faces, characters, landscapes |
| `sketch` | Grayscale pencil sketch via OpenCV pencilSketch | Line art, architectural shots |
| `pencil` | Coloured pencil variant of the sketch style | Portraits with texture |
| `watercolor` | OpenCV watercolor filter with soft bleeding edges | Nature, scenery, still life |
| `neon` | Canny edges rendered as glowing cyan/magenta on a dark base | Night scenes, urban, stylized art |

---

## CLI Reference

```
usage: cartoonify.py [-h] [--style STYLE] [--output OUTPUT] [--all]
                     [--no-enhance] [--no-sharpen] [--show]
                     image

positional arguments:
  image                 Path to input image

options:
  -h, --help            Show this help message and exit
  --style, -s           Art style: classic | anime | sketch | pencil | watercolor | neon
                        (default: classic)
  --output, -o          Output file path (default: <stem>__<style>.jpg)
  --all                 Generate all styles
  --no-enhance          Skip CLAHE + saturation boost + denoising
  --no-sharpen          Skip final unsharp-mask pass
  --show                Open result in a display window
```

---

## How it works

### Preprocessing pipeline (runs before every style)

1. **`smart_resize`** — caps at 1920px on the longest edge so bilateral filters don't become unusably slow on high-res photos
2. **`enhance_input`** — CLAHE on the LAB lightness channel corrects exposure; HSV saturation scaled ×1.25 so flat cartoon regions actually have colour
3. **`denoise`** — NL-means denoising removes JPEG compression artifacts that would otherwise create noisy edge maps

### Edge detectors

- **Adaptive threshold** — classic cartoon look, block-local thresholding handles mixed lighting
- **XDoG** (Extended Difference of Gaussians) — subtracts two Gaussians at different scales, produces clean ink-line edges used in anime/comic rendering
- **Auto-threshold Canny** — thresholds derived from the image's pixel median, adapts to each photo instead of hardcoded values

### Color layers

- **Multi-pass bilateral** — 3–4 passes at `d=9, σ=75` smooths colour while preserving hard edges
- **K-means quantization** — clusters all pixel colours into 10–12 centres, produces the flat shading characteristic of hand-drawn anime
- **OpenCV stylization / watercolor** — hardware-accelerated domain transform filters in contrib

### Output

- JPEG saved at quality 97 (vs default 95)
- PNG at compression level 3 (fast + small)
- Unsharp-mask sharpening kernel restores crispness lost in bilateral filtering

---

## What you could add next

These are solid next steps if you want to push it further:

- **`--strength` flag** — expose bilateral `sigma` and XDoG threshold as a single 0–1 intensity slider per style
- **Face-aware mode** — detect faces with a Haar/DNN detector and apply stronger smoothing to skin, sharper edges to hair/eyes
- **Batch folder processing** — `--input-dir` to run over a whole folder and output to `--output-dir`
- **Side-by-side comparison output** — stitch original + result horizontally before saving
- **GIF/video support** — process frame-by-frame with `cv2.VideoCapture`, apply style per frame
- **Custom colour palette** — `--palette hex,hex,hex` to force k-means to specific brand or aesthetic colours
- **GPU acceleration** — most OpenCV filters have `cv2.cuda` equivalents; drop-in swap for 5–10× speed on NVIDIA

---

## Project structure

```
cartoonify/
├── cartoonify.py       # Single-file pipeline — everything lives here
├── README.md
└── examples/           # Optional: store sample outputs here
    ├── photo__classic.jpg
    ├── photo__anime.jpg
    └── ...
```

---

## Requirements

- Python 3.10+
- opencv-contrib-python ≥ 4.8
- numpy ≥ 1.24

---

## License

MIT
