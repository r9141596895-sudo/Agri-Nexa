"""
Dataset Download & Verification Script for Raita Mitra AI/ML Pipeline.
Downloads public agricultural datasets if missing and verifies local ICAR/DES datasets.
"""

import os
import sys
import urllib.request
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML_DATA_DIR = os.path.join(BASE_DIR, "data", "ml_datasets")
KNOWLEDGE_DOCS_DIR = os.path.join(BASE_DIR, "data", "knowledge_docs")

PUBLIC_DATASETS = {
    "crop_recommendation.csv": {
        "url": "https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/crop_recommendation.csv",
        "min_rows": 2000,
    },
    "fertilizer_reference.csv": {
        "url": "https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/fertilizer.csv",
        "min_rows": 20,
    },
}


def download_if_missing(force: bool = False) -> None:
    try:
        os.makedirs(ML_DATA_DIR, exist_ok=True)
    except OSError:
        pass
    for filename, meta in PUBLIC_DATASETS.items():
        target = os.path.join(ML_DATA_DIR, filename)
        if os.path.exists(target) and not force:
            with open(target, "r", encoding="utf-8", errors="ignore") as f:
                lines = sum(1 for _ in f)
            if lines >= meta["min_rows"]:
                print(f"[OK] {filename} already present ({lines} lines)")
                continue

        print(f"[DOWNLOAD] Fetching {filename} from {meta['url']}...")
        try:
            urllib.request.urlretrieve(meta["url"], target)
            with open(target, "r", encoding="utf-8", errors="ignore") as f:
                lines = sum(1 for _ in f)
            print(f"[OK] Downloaded {filename} ({lines} lines)")
        except Exception as exc:
            print(f"[ERROR] Failed to download {filename}: {exc}", file=sys.stderr)
            raise

    # Ensure ICAR disease JSONs are generated
    disease_script = os.path.join(KNOWLEDGE_DOCS_DIR, "create_disease_datasets.py")
    veg_json = os.path.join(KNOWLEDGE_DOCS_DIR, "icar_iihr_vegetable_diseases_comprehensive.json")
    if os.path.exists(disease_script) and not os.path.exists(veg_json):
        print("[BUILD] Generating ICAR comprehensive disease datasets...")
        subprocess.run([sys.executable, disease_script], check=True)


if __name__ == "__main__":
    force_flag = "--force" in sys.argv
    download_if_missing(force=force_flag)
