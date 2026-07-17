import numpy as np
from typing import Optional
from core.utils import int_to_bytes, bytes_to_int, bits_to_bytes
from core.transform import MAGIC_NUMBER, HEADER_MIN_SIZE, FLAG_CHECKSUM, FLAG_ENCRYPT, extract_message as extract_from_packet
from core.crypto import decrypt

def extract_bits(array: np.ndarray, num_bits: int, start_channel: int = 0, use_alpha: bool = False) -> str:
    if array.ndim != 3:
        raise ValueError("Массив должен быть трёхмерным (height, width, channels)")
    h, w, c = array.shape
    max_channels = 3 + (1 if use_alpha else 0)
    end_channel = min(c, max_channels)
    if start_channel >= end_channel:
        raise ValueError(f"start_channel ({start_channel}) >= end_channel ({end_channel}), нет доступных каналов")
    available_channels = end_channel - start_channel
    capacity = h * w * available_channels
    if num_bits > capacity:
        raise ValueError(f"Запрошено {num_bits} бит, но доступно только {capacity}")
    flat = array.ravel()
    bits = []
    for i in range(num_bits):
        pixel_index = i // available_channels
        channel_offset = start_channel + (i % available_channels)
        global_index = pixel_index * c + channel_offset
        bit = flat[global_index] & 1
        bits.append(str(bit))
    return ''.join(bits)

def extract_message(array: np.ndarray,
                    password: Optional[str] = None,
                    start_channel: int = 0,
                    use_alpha: bool = False) -> str:
    h, w, c = array.shape
    max_channels = 3 + (1 if use_alpha else 0)
    end_channel = min(c, max_channels)
    if start_channel >= end_channel:
        raise ValueError("Нет доступных каналов для извлечения")
    available = end_channel - start_channel
    capacity = h * w * available

    if capacity < HEADER_MIN_SIZE * 8:
        raise ValueError("Изображение слишком мало для хранения заголовка")
    header_bits = extract_bits(array, HEADER_MIN_SIZE * 8, start_channel, use_alpha)
    header_bytes = bits_to_bytes(header_bits)
    if len(header_bytes) < HEADER_MIN_SIZE:
        raise ValueError("Не удалось извлечь заголовок")
    magic = bytes_to_int(header_bytes[0:4])
    if magic != MAGIC_NUMBER:
        raise ValueError("Неверное магическое число")
    flags = header_bytes[4]
    data_length = bytes_to_int(header_bytes[5:9])
    has_crc = bool(flags & FLAG_CHECKSUM)
    has_encrypt = bool(flags & FLAG_ENCRYPT)
    header_len = HEADER_MIN_SIZE + (4 if has_crc else 0)
    total_bytes = header_len + data_length
    total_bits = total_bytes * 8
    if capacity < total_bits:
        raise ValueError(f"Изображение содержит недостаточно данных (нужно {total_bits} бит, доступно {capacity})")

    packet_bits = extract_bits(array, total_bits, start_channel, use_alpha)
    packet_bytes = bits_to_bytes(packet_bits)
    if len(packet_bytes) < total_bytes:
        raise ValueError("Извлечено недостаточно байт")

    if has_encrypt and password is not None:
        header = packet_bytes[:header_len]
        encrypted_data = packet_bytes[header_len:]
        try:
            decrypted_data = decrypt(encrypted_data, password)
        except Exception as e:
            raise ValueError(f"Ошибка расшифровки: {e}")
        new_flags = flags & ~FLAG_ENCRYPT
        new_length = len(decrypted_data)
        new_header = packet_bytes[:4] + bytes([new_flags]) + int_to_bytes(new_length, 4)
        if has_crc:
            crc_bytes = packet_bytes[9:13]
            new_header += crc_bytes
        packet = new_header + decrypted_data
    else:
        if has_encrypt and password is None:
            raise ValueError("Данные зашифрованы, но пароль не указан")
        packet = packet_bytes

    return extract_from_packet(packet)