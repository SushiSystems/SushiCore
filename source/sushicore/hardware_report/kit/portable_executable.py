# portable_executable.py
# SushiCore - https://github.com/SushiSystems/SushiCore
# Copyright (c) 2026-present Mustafa Garip & Sushi Systems
# Licensed under the Apache License 2.0. See LICENSE.
"""Reads from a Windows program the names of the libraries it loads when it starts."""

from __future__ import annotations

import struct

from ..errors import KitError

K_DOS_MAGIC = b"MZ"
K_PE_MAGIC = b"PE\0\0"
#: Where the DOS header keeps the offset of the PE header.
K_PE_OFFSET = 0x3C
K_FILE_HEADER_SIZE = 20
K_SECTION_SIZE = 40
K_IMPORT_SIZE = 20
#: The optional header's magic of a 64-bit image, and where its data directories start.
K_PE64 = 0x20B
K_PE64_DIRECTORIES = 112
K_PE32_DIRECTORIES = 96


def imported_libraries(image: bytes) -> list[str]:
    """Returns the library names in the import table of the Windows image *image*, in its order.

    A library the program loads later by name is not in the table.

    Raises:
        KitError: The bytes are no Windows image, or its headers point outside it.
    """
    try:
        return _names(image)
    except (struct.error, ValueError) as error:
        raise KitError(f"not a readable Windows program: {error}") from error


def _names(image: bytes) -> list[str]:
    """Walks the headers to the import table and returns the names it points at."""
    if image[:2] != K_DOS_MAGIC:
        raise ValueError("no DOS header")
    pe = struct.unpack_from("<I", image, K_PE_OFFSET)[0]
    if image[pe:pe + 4] != K_PE_MAGIC:
        raise ValueError("no PE header")
    sections, optional_size = struct.unpack_from("<2xH12xH", image, pe + 4)
    optional = pe + 4 + K_FILE_HEADER_SIZE
    wide = struct.unpack_from("<H", image, optional)[0] == K_PE64
    directories = optional + (K_PE64_DIRECTORIES if wide else K_PE32_DIRECTORIES)
    table = struct.unpack_from("<I", image, directories + 8)[0]
    if table == 0:
        return []
    ranges = [struct.unpack_from("<8xIIII", image, optional + optional_size + i * K_SECTION_SIZE)
              for i in range(sections)]
    names = []
    entry = _offset(ranges, table)
    while (name := struct.unpack_from("<12xI4x", image, entry)[0]) != 0:
        start = _offset(ranges, name)
        names.append(image[start:image.index(b"\0", start)].decode("ascii"))
        entry += K_IMPORT_SIZE
    return names


def _offset(ranges: list[tuple[int, ...]], address: int) -> int:
    """Returns the place in the file of an address of the loaded image."""
    for _, loaded, size, stored in ranges:
        if loaded <= address < loaded + size:
            return address - loaded + stored
    raise ValueError(f"the address {address:#x} is in no section")
