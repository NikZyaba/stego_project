import zlib
from typing import Optional
from core.utils import int_to_bytes, bytes_to_int, crc32_checksum, pad_bits

MAGIC_NUMBER = 0xDEADBEEF
HEADER_MIN_SIZE = 9
FLAG_COMPRESS = 1
FLAG_CHECKSUM = 2
FLAG_ENCRYPT = 4

def prepare_message(message: str, compress: bool = False, add_checksum: bool = True) -> bytes:
    raw = message.encode('utf-8')
    data = zlib.compress(raw) if compress else raw
    flags = 0
    if compress:
        flags |= FLAG_COMPRESS
    if add_checksum:
        flags |= FLAG_CHECKSUM
    length = len(data)
    header = int_to_bytes(MAGIC_NUMBER, 4) + bytes([flags]) + int_to_bytes(length, 4)
    if add_checksum:
        crc = crc32_checksum(data)
        header += int_to_bytes(crc, 4)
    return header + data

def extract_message(packet: bytes) -> str:
    if len(packet) < HEADER_MIN_SIZE:
        raise ValueError("Пакет слишком короткий")
    magic = bytes_to_int(packet[0:4])
    if magic != MAGIC_NUMBER:
        raise ValueError(f"Неверное магическое число: {hex(magic)}")
    flags = packet[4]
    has_checksum = bool(flags & FLAG_CHECKSUM)
    length = bytes_to_int(packet[5:9])
    offset = 9
    if has_checksum:
        if len(packet) < offset + 4:
            raise ValueError("Недостаточно данных для CRC")
        crc_stored = bytes_to_int(packet[offset:offset + 4])
        offset += 4
    else:
        crc_stored = None
    if len(packet) < offset + length:
        raise ValueError("Недостаточно данных для полезной нагрузки")
    data = packet[offset:offset + length]
    if has_checksum:
        crc_calc = crc32_checksum(data)
        if crc_calc != crc_stored:
            raise ValueError("Ошибка CRC: данные повреждены")
    compressed = bool(flags & FLAG_COMPRESS)
    if compressed:
        try:
            data = zlib.decompress(data)
        except zlib.error as e:
            raise ValueError(f"Ошибка распаковки: {e}")
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError as e:
        raise ValueError(f"Ошибка декодирования UTF-8: {e}")

def bits_from_prepared(prepared: bytes) -> str:
    from core.utils import pad_bits
    return pad_bits(prepared)