"""Train a small, research-only PlantDoc image classification baseline."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
from PIL import Image, UnidentifiedImageError
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_URL = "https://github.com/pratikkayal/PlantDoc-Dataset"
DATASET_COMMIT = "5467f6012d78d1c446145d5f582da6096f852ae8"
IMAGE_SIZE = (32, 32)
SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def _read_split(
    split_dir: Path,
    image_size: Tuple[int, int] = IMAGE_SIZE,
) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    if not split_dir.is_dir():
        raise FileNotFoundError(f"Dataset split directory not found: {split_dir}")

    image_vectors: List[np.ndarray] = []
    labels: List[str] = []
    classes = sorted(path.name for path in split_dir.iterdir() if path.is_dir())
    if not classes:
        raise ValueError(f"No class directories found in dataset split: {split_dir}")

    for class_name in classes:
        class_dir = split_dir / class_name
        image_paths = sorted(
            path for path in class_dir.iterdir()
            if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_SUFFIXES
        )
        for image_path in image_paths:
            try:
                with Image.open(image_path) as image:
                    rgb_image = image.convert("RGB").resize(image_size, Image.Resampling.BILINEAR)
                    image_vectors.append(np.asarray(rgb_image, dtype=np.float32).reshape(-1) / 255.0)
                    labels.append(class_name)
            except (OSError, UnidentifiedImageError) as error:
                raise ValueError(f"Unable to decode dataset image: {image_path}") from error

    if not image_vectors:
        raise ValueError(f"No supported image files found in dataset split: {split_dir}")
    return np.stack(image_vectors), np.asarray(labels), classes


def train_baseline(
    dataset_root: Path,
    artifact_dir: Path,
    *,
    rights_reviewed: bool = False,
) -> Dict[str, Any]:
    if not rights_reviewed:
        raise RuntimeError(
            "Review the dataset license and underlying image rights before training; "
            "then explicitly pass rights_reviewed=True."
        )

    train_x, train_y, train_classes = _read_split(dataset_root / "train")
    test_x, test_y, test_classes = _read_split(dataset_root / "test")
    unknown_test_classes = sorted(set(test_classes) - set(train_classes))
    if unknown_test_classes:
        raise ValueError(f"Test split contains classes missing from train: {unknown_test_classes}")

    model = make_pipeline(
        StandardScaler(),
        LinearSVC(class_weight="balanced", max_iter=5000, random_state=42),
    )
    model.fit(train_x, train_y)
    test_predictions = model.predict(test_x)
    report = classification_report(
        test_y,
        test_predictions,
        labels=train_classes,
        output_dict=True,
        zero_division=0,
    )
    metrics: Dict[str, Any] = {
        "task": "PlantDoc research-only leaf-image classification benchmark",
        "dataset_url": DATASET_URL,
        "dataset_commit": DATASET_COMMIT,
        "license": "CC BY 4.0 (repository declaration; verify underlying image rights)",
        "model": "32x32 RGB pixels + StandardScaler + LinearSVC",
        "train_samples": int(len(train_y)),
        "test_samples": int(len(test_y)),
        "class_count": int(len(train_classes)),
        "classes": train_classes,
        "test_accuracy": round(float(accuracy_score(test_y, test_predictions)), 4),
        "test_f1_macro": round(float(f1_score(test_y, test_predictions, average="macro", zero_division=0)), 4),
        "test_f1_weighted": round(float(f1_score(test_y, test_predictions, average="weighted", zero_division=0)), 4),
        "per_class": {
            class_name: {
                "precision": round(float(values["precision"]), 4),
                "recall": round(float(values["recall"]), 4),
                "f1": round(float(values["f1-score"]), 4),
                "support": int(values["support"]),
            }
            for class_name, values in report.items()
            if class_name in train_classes
        },
        "limitations": [
            "The dataset is internet-collected and is not an Indian field-validation set.",
            "The repository-provided split is used; external farm/site generalization is untested.",
            "The model has no validated out-of-distribution rejection or calibrated confidence.",
            "This artifact is a research baseline only and is not used for app predictions or treatment advice.",
        ],
    }

    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "classes": train_classes,
            "dataset_url": DATASET_URL,
            "dataset_commit": DATASET_COMMIT,
            "image_size": IMAGE_SIZE,
            "metrics": metrics,
        },
        artifact_dir / "plantdoc_research_baseline.joblib",
    )
    with (artifact_dir / "plantdoc_research_evaluation.json").open("w", encoding="utf-8") as report_file:
        json.dump(metrics, report_file, indent=2)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset-root",
        type=Path,
        required=True,
        help="Path to the extracted PlantDoc repository containing train/ and test/.",
    )
    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=PROJECT_ROOT / "backend" / "ml" / "artifacts",
        help="Directory for the research model and evaluation JSON.",
    )
    parser.add_argument(
        "--confirm-license-review",
        action="store_true",
        help="Confirm that the dataset license and underlying image rights were reviewed.",
    )
    args = parser.parse_args()
    if not args.confirm_license_review:
        parser.error(
            "PlantDoc's repository declares CC BY 4.0, but its internet-collected image rights "
            "must be reviewed before training. Re-run only after that review."
        )
    metrics = train_baseline(args.dataset_root, args.artifact_dir, rights_reviewed=True)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
