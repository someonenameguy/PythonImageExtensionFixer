from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass, field
from typing import NamedTuple, Optional

EQUIVALENT_EXTENSIONS: dict[str, frozenset[str]] = {
    ".jpeg": frozenset({".jpg", ".jpeg", ".jpe"}),
    ".tiff": frozenset({".tif", ".tiff"}),
}


class FileRename(NamedTuple):
    source: pathlib.Path
    destination: pathlib.Path


@dataclass(frozen=True)
class FilesEditionResult:
    number_of_edits: int
    edited_files: list[pathlib.Path] = field(default_factory=list)
    renames: list[FileRename] = field(default_factory=list)
    skipped_files: list[pathlib.Path] = field(default_factory=list)


def detect_image_extension(file_path: pathlib.Path) -> Optional[str]:
    """
    Detect an image's actual format from its magic bytes (header).
    Replaces stdlib `imghdr` (removed in Python 3.13).
    Returns an extension with a leading dot (e.g. '.png', '.jpeg') or None.
    """
    try:
        with file_path.open("rb") as f:
            header = f.read(32)
    except OSError:
        return None

    if len(header) < 2:
        return None

    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpeg"
    if header[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return ".webp"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return ".tiff"
    if header.startswith(b"BM"):
        return ".bmp"
    if header.startswith(b"\x00\x00\x01\x00"):
        return ".ico"

    return None


def _is_same_file(path_a: pathlib.Path, path_b: pathlib.Path) -> bool:
    try:
        return os.path.samefile(path_a, path_b)
    except OSError:
        return False


def _extension_matches(
    current_suffix: str,
    detected_ext: str,
    *,
    ignore_case: bool = True,
    allow_equivalent: bool = True,
) -> bool:
    normalized = current_suffix.lower() if ignore_case else current_suffix
    if normalized == detected_ext:
        return True

    if allow_equivalent and detected_ext in EQUIVALENT_EXTENSIONS:
        return normalized in EQUIVALENT_EXTENSIONS[detected_ext]

    return False


def fix_folders_images_extensions(
    folder: pathlib.Path,
    dry: bool = False,
    *,
    recursive: bool = False,
    ignore_case: bool = True,
    allow_equivalent: bool = True,
) -> FilesEditionResult:
    """
    Scans `folder` for image files whose filename extension mismatches their
    detected image format and renames them accordingly.

    :param folder: Target folder path wrapped in pathlib.Path.
    :param dry: When True, simulates renames without modifying files on disk.
    :param recursive: When True, scans subdirectories recursively.
    :param ignore_case: When True, treats '.PNG' as matching '.png'.
    :param allow_equivalent: When True, treats '.jpg' as valid for JPEG, '.tif' for TIFF.
    :return: FilesEditionResult containing edit count, source paths, rename pairs, and skipped collisions.
    """
    if not folder.is_dir():
        raise ValueError(f"Must get an actual folder to fix images: {folder}")

    edited_files: list[pathlib.Path] = []
    renames: list[FileRename] = []
    skipped_files: list[pathlib.Path] = []

    iterator = sorted(folder.rglob("*") if recursive else folder.iterdir())

    for image in iterator:
        if not image.is_file():
            continue

        detected_ext = detect_image_extension(image)
        if detected_ext is None:
            continue

        if _extension_matches(
            image.suffix,
            detected_ext,
            ignore_case=ignore_case,
            allow_equivalent=allow_equivalent,
        ):
            continue

        target_path = image.with_suffix(detected_ext)

        # Guard against silent overwrites on POSIX (while still allowing case-only
        # renames on case-insensitive filesystems like Windows/macOS)
        if target_path.exists() and not _is_same_file(image, target_path):
            skipped_files.append(image)
            continue

        if not dry:
            try:
                image.rename(target_path)
            except OSError:
                skipped_files.append(image)
                continue

        edited_files.append(image)
        renames.append(FileRename(source=image, destination=target_path))

    return FilesEditionResult(
        number_of_edits=len(edited_files),
        edited_files=edited_files,
        renames=renames,
        skipped_files=skipped_files,
    )
