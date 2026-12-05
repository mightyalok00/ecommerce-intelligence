"""Record the inputs, settings, and files of a completed training run."""

from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import platform


COMMON_DEPENDENCIES = ("joblib", "numpy", "pandas", "scikit-learn", "scipy", "threadpoolctl")
MODEL_DEPENDENCIES = {
    "kmeans": (),
    "segment-stability": (),
    "random-forest": (),
    "lstm": ("keras", "tensorflow"),
    "backtest": ("keras", "tensorflow"),
    "baselines": (),
    "tune-forest": (),
    "diagnose": (),
    "lstm-experiment": ("keras", "tensorflow"),
    "intervals": (),
    "promotion": (),
    "recommender": ("openpyxl",),
    "evaluate-recommender": ("openpyxl",),
    "compare-recommenders": ("openpyxl",),
    "recommendation-coverage": ("openpyxl",),
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def describe_inputs(sources):
    return {
        role: {"path": str(path.resolve()), "sha256": sha256(path)}
        for role, path in sources.items()
    }


def write_manifest(output, model, inputs, settings):
    record = {
        "schema_version": 1,
        "model": model,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": inputs,
        "training_settings": settings,
        "environment": {
            "python": platform.python_version(),
            "dependencies": {
                name: version(name)
                for name in (*COMMON_DEPENDENCIES, *MODEL_DEPENDENCIES[model])
            },
        },
        "outputs": {path.name: {"sha256": sha256(path)} for path in sorted(output.iterdir())},
    }
    (output / "run_manifest.json").write_text(
        json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
