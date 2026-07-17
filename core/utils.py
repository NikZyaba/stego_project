import zlib
from typing import Union

def int_to_bytes(value: int, length: int = 4) -> bytes:
    if value < 0:
        raise ValueError("Число должно быть неотрицательным")
    return value.to_bytes(length, byteorder='big')

def bytes_to_int(data: bytes) -> int:
    return int.from_bytes(data, byteorder='big')

def crc32_checksum(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF

def pad_bits(data: bytes) -> str:
    return ''.join(f'{b:08b}' for b in data)

def bits_to_bytes(bits: str) -> bytes:
    bits = bits.strip()
    if not all(c in '01' for c in bits):
        raise ValueError("Строка должна содержать только символы '0' и '1'")
    full_bytes_len = (len(bits) // 8) * 8
    bits = bits[:full_bytes_len]
    return bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))

def check_message_fits(message_bits: str, capacity: int) -> bool:
    return len(message_bits) <= capacity