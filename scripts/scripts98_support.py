"""Support imports for semantic beam head evaluation."""

from __future__ import annotations

import importlib.util
from pathlib import Path


_path = Path(__file__).with_name("98_train_semantic_beam_head.py")
_spec = importlib.util.spec_from_file_location("semantic_train_script", _path)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load {_path}")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

BeamCNN = _module.BeamCNN
BeamTransformer = _module.BeamTransformer
SemanticBeamDataset = _module.SemanticBeamDataset
index_by_event = _module.index_by_event
metrics_from_confusion = _module.metrics_from_confusion
