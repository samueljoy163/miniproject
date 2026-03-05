import cv2
import numpy as np
from skimage.feature import hog

IMG_SIZE = 128


def _extract_hog(img_bgr):
    gray = cv2.cvtColor(cv2.resize(img_bgr, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    return hog(gray, orientations=12, pixels_per_cell=(8, 8), cells_per_block=(3, 3), visualize=False, feature_vector=True)


def extract_features(path):
    img = cv2.imread(path)
    if img is None:
        raise ValueError(f"Cannot read image: {path}")
    return _extract_hog(img)


def extract_features_from_frame(frame):
    return _extract_hog(frame)