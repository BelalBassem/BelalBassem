"""Prepare a grayscale portrait with a transparent background."""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from rembg import new_session, remove

ROOT = Path(__file__).resolve().parents[1]


def prepare_photo(source: Path) -> Image.Image:
    register_heif_opener()
    with Image.open(source) as image:
        photo = ImageOps.exif_transpose(image).convert("RGBA")
    photo.thumbnail((1200, 1200), Image.Resampling.LANCZOS)

    foreground = remove(photo, session=new_session("u2netp"))
    alpha = foreground.getchannel("A")
    bounds = alpha.point(lambda value: 255 if value >= 128 else 0).getbbox()
    if bounds is None:
        raise ValueError("No foreground detected in the source photo")

    gray = ImageOps.grayscale(photo)
    contrast = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(np.asarray(gray))
    tones = Image.blend(gray, Image.fromarray(contrast), 0.4)
    isolated = Image.merge("LA", (tones, alpha))
    return ImageOps.expand(isolated.crop(bounds), border=12, fill=(0, 0))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=ROOT / "source-photo.heic")
    parser.add_argument("--output", type=Path, default=ROOT / "source-prepped.png")
    args = parser.parse_args()

    prepare_photo(args.source).save(args.output)
    print(f"Prepared {args.output}")


if __name__ == "__main__":
    main()
