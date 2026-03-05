import sys
sys.stdout.reconfigure(encoding='utf-8')

import os
import joblib
import numpy as np
from sklearn.svm import SVC
from sklearn.preprocessing import LabelEncoder
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from utils import extract_features

DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")
MODEL_OUT   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fruit_model.pkl")

print("[INFO] Loading dataset...")
X, y = [], []

for label in os.listdir(DATASET_DIR):
    class_dir = os.path.join(DATASET_DIR, label)
    if not os.path.isdir(class_dir):
        continue
    images = [f for f in os.listdir(class_dir) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    for img_file in images:
        try:
            feat = extract_features(os.path.join(class_dir, img_file))
            X.append(feat)
            y.append(label)
        except Exception as e:
            print(f"[WARN] Skipped {img_file}: {e}")
    print(f"[OK] {label}: {len(images)} images")

if not X:
    print("[ERR] No training data found. Add images to dataset/ subfolders.")
    exit(1)

X = np.array(X)
y = np.array(y)
print(f"\n[INFO] Total samples: {len(X)} | Classes: {list(np.unique(y))}")

model = Pipeline([
    ("scaler", StandardScaler()),
    ("svm", SVC(kernel="rbf", C=10, gamma="scale", probability=True)),
])

print("[INFO] Training SVM...")
model.fit(X, y)
print("[OK] Training complete")

joblib.dump(model, MODEL_OUT)
print(f"[OK] Model saved -> {MODEL_OUT}")