"""
Vision module: handwritten answer image -> text + confidence.

Kept fully independent from syllabus OCR (syllabus_parser.py uses the same
Tesseract engine but on printed text with different preprocessing needs).

Important limitation (documented, not hidden): Tesseract is a printed-text
OCR engine. It degrades significantly on real handwriting, especially math
notation (integrals, Greek letters, superscripts/subscripts, diagrams).
This module therefore:
  1. Applies OpenCV preprocessing (grayscale, denoise, adaptive threshold)
     to maximize what Tesseract *can* read.
  2. Returns a confidence score alongside the text.
  3. Callers (answer_evaluator) MUST treat low confidence as a signal to
     grade more leniently / flag for manual review, never as ground truth.
"""
import cv2
import numpy as np
import pytesseract
from pytesseract import Output


def preprocess_image(image_path: str) -> np.ndarray:
    """Apply grayscale + denoise + adaptive threshold to maximize OCR legibility."""
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image at {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    return thresh


def extract_answer_text(image_path: str) -> dict:
    """
    Extract text and an average confidence score (0-1) from a handwritten
    answer photo.

    Returns:
        {"text": str, "confidence": float}
    """
    processed = preprocess_image(image_path)
    data = pytesseract.image_to_data(processed, output_type=Output.DICT)

    words = []
    confidences = []
    for i, word in enumerate(data["text"]):
        if word.strip():
            words.append(word)
            conf = int(data["conf"][i]) if data["conf"][i] not in ("-1", -1) else 0
            confidences.append(max(0, conf))

    text = " ".join(words)
    avg_confidence = (sum(confidences) / len(confidences) / 100) if confidences else 0.0

    return {"text": text, "confidence": round(avg_confidence, 4)}
