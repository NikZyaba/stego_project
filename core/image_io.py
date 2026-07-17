import numpy as np
from PIL import Image
import os

def load_image(path: str) -> np.ndarray:
    with Image.open(path) as img:
        if img.mode == 'P':
            img = img.convert('RGBA' if img.info.get('transparency') else 'RGB')
        elif img.mode not in ('RGB', 'RGBA'):
            img = img.convert('RGB')
        return np.array(img, dtype=np.uint8)

def save_image(array: np.ndarray, path: str) -> None:
    if array.ndim != 3:
        raise ValueError("Массив должен быть трёхмерным (height, width, channels)")
    if array.dtype != np.uint8:
        array = np.clip(array, 0, 255).astype(np.uint8)
    channels = array.shape[2]
    if channels == 3:
        mode = 'RGB'
    elif channels == 4:
        mode = 'RGBA'
    else:
        raise ValueError("Поддерживаются только 3 (RGB) или 4 (RGBA) канала")
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    img = Image.fromarray(array, mode=mode)
    img.save(path, format='PNG')

def get_capacity(array: np.ndarray) -> int:
    if array.ndim == 3:
        return array.shape[0] * array.shape[1] * array.shape[2]
    elif array.ndim == 2:
        return array.shape[0] * array.shape[1]
    return 0