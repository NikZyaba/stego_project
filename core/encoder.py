import numpy as np
from typing import Optional
from core.transform import prepare_message, bits_from_prepared, FLAG_ENCRYPT, FLAG_CHECKSUM
from core.utils import int_to_bytes, bytes_to_int, pad_bits
from core.crypto import encrypt

def embed_bits(array: np.ndarray, bits: str, start_channel: int = 0, use_alpha: bool = False) -> np.ndarray:
    if array.ndim != 3:
        raise ValueError("Массив должен быть трёхмерным (height, width, channels)")
    h, w, c = array.shape
    max_channels = 3 + (1 if use_alpha else 0)
    end_channel = min(c, max_channels)
    if start_channel >= end_channel:
        raise ValueError(f"start_channel ({start_channel}) >= end_channel ({end_channel}), нет доступных каналов")
    available_channels = end_channel - start_channel
    capacity = h * w * available_channels
    if len(bits) > capacity:
        raise ValueError(f"Битовая строка длиной {len(bits)} превышает ёмкость {capacity}")
    result = array.copy().astype(np.uint8)
    flat = result.ravel()
    for i, bit_char in enumerate(bits):
        bit = int(bit_char)
        pixel_index = i // available_channels
        channel_offset = start_channel + (i % available_channels)
        global_index = pixel_index * c + channel_offset
        flat[global_index] = (flat[global_index] & 0xFE) | bit
    return result

def embed_message(array: np.ndarray, message: str,
                  password: Optional[str] = None,
                  compress: bool = False,
                  add_checksum: bool = True,
                  start_channel: int = 0,
                  use_alpha: bool = False) -> np.ndarray:
    packet = prepare_message(message, compress=compress, add_checksum=add_checksum)

    if password is not None:
        flags = packet[4]
        has_crc = bool(flags & FLAG_CHECKSUM)
        header_len = 9 + (4 if has_crc else 0)
        if len(packet) < header_len:
            raise ValueError("Некорректный пакет")
        header = packet[:header_len]
        data = packet[header_len:]
        encrypted_data = encrypt(data, password)
        new_length = len(encrypted_data)
        new_flags = flags | FLAG_ENCRYPT
        new_header = packet[:4] + bytes([new_flags]) + int_to_bytes(new_length, 4)
        if has_crc:
            crc_bytes = packet[9:13]
            new_header += crc_bytes
        packet = new_header + encrypted_data

    bits = bits_from_prepared(packet)
    h, w, c = array.shape
    max_channels = 3 + (1 if use_alpha else 0)
    end_channel = min(c, max_channels)
    available = end_channel - start_channel
    if available <= 0:
        raise ValueError("Нет доступных каналов для встраивания")
    capacity = h * w * available
    if len(bits) > capacity:
        raise ValueError(f"Сообщение требует {len(bits)} бит, доступно {capacity}")
    return embed_bits(array, bits, start_channel=start_channel, use_alpha=use_alpha)