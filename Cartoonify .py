import cv2
import numpy as np
import argparse
import sys
from pathlib import Path


def smart_resize(img: np.ndarray, max_dim: int = 1920) -> tuple[np.ndarray, float]:
    h, w = img.shape[:2]
    scale = min(max_dim / max(h, w), 1.0)
    if scale < 1.0:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img, scale


def enhance_input(img: np.ndarray) -> np.ndarray:
    # Fix exposure per-region instead of globally — handles mixed lighting much better
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)

    # Flat cartoon regions look washed out without a small saturation push
    hsv = cv2.cvtColor(enhanced, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.25, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def denoise(img: np.ndarray) -> np.ndarray:
    # JPEG artifacts turn into noisy edges if we don't clean first
    return cv2.fastNlMeansDenoisingColored(img, None, 6, 6, 7, 21)


def edges_adaptive(gray: np.ndarray, thickness: int = 9) -> np.ndarray:
    blur = cv2.medianBlur(gray, 5)
    return cv2.adaptiveThreshold(
        blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, thickness, 9
    )


def edges_xdog(gray: np.ndarray) -> np.ndarray:
    # Subtract two Gaussians at very different scales — what's left is just the lines
    g1 = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), 0.5)
    g2 = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), 5.0)
    dog = np.clip(g1 - 0.98 * g2, 0, 255).astype(np.uint8)
    _, mask = cv2.threshold(dog, 10, 255, cv2.THRESH_BINARY_INV)
    return mask


def smooth_bilateral(img: np.ndarray, passes: int = 3) -> np.ndarray:
    out = img.copy()
    for _ in range(passes):
        out = cv2.bilateralFilter(out, 9, 75, 75)
    return out


def smooth_kmeans(img: np.ndarray, k: int = 12) -> np.ndarray:
    # Reduce the whole image to k colours — gives that flat hand-drawn shading
    data = img.reshape((-1, 3)).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(data, k, None, criteria, 5, cv2.KMEANS_PP_CENTERS)
    return centers[labels.flatten()].reshape(img.shape).astype(np.uint8)


def style_classic(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = edges_adaptive(gray, thickness=9)
    color = smooth_bilateral(img, passes=4)
    return cv2.bitwise_and(color, color, mask=edges)


def style_anime(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = edges_xdog(gray)
    color = smooth_bilateral(smooth_kmeans(img, k=10), passes=2)
    result = cv2.bitwise_and(color, color, mask=edges)
    # Nudge brightness and contrast up slightly — anime palettes tend to pop
    return cv2.convertScaleAbs(result, alpha=1.1, beta=8)


def style_sketch(img: np.ndarray) -> np.ndarray:
    _, sketch = cv2.pencilSketch(img, sigma_s=60, sigma_r=0.07, shade_factor=0.05)
    return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)


def style_pencil(img: np.ndarray) -> np.ndarray:
    color_sketch, _ = cv2.pencilSketch(img, sigma_s=50, sigma_r=0.09, shade_factor=0.02)
    return color_sketch


def style_watercolor(img: np.ndarray) -> np.ndarray:
    return cv2.watercolor(img, sigma_s=60, sigma_r=0.6)


def style_neon(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges_raw = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 40, 120)

    # Hard edges go into blue, a blurred version into green — together they read as cyan glow
    glow = cv2.GaussianBlur(edges_raw, (7, 7), 3)
    neon_edges = np.zeros_like(img)
    neon_edges[:, :, 0] = edges_raw
    neon_edges[:, :, 1] = glow

    dark_base = (smooth_bilateral(img, passes=3) * 0.3).astype(np.uint8)
    result = cv2.add(dark_base, neon_edges)

    # Second glow pass in red gives the edges a magenta fringe at the outer bloom
    glow2 = cv2.GaussianBlur(edges_raw, (15, 15), 6)
    neon2 = np.zeros_like(img)
    neon2[:, :, 2] = glow2
    return cv2.add(result, (neon2 * 0.6).astype(np.uint8))


STYLES = {
    "classic":    style_classic,
    "anime":      style_anime,
    "sketch":     style_sketch,
    "pencil":     style_pencil,
    "watercolor": style_watercolor,
    "neon":       style_neon,
}


def sharpen(img: np.ndarray) -> np.ndarray:
    kernel = np.array([[0, -0.5, 0], [-0.5, 3, -0.5], [0, -0.5, 0]])
    return cv2.filter2D(img, -1, kernel)


def add_watermark(img: np.ndarray, text: str = "cartoonify") -> np.ndarray:
    out = img.copy()
    h, w = out.shape[:2]
    scale = max(0.4, w / 2000)
    cv2.putText(out, text, (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, scale, (180, 180, 180), 1, cv2.LINE_AA)
    return out


def parse_args():
    p = argparse.ArgumentParser(
        description="Advanced cartoon/art-style converter",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    p.add_argument("image", help="Path to input image")
    p.add_argument(
        "--style", "-s",
        choices=list(STYLES.keys()),
        default="classic",
        help="Art style (default: classic)\n" + "\n".join(f"  {k}" for k in STYLES),
    )
    p.add_argument("--output", "-o", default=None, help="Output file path")
    p.add_argument("--all", action="store_true", help="Generate all styles")
    p.add_argument("--no-enhance", action="store_true", help="Skip input enhancement")
    p.add_argument("--no-sharpen", action="store_true", help="Skip output sharpening")
    p.add_argument("--show", action="store_true", help="Display result in a window")
    return p.parse_args()


def process(img: np.ndarray, style: str, enhance: bool = True, sharp: bool = True) -> np.ndarray:
    img, _ = smart_resize(img)
    if enhance:
        img = enhance_input(img)
        img = denoise(img)
    result = STYLES[style](img)
    if sharp:
        result = sharpen(result)
    return result


def save(result: np.ndarray, path: str):
    ext = Path(path).suffix.lower()
    params = []
    if ext in (".jpg", ".jpeg"):
        params = [cv2.IMWRITE_JPEG_QUALITY, 97]
    elif ext == ".png":
        params = [cv2.IMWRITE_PNG_COMPRESSION, 3]
    cv2.imwrite(path, result, params)
    print(f"  saved → {path}")


def main():
    args = parse_args()

    img = cv2.imread(args.image)
    if img is None:
        print(f"Error: cannot read '{args.image}'")
        sys.exit(1)

    stem = Path(args.image).stem
    enhance = not args.no_enhance
    sharp = not args.no_sharpen

    if args.all:
        print(f"Generating all {len(STYLES)} styles...")
        for name in STYLES:
            result = process(img.copy(), name, enhance, sharp)
            out_path = args.output or f"{stem}__{name}.jpg"
            if args.output:
                out_path = str(Path(args.output).with_stem(f"{Path(args.output).stem}__{name}"))
            save(result, out_path)
            if args.show:
                cv2.imshow(name, result)
    else:
        style = args.style
        print(f"Style: {style}")
        result = process(img.copy(), style, enhance, sharp)
        out_path = args.output or f"{stem}__{style}.jpg"
        save(result, out_path)
        if args.show:
            cv2.imshow(style, result)

    if args.show:
        print("Press any key to close windows.")
        cv2.waitKey(0)
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
