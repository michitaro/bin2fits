from __future__ import annotations

import argparse
from pathlib import Path
from typing import Final, Literal, NamedTuple

import numpy as np
from astropy.io import fits


ByteOrderPrefix = Literal["<", ">", "="]


BYTE_ORDER_PREFIX: Final[dict[str, ByteOrderPrefix]] = {
    "little": "<",
    "big": ">",
    "native": "=",
}

BIT_DEPTH_TO_DTYPE = {
    8: "uint8",
    16: "uint16",
    32: "uint32",
}


class ImageSpec(NamedTuple):
    width: int
    height: int
    bit_depth: int
    dtype: np.dtype


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a headerless raw image binary into a FITS file."
    )
    parser.add_argument("input", type=Path, help="Path to the raw binary file")
    parser.add_argument("output", type=Path, help="Path to the output FITS file")
    parser.add_argument(
        "-b",
        "--bit-depth",
        type=int,
        choices=tuple(BIT_DEPTH_TO_DTYPE),
        help="Bit depth of each pixel in the raw binary. Auto-detected when omitted",
    )
    parser.add_argument(
        "-d",
        "--dimension",
        nargs=2,
        type=int,
        metavar=("HEIGHT", "WIDTH"),
        required=True,
        help="Image dimensions as HEIGHT WIDTH. Use -1 for one side to auto-detect",
    )
    parser.add_argument(
        "--byte-order",
        choices=tuple(BYTE_ORDER_PREFIX),
        default="little",
        help="Byte order used by the raw binary",
    )
    return parser.parse_args()


def expected_size(width: int, height: int, dtype: np.dtype) -> int:
    return width * height * dtype.itemsize


def resolve_dimensions(
    file_size: int,
    width: int,
    height: int,
    dtype: np.dtype,
) -> tuple[int, int]:
    if width == -1 and height == -1:
        raise ValueError("Only one side of --dimension can be -1.")

    if width == 0 or height == 0 or width < -1 or height < -1:
        raise ValueError("Each value in --dimension must be a positive integer or -1.")

    if file_size % dtype.itemsize != 0:
        raise ValueError(
            "Input size is not divisible by the bytes per pixel for the selected bit depth."
        )

    total_pixels = file_size // dtype.itemsize

    if width == -1:
        if total_pixels % height != 0:
            raise ValueError(
                "Cannot auto-detect width because file size is not divisible by the given height."
            )
        width = total_pixels // height
    elif height == -1:
        if total_pixels % width != 0:
            raise ValueError(
                "Cannot auto-detect height because file size is not divisible by the given width."
            )
        height = total_pixels // width

    return width, height


def resolve_image_spec(
    input_path: Path,
    height: int,
    width: int,
    bit_depth: int | None,
    byte_order: str,
) -> ImageSpec:
    file_size = input_path.stat().st_size
    bit_depth_candidates = [bit_depth] if bit_depth is not None else list(BIT_DEPTH_TO_DTYPE)
    matches: list[ImageSpec] = []

    for candidate_bit_depth in bit_depth_candidates:
        dtype = np.dtype(BIT_DEPTH_TO_DTYPE[candidate_bit_depth]).newbyteorder(
            BYTE_ORDER_PREFIX[byte_order]
        )

        try:
            resolved_width, resolved_height = resolve_dimensions(
                file_size=file_size,
                width=width,
                height=height,
                dtype=dtype,
            )
        except ValueError:
            continue

        if expected_size(resolved_width, resolved_height, dtype) == file_size:
            matches.append(
                ImageSpec(
                    width=resolved_width,
                    height=resolved_height,
                    bit_depth=candidate_bit_depth,
                    dtype=dtype,
                )
            )

    if not matches:
        raise ValueError("Could not determine a valid combination of bit depth and dimensions.")

    if bit_depth is None and len(matches) > 1:
        choices = ", ".join(
            f"{match.bit_depth}-bit with {match.height}x{match.width}" for match in matches
        )
        raise ValueError(
            "Bit depth could not be auto-detected unambiguously. "
            f"Possible matches: {choices}. Please specify --bit-depth explicitly."
        )

    return matches[0]


def load_raw_image(
    input_path: Path,
    height: int,
    width: int,
    bit_depth: int | None,
    byte_order: str,
) -> np.ndarray:
    image_spec = resolve_image_spec(
        input_path=input_path,
        height=height,
        width=width,
        bit_depth=bit_depth,
        byte_order=byte_order,
    )
    dtype_name = BIT_DEPTH_TO_DTYPE[image_spec.bit_depth]
    expected_bytes = expected_size(image_spec.width, image_spec.height, image_spec.dtype)
    actual_bytes = input_path.stat().st_size

    if actual_bytes != expected_bytes:
        raise ValueError(
            "Input size does not match the expected raw image size: "
            f"expected {expected_bytes} bytes for {image_spec.width}x{image_spec.height} {dtype_name}, "
            f"got {actual_bytes} bytes."
        )

    data = np.fromfile(input_path, dtype=image_spec.dtype)
    return data.reshape((image_spec.height, image_spec.width))


def write_fits(data: np.ndarray, output_path: Path) -> None:
    hdu = fits.PrimaryHDU(data=data)
    hdu.header["BUNIT"] = "ADU"
    hdu.header["HISTORY"] = "Converted from headerless raw binary by img2fits.py"
    hdu.writeto(output_path, overwrite=True)


def main() -> int:
    args = parse_args()
    height, width = args.dimension
    image = load_raw_image(
        input_path=args.input,
        width=width,
        height=height,
        bit_depth=args.bit_depth,
        byte_order=args.byte_order,
    )
    write_fits(image, args.output)
    print(f"Wrote FITS file: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())