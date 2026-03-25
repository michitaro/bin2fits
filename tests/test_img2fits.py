from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits

from img2fits import load_raw_image, resolve_image_spec, write_fits


def generate_raw_file(
    directory: Path,
    name: str,
    data: np.ndarray,
    byte_order: str = "little",
) -> tuple[Path, np.ndarray]:
    file_path = directory / name
    dtype = data.dtype.newbyteorder("<" if byte_order == "little" else ">")
    encoded = np.asarray(data, dtype=dtype)
    encoded.tofile(file_path)
    return file_path, encoded


def test_load_raw_image_with_explicit_spec(tmp_path: Path) -> None:
    source = np.arange(12, dtype=np.uint16).reshape(3, 4)
    raw_path, _ = generate_raw_file(tmp_path, "explicit_u16.raw", source)

    image = load_raw_image(
        input_path=raw_path,
        height=3,
        width=4,
        bit_depth=16,
        byte_order="little",
    )

    assert image.shape == (3, 4)
    assert np.array_equal(image, source)


def test_dimension_auto_detects_missing_width(tmp_path: Path) -> None:
    source = np.arange(12, dtype=np.uint16).reshape(3, 4)
    raw_path, _ = generate_raw_file(tmp_path, "auto_width.raw", source)

    spec = resolve_image_spec(
        input_path=raw_path,
        height=3,
        width=-1,
        bit_depth=16,
        byte_order="little",
    )

    assert spec.height == 3
    assert spec.width == 4
    assert spec.bit_depth == 16


def test_bit_depth_is_auto_detected_from_known_dimensions(tmp_path: Path) -> None:
    source = np.arange(12, dtype=np.uint16).reshape(3, 4)
    raw_path, _ = generate_raw_file(tmp_path, "auto_bit_depth.raw", source)

    spec = resolve_image_spec(
        input_path=raw_path,
        height=3,
        width=4,
        bit_depth=None,
        byte_order="little",
    )

    assert spec.bit_depth == 16
    assert spec.height == 3
    assert spec.width == 4


def test_auto_bit_depth_raises_when_ambiguous(tmp_path: Path) -> None:
    source = np.arange(12, dtype=np.uint8).reshape(3, 4)
    raw_path, _ = generate_raw_file(tmp_path, "ambiguous.raw", source)

    with pytest.raises(ValueError, match="Please specify --bit-depth explicitly"):
        resolve_image_spec(
            input_path=raw_path,
            height=3,
            width=-1,
            bit_depth=None,
            byte_order="little",
        )


def test_write_fits_round_trip(tmp_path: Path) -> None:
    source = np.arange(12, dtype=np.uint16).reshape(3, 4)
    output_path = tmp_path / "round_trip.fits"

    write_fits(source, output_path)

    restored = fits.getdata(output_path)
    assert np.array_equal(restored, source)


def test_write_fits_always_overwrites_existing_file(tmp_path: Path) -> None:
    first = np.arange(12, dtype=np.uint16).reshape(3, 4)
    second = (np.arange(12, dtype=np.uint16) + 100).reshape(3, 4)
    output_path = tmp_path / "overwrite.fits"

    write_fits(first, output_path)
    write_fits(second, output_path)

    restored = fits.getdata(output_path)
    assert np.array_equal(restored, second)