"""Alert rules must query metrics the API actually exports.

The k8s SLO rules once used unprefixed names and a missing latency bucket, so
every production alert silently matched nothing.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from prometheus_client import Histogram

from api.services import metrics

ROOT = Path(__file__).resolve().parents[2]
RULE_FILES = [
    ROOT / "infra" / "k8s" / "monitoring" / "slo-alerts.yaml",
    ROOT / "infra" / "docker" / "prometheus_alerts.yml",
]
SUFFIXES = ("_bucket", "_count", "_sum", "_total", "_created")


def _exported() -> dict[str, object]:
    found = {}
    for value in vars(metrics).values():
        if hasattr(value, "_name") and hasattr(value, "collect"):
            found[value._name] = value
            if hasattr(value, "_type") and value._type == "counter":
                found[value._name + "_total"] = value
    return found


def _expressions(path: Path) -> list[str]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    groups = doc["spec"]["groups"] if "spec" in doc else doc["groups"]
    return [str(rule["expr"]) for group in groups for rule in group["rules"] if "expr" in rule]


@pytest.mark.parametrize("path", RULE_FILES, ids=lambda p: p.name)
def test_alert_rules_reference_exported_metrics(path: Path) -> None:
    exported = _exported()
    for expr in _expressions(path):
        names = set(re.findall(r"\b[a-z_]+(?=[{\[\s>)]|$)", expr)) - {"up", "sum", "rate"}
        for name in (n for n in names if n.startswith("spb_") or n.endswith(SUFFIXES)):
            base = name
            for suffix in SUFFIXES:
                if base.endswith(suffix) and base not in exported:
                    base = base.removesuffix(suffix)
            assert base in exported, f"{path.name}: {name!r} is not an exported metric"


@pytest.mark.parametrize("path", RULE_FILES, ids=lambda p: p.name)
def test_alert_rule_buckets_exist(path: Path) -> None:
    exported = _exported()
    for expr in _expressions(path):
        for name, le in re.findall(r"\b([a-z_]+)_bucket\{[^}]*le=\"([0-9.]+)\"", expr):
            histogram = exported[name]
            assert isinstance(histogram, Histogram)
            bounds = {float(b) for b in histogram._upper_bounds}
            assert float(le) in bounds, f"{path.name}: {name} has no le={le} bucket"
