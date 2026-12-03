"""Small, auditable JSON experiment registry with dataset/artifact fingerprints."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def record_experiment(
    root: str | Path,
    *,
    unit: str,
    dataset_path: str | Path,
    config: Mapping,
    metrics: Mapping,
    seed: int | None = None,
    artifact_paths: Sequence[str | Path] = (),
) -> dict:
    """Write one immutable run manifest; source files are never copied or modified."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", unit):
        raise ValueError("unit doit être un slug minuscule sans chemin ni espaces.")

    dataset = Path(dataset_path)
    if not dataset.is_file():
        raise FileNotFoundError(f"Dataset introuvable: {dataset}")

    artifacts = []
    for item in artifact_paths:
        path = Path(item)
        if not path.is_file():
            raise FileNotFoundError(f"Artefact introuvable: {path}")
        artifacts.append(
            {
                "name": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": _sha256_file(path),
            }
        )

    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "unit": unit,
        "seed": None if seed is None else int(seed),
        "dataset": {
            "name": dataset.name,
            "size_bytes": dataset.stat().st_size,
            "sha256": _sha256_file(dataset),
        },
        "config": dict(config),
        "metrics": dict(metrics),
        "artifacts": artifacts,
        "provenance_note": (
            "Manifest de traçabilité; les datasets et artefacts référencés ne sont "
            "ni copiés ni modifiés par cette fonction."
        ),
    }
    # Fail early on NaN, Infinity, or objects that cannot be represented in JSON.
    encoded = json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False)

    created = datetime.now(timezone.utc)
    run_id = f"{created.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    run_dir = Path(root) / unit / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    manifest_path = run_dir / "manifest.json"
    temporary_path = run_dir / "manifest.json.tmp"
    temporary_path.write_text(encoded + "\n", encoding="utf-8")
    temporary_path.replace(manifest_path)

    return {
        "run_id": run_id,
        "run_dir": run_dir,
        "manifest_path": manifest_path,
        "manifest": manifest,
    }
