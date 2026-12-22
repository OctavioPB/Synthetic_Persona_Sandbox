"""Exploratory metrics for chapter 12 of the academic review (docs/thesis/).

Reads stored Upworthy run files and prints, per prompt version:
- the number of distinct scores and the most common score with its share;
- pairwise ordering accuracy (pairs with different click-through rates, ties count 0.5);
- captured click-through (CTR of the chosen headline, averaged over tied tops,
  as a share of the best headline's CTR), with random choice as a reference.

These measures were chosen after the main results and carry no intervals.

Usage:
    python docs/thesis/exploratory_metrics.py data/upworthy/runs/20261126-qwen-5arm/results-*.json
"""

from __future__ import annotations

import collections
import itertools
import json
import sys
from pathlib import Path


def ctrs(test: dict) -> list[float]:
    return [v["clicks"] / v["impressions"] for v in test["variants"]]


def pairwise_accuracy(results: list[dict], arm: str) -> float:
    correct = total = 0.0
    for test in results:
        ctr, score = ctrs(test), test["scores"][arm]
        for i, j in itertools.combinations(range(len(ctr)), 2):
            if ctr[i] == ctr[j]:
                continue
            total += 1
            agreement = (ctr[i] - ctr[j]) * (score[i] - score[j])
            correct += 1 if agreement > 0 else 0.5 if score[i] == score[j] else 0
    return correct / total


def captured(results: list[dict], arm: str | None) -> float:
    shares = []
    for test in results:
        ctr = ctrs(test)
        if arm is None:  # random choice
            chosen = sum(ctr) / len(ctr)
        else:
            score = test["scores"][arm]
            top = [i for i, s in enumerate(score) if s == max(score)]
            chosen = sum(ctr[i] for i in top) / len(top)
        shares.append(chosen / max(ctr))
    return sum(shares) / len(shares)


def main(paths: list[str]) -> None:
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        results = data["results"]
        print(f"{data['meta']['model']}  ({len(results)} tests)")
        for arm in results[0]["scores"]:
            values = [round(x, 2) for t in results for x in t["scores"][arm]]
            common, count = collections.Counter(values).most_common(1)[0]
            print(
                f"  {arm:14s} distinct {len(set(values)):3d}  "
                f"most common {common:.2f} ({count / len(values):.1%})  "
                f"pairwise {pairwise_accuracy(results, arm):.1%}  "
                f"captured {captured(results, arm):.1%}"
            )
        print(f"  {'random':14s} pairwise 50.0%  captured {captured(results, None):.1%}")


if __name__ == "__main__":
    main(sys.argv[1:])
