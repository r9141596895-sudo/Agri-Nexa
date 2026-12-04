from pathlib import Path

import numpy as np
from PIL import Image

from backend.ml.train_plantdoc_baseline import _read_split, train_baseline


def _write_image(path: Path, color: tuple[int, int, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (12, 12), color).save(path)


def test_read_split_resizes_images_and_returns_folder_labels(tmp_path: Path):
    split_dir = tmp_path / "train"
    _write_image(split_dir / "healthy" / "one.jpg", (0, 180, 0))
    _write_image(split_dir / "disease" / "one.png", (180, 0, 0))

    images, labels, classes = _read_split(split_dir)

    assert images.shape == (2, 32 * 32 * 3)
    assert set(labels) == {"healthy", "disease"}
    assert classes == ["disease", "healthy"]
    assert np.all((images >= 0.0) & (images <= 1.0))


def test_train_baseline_writes_model_and_test_metrics(tmp_path: Path):
    dataset_root = tmp_path / "dataset"
    for split in ("train", "test"):
        _write_image(dataset_root / split / "healthy" / "leaf.jpg", (0, 180, 0))
        _write_image(dataset_root / split / "disease" / "leaf.jpg", (180, 0, 0))

    artifact_dir = tmp_path / "artifacts"
    metrics = train_baseline(dataset_root, artifact_dir, rights_reviewed=True)

    assert metrics["train_samples"] == 2
    assert metrics["test_samples"] == 2
    assert metrics["test_accuracy"] == 1.0
    assert (artifact_dir / "plantdoc_research_baseline.joblib").is_file()
    assert (artifact_dir / "plantdoc_research_evaluation.json").is_file()


def test_training_requires_explicit_rights_review(tmp_path: Path):
    try:
        train_baseline(tmp_path / "dataset", tmp_path / "artifacts")
    except RuntimeError as error:
        assert "underlying image rights" in str(error)
    else:
        raise AssertionError("Training must stop until dataset rights have been reviewed.")
