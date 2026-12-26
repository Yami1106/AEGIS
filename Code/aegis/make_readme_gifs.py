"""Make the short animated GIFs shown in the repository README from the rendered AEGIS videos in Videos/.

    python Code/aegis/make_readme_gifs.py          # needs opencv-python and pillow; writes Videos/gifs/*.gif

Each GIF is a sped-up, downscaled excerpt of one video (no new simulation is flown).
"""
from pathlib import Path

import cv2
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
VID, OUT = ROOT / "Videos", ROOT / "Videos" / "gifs"

# name: (source video, crop box (x0, y0, x1, y1) in source pixels or None, output width, speed-up, output fps, start s, end s)
CLIPS = {
    "aegis_delivery": ("aegis_place_vs_l1.mp4", (960, 0, 1920, 1080), 380, 2.5, 10, 0.0, 27.0),
    "aegis_vs_l1": ("aegis_place_vs_l1.mp4", None, 640, 2.5, 8, 0.0, 27.0),
    "aegis_vs_no_gradual_turning": ("aegis_place_vs_v4.mp4", None, 640, 2.5, 8, 0.0, 27.0),
    "aegis_failure_case": ("aegis_place_failure.mp4", None, 640, 2.5, 8, 0.0, 27.0),
    "aegis_corner_slowmo": ("aegis_zigzag_corner_slowmo_0.25x.mp4", None, 640, 2.0, 12, 0.0, 16.0),
}


def frames(src, crop, width, speed, fps, t0, t1):
    cap = cv2.VideoCapture(str(src))
    fps_in = cap.get(cv2.CAP_PROP_FPS)
    n_in = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    step = speed * fps_in / fps                     # source frames per output frame
    k = t0 * fps_in
    while k < min(t1 * fps_in, n_in - 1):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(k)))
        ok, f = cap.read()
        if not ok:
            break
        if crop:
            x0, y0, x1, y1 = crop
            f = f[y0:y1, x0:x1]
        h = int(round(width * f.shape[0] / f.shape[1] / 2) * 2)
        f = cv2.resize(f, (width, h), interpolation=cv2.INTER_AREA)
        yield Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        k += step
    cap.release()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (video, crop, width, speed, fps, t0, t1) in CLIPS.items():
        imgs = list(frames(VID / video, crop, width, speed, fps, t0, t1))
        # one shared palette (from a few frames) keeps colours stable from frame to frame
        sample = Image.new("RGB", (imgs[0].width, imgs[0].height * 4))
        for i, j in enumerate((0, len(imgs) // 3, 2 * len(imgs) // 3, len(imgs) - 1)):
            sample.paste(imgs[j], (0, i * imgs[0].height))
        pal = sample.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
        q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
        path = OUT / f"{name}.gif"
        q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 / fps), loop=0, optimize=True)
        print(f"{path.name}: {len(q)} frames, {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

# Cups_Y1106
