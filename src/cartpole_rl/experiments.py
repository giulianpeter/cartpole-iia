"""Barrido secuencial, pilotos y comparación con semillas independientes."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile

import numpy as np
import yaml

from .config import read, cached
from .train import train


def run(config, name, seeds, check_only=False):
    means = []
    for seed in seeds:
        tag = f"{name}_{seed}"
        result = cached(tag, config, seed)
        if result is None:
            if check_only:
                raise FileNotFoundError(tag)
            if name == "sb3":
                from .sb3_reference import reference
                result = reference(config, seed)
            else:
                result = train(config, seed, name)
        means.append(np.mean(result["final"]))
    return float(np.mean(means))


def sweep(check_only=False, collect=None):
    config, protocol = read("base"), read("protocol")
    selected = {}
    for key, values in read("sweep").items():
        scores = {}
        for value in values:
            trial = {**config, key: value, "final_seed": protocol["validation_seed"]}
            name = f"sweep_{key}_{value}"
            scores[value] = run(trial, name, protocol["sweep"], check_only)
            if collect is not None:
                collect.extend((name, seed, trial) for seed in protocol["sweep"])
        config[key] = selected[key] = max(scores, key=scores.get)
        print(key, scores, "Elegido", config[key])
    if check_only or Path("configs/original.json").exists():
        if config != read("selected"):
            raise ValueError("La selección no coincide con el barrido. Repite con --force.")
    else:
        Path("configs/selected.yaml").write_text(yaml.safe_dump(selected))


def pilots():
    for seed in read("protocol")["pilots"]:
        yield "base", seed, read("base")
        yield "pilot_low", seed, {**read("base"), **read("pilot_low")}


def jobs(stage="all"):
    p = read("protocol")
    selected = read("selected")
    if not set(p["ablation"]) <= set(p["main"]):
        raise ValueError("Las semillas de ablación deben estar en la comparación.")
    if stage != "ablation":
        for seed in p["main"]:
            for name in ("dqn", "double", "dueling", "sb3"):
                yield name, seed, {**selected, **(read(name) if name != "sb3" else {})}
    if stage != "main":
        for seed in p["ablation"]:
            if stage == "ablation":
                yield "dqn", seed, {**selected, **read("dqn")}
            for name, overrides in p["ablations"].items():
                yield name, seed, {**selected, **overrides}


def fresh():
    Path("runs").mkdir(exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix="experimento-", dir="runs")).resolve()
    shutil.copytree("configs", path / "configs", ignore=shutil.ignore_patterns("original.json"))
    print("Nueva ejecución en", path, flush=True)
    os.chdir(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["sweep", "main", "ablation", "pilots", "all"])
    parser.add_argument("--force", action="store_true", help="Empezar sin caché en runs/")
    args = parser.parse_args()
    if args.force:
        fresh()
    if args.stage in ("pilots", "all"):
        for name, seed, c in pilots():
            run(c, name, [seed])
    if args.stage in ("sweep", "all"):
        sweep()
    if args.stage == "all":
        from .finish import finish
        finish()
    elif args.stage in ("main", "ablation"):
        for name, seed, c in jobs(args.stage):
            run(c, name, [seed])
