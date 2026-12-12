#!/usr/bin/env python3
"""Compress a Linux initrd into the KSHMLZ41 container.

The runtime only needs a small LZ4 block decoder.  This encoder is deliberately
dependency-free so a clean checkout can build a boot image without installing
python3-lz4.
"""
import argparse
import os
import struct
import sys
import zlib

MAGIC = b"KSHMLZ41"
HEADER_SIZE = 32
DEFAULT_BLOCK_SIZE = 1 << 20
MAX_RAW_SIZE = 256 << 20
MAX_BLOCK_SIZE = 8 << 20
COMPRESSED_MAGIC = (
    b"\x1f\x8b",                # gzip
    b"\xfd7zXZ\x00",            # xz
    b"\x28\xb5\x2f\xfd",        # zstd
    b"\x04\x22\x4d\x18",        # lz4 frame
    b"BZh",                     # bzip2
    MAGIC,
)


def _length_bytes(out, value):
    while value >= 255:
        out.append(255)
        value -= 255
    out.append(value)


def _emit_sequence(out, literals, offset, match_len):
    lit_len = len(literals)
    match_code = match_len - 4
    out.append((min(lit_len, 15) << 4) | min(match_code, 15))
    if lit_len >= 15:
        _length_bytes(out, lit_len - 15)
    out += literals
    out += struct.pack("<H", offset)
    if match_code >= 15:
        _length_bytes(out, match_code - 15)


def _emit_last_literals(out, literals):
    lit_len = len(literals)
    out.append(min(lit_len, 15) << 4)
    if lit_len >= 15:
        _length_bytes(out, lit_len - 15)
    out += literals


def compress_block(data):
    """Greedy LZ4 block encoder; the last 5 bytes stay literal."""
    size = len(data)
    if size == 0:
        return b"\x00"
    out = bytearray()
    table = {}
    anchor = 0
    pos = 0
    limit = max(0, size - 12)

    while pos <= limit:
        key = data[pos:pos + 4]
        candidate = table.get(key)
        table[key] = pos
        if candidate is not None and pos - candidate <= 0xFFFF:
            match_len = 4
            max_len = size - 5 - pos
            while (match_len < max_len and
                   data[candidate + match_len] == data[pos + match_len]):
                match_len += 1
            if match_len >= 4:
                _emit_sequence(out, data[anchor:pos], pos - candidate,
                               match_len)
                end = pos + match_len
                for update in range(pos + 1, min(end, limit + 1)):
                    table[data[update:update + 4]] = update
                pos = end
                anchor = pos
                continue
        pos += 1

    _emit_last_literals(out, data[anchor:])
    return bytes(out)


def decompress_block(data, expected):
    """Reference decoder used by the tests."""
    out = bytearray()
    pos = 0
    while pos < len(data):
        token = data[pos]
        pos += 1
        literal_len = token >> 4
        if literal_len == 15:
            while True:
                byte = data[pos]
                pos += 1
                literal_len += byte
                if byte != 255:
                    break
        if pos + literal_len > len(data):
            raise ValueError("literal overrun")
        out += data[pos:pos + literal_len]
        pos += literal_len
        if pos >= len(data):
            break
        if pos + 2 > len(data):
            raise ValueError("missing offset")
        offset = data[pos] | (data[pos + 1] << 8)
        pos += 2
        if offset == 0 or offset > len(out):
            raise ValueError("invalid offset")
        match_len = token & 0x0F
        if match_len == 15:
            while True:
                byte = data[pos]
                pos += 1
                match_len += byte
                if byte != 255:
                    break
        match_len += 4
        for _ in range(match_len):
            out.append(out[-offset])
    if len(out) != expected:
        raise ValueError("length mismatch: %d != %d" % (len(out), expected))
    return bytes(out)


def is_compressed(data):
    return any(data.startswith(magic) for magic in COMPRESSED_MAGIC)


def pack(raw, block_size=DEFAULT_BLOCK_SIZE):
    if not raw:
        raise ValueError("empty initrd")
    if len(raw) > MAX_RAW_SIZE:
        raise ValueError("initrd exceeds the 256 MiB decoder limit")
    if block_size <= 0 or block_size > MAX_BLOCK_SIZE:
        raise ValueError("block size must be between 1 and 8 MiB")

    blocks = []
    for offset in range(0, len(raw), block_size):
        blocks.append(compress_block(raw[offset:offset + block_size]))

    total_size = HEADER_SIZE + sum(4 + len(block) for block in blocks)
    header = bytearray(MAGIC)
    header += struct.pack("<IIIII", len(raw), block_size, len(blocks),
                          zlib.crc32(raw) & 0xFFFFFFFF, total_size)
    header += struct.pack("<I", zlib.crc32(header) & 0xFFFFFFFF)
    out = bytearray(header)
    for block in blocks:
        out += struct.pack("<I", len(block))
        out += block
    assert len(out) == total_size
    return bytes(out)


def parse_size(text):
    suffixes = {"k": 1 << 10, "m": 1 << 20}
    text = text.strip().lower()
    if text and text[-1] in suffixes:
        return int(text[:-1]) * suffixes[text[-1]]
    return int(text, 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="raw initrd")
    parser.add_argument("--output", required=True, help="output initrd")
    parser.add_argument("--block-size", type=parse_size,
                        default=DEFAULT_BLOCK_SIZE,
                        help="LZ4 block size (default: 1M)")
    parser.add_argument("--force", action="store_true",
                        help="compress even if the input is already compressed")
    args = parser.parse_args()

    with open(args.input, "rb") as src:
        raw = src.read()
    if not raw:
        print("empty initrd: %s" % args.input, file=sys.stderr)
        return 1
    if is_compressed(raw) and not args.force:
        with open(args.output, "wb") as dst:
            dst.write(raw)
        print("initrd already compressed, kept raw: %s" % args.output)
        return 0

    try:
        packed = pack(raw, args.block_size)
    except (ValueError, struct.error) as exc:
        print("cannot compress %s: %s" % (args.input, exc), file=sys.stderr)
        return 1

    if len(packed) >= len(raw):
        with open(args.output, "wb") as dst:
            dst.write(raw)
        print("initrd did not shrink (%d -> %d), kept raw" %
              (len(raw), len(packed)))
        return 0

    with open(args.output, "wb") as dst:
        dst.write(packed)
    os.chmod(args.output, 0o644)
    print("compressed initrd %d -> %d bytes (%.1f%%)" %
          (len(raw), len(packed), 100.0 * len(packed) / len(raw)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
