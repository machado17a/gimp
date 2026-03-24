from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import cv2
import numpy as np


@dataclass
class HistoryEntry:
    operation: str
    parameters: dict
    timestamp: str
    image_data: np.ndarray  # imagem completa neste ponto

    def to_dict(self):
        return {
            'operation': self.operation,
            'parameters': self.parameters,
            'timestamp': self.timestamp,
        }


# Nomes em português para exibição
OPERATION_NAMES = {
    'upload': 'Imagem Carregada',
    'brightness_contrast': 'Ajuste de Brilho/Contraste',
    'histogram_equalization': 'Equalização de Histograma',
    'clahe': 'CLAHE',
    'grayscale': 'Escala de Cinza',
    'invert': 'Inversão (Negativo)',
    'sharpen': 'Nitidez',
    'gaussian_blur': 'Desfoque Gaussiano',
    'median_blur': 'Desfoque Mediano',
    'binarize_otsu': 'Binarização (Otsu)',
    'binarize_adaptive': 'Binarização Adaptativa',
    'ridge_enhancement': 'Realce de Cristas',
    'morphological_close': 'Fechamento Morfológico',
    'morphological_open': 'Abertura Morfológica',
    'skeleton': 'Esqueletonização',
}


class HistoryManager:
    def __init__(self):
        self._stack: list[HistoryEntry] = []
        self._redo_stack: list[HistoryEntry] = []

    def push(self, operation: str, parameters: dict, image: np.ndarray):
        entry = HistoryEntry(
            operation=operation,
            parameters=parameters,
            timestamp=datetime.now().isoformat(timespec='seconds'),
            image_data=image.copy(),
        )
        self._stack.append(entry)
        self._redo_stack.clear()

    def undo(self) -> Optional[np.ndarray]:
        if len(self._stack) <= 1:
            return None
        entry = self._stack.pop()
        self._redo_stack.append(entry)
        return self._stack[-1].image_data.copy()

    def redo(self) -> Optional[np.ndarray]:
        if not self._redo_stack:
            return None
        entry = self._redo_stack.pop()
        self._stack.append(entry)
        return entry.image_data.copy()

    def get_all(self) -> list[dict]:
        return [
            {
                **e.to_dict(),
                'display_name': OPERATION_NAMES.get(e.operation, e.operation),
                'index': i,
            }
            for i, e in enumerate(self._stack)
        ]

    def get_image_at(self, index: int) -> Optional[np.ndarray]:
        if 0 <= index < len(self._stack):
            return self._stack[index].image_data.copy()
        return None

    @property
    def current_index(self) -> int:
        return len(self._stack) - 1

    @property
    def original_image(self) -> Optional[np.ndarray]:
        if self._stack:
            return self._stack[0].image_data.copy()
        return None
