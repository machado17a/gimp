import cv2
import numpy as np


class ImageProcessor:
    """Operações de processamento de imagem para análise papiloscópica."""

    @staticmethod
    def adjust_brightness_contrast(image, brightness=0, contrast=0):
        """Ajusta brilho e contraste da imagem.

        brightness: -100 a 100
        contrast: -100 a 100
        """
        beta = brightness
        alpha = 1.0 + (contrast / 100.0)
        return cv2.convertScaleAbs(image, alpha=alpha, beta=beta)

    @staticmethod
    def histogram_equalization(image):
        """Equalização de histograma para melhorar distribuição de tons."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        return cv2.equalizeHist(gray)

    @staticmethod
    def clahe(image, clip_limit=2.0, tile_size=8):
        """CLAHE - Equalização adaptativa de histograma com limite de contraste.
        Excelente para realçar detalhes de cristas papilares.
        """
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        clahe_obj = cv2.createCLAHE(
            clipLimit=clip_limit,
            tileGridSize=(tile_size, tile_size)
        )
        return clahe_obj.apply(gray)

    @staticmethod
    def to_grayscale(image):
        """Converte para escala de cinza."""
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image.copy()

    @staticmethod
    def invert(image):
        """Inverte a imagem (negativo)."""
        return cv2.bitwise_not(image)

    @staticmethod
    def sharpen(image, strength=1.0):
        """Aumenta nitidez usando máscara de desfoque (unsharp mask)."""
        blurred = cv2.GaussianBlur(image, (0, 0), 3)
        sharpened = cv2.addWeighted(image, 1.0 + strength, blurred, -strength, 0)
        return sharpened

    @staticmethod
    def gaussian_blur(image, kernel_size=5):
        """Desfoque gaussiano para redução de ruído."""
        if kernel_size % 2 == 0:
            kernel_size += 1
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)

    @staticmethod
    def median_blur(image, kernel_size=5):
        """Desfoque mediano - eficaz para ruído sal e pimenta."""
        if kernel_size % 2 == 0:
            kernel_size += 1
        return cv2.medianBlur(image, kernel_size)

    @staticmethod
    def binarize_otsu(image):
        """Binarização pelo método de Otsu."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary

    @staticmethod
    def binarize_adaptive(image, block_size=11, c=2):
        """Binarização adaptativa - melhor para iluminação desigual."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        if block_size % 2 == 0:
            block_size += 1
        if block_size < 3:
            block_size = 3
        return cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, block_size, c
        )

    @staticmethod
    def ridge_enhancement(image, ksize=31, sigma=4.0, lambd=10.0, gamma=0.5):
        """Realce de cristas papilares usando filtro de Gabor.
        Aplica múltiplas orientações e combina pelo máximo.
        """
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        gray = gray.astype(np.float64)
        accumulated = np.zeros_like(gray)

        for theta_deg in range(0, 180, 22):
            theta = np.deg2rad(theta_deg)
            kernel = cv2.getGaborKernel(
                (ksize, ksize), sigma, theta, lambd, gamma, 0, ktype=cv2.CV_64F
            )
            filtered = cv2.filter2D(gray, cv2.CV_64F, kernel)
            accumulated = np.maximum(accumulated, filtered)

        result = cv2.normalize(accumulated, None, 0, 255, cv2.NORM_MINMAX)
        return result.astype(np.uint8)

    @staticmethod
    def morphological_close(image, kernel_size=3):
        """Fechamento morfológico - conecta cristas interrompidas."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (kernel_size, kernel_size)
        )
        return cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)

    @staticmethod
    def morphological_open(image, kernel_size=3):
        """Abertura morfológica - remove ruído pequeno."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (kernel_size, kernel_size)
        )
        return cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)

    @staticmethod
    def skeleton(image):
        """Esqueletonização - extrai a linha central das cristas."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
        skel = np.zeros_like(binary)
        element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))

        while True:
            opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, element)
            temp = cv2.subtract(binary, opened)
            eroded = cv2.erode(binary, element)
            skel = cv2.bitwise_or(skel, temp)
            binary = eroded.copy()
            if cv2.countNonZero(binary) == 0:
                break

        return skel
