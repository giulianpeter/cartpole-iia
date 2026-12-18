from pathlib import Path
import shutil
import sys

import pytest

from cartpole_rl import train
from cartpole_rl.config import cached, read
from cartpole_rl.experiments import fresh, jobs, sweep
from cartpole_rl.plots import training_blocks


def test_partition():
    c, p = read("selected"), read("protocol")
    splits = [set(range(start, start + n)) for start, n in [
        (c["eval_seed"], c["eval_episodes"]), (c["final_seed"], c["final_episodes"]),
        (p["validation_seed"], c["final_episodes"])]]
    assert len(set.union(*splits)) == sum(map(len, splits))
    assert set(p["main"]).isdisjoint(p["sweep"] + p["pilots"])
    assert set(p["ablation"]) <= set(p["main"])
    assert all(len(set(grid)) >= 5 for grid in read("sweep").values())


def test_archive():
    sweep(check_only=True)
    for name, seed, c in jobs():
        assert cached(f"{name}_{seed}", c, seed) is not None


def test_cache(tmp_path, monkeypatch):
    cfg = dict(read("base"), steps=10, learning_starts=10, eval_freq=10,
               final_episodes=1, eval_episodes=1)
    monkeypatch.chdir(tmp_path)
    train.train(cfg, 2, "short")
    assert cached("short_2", cfg, 2)
    with pytest.raises(ValueError):
        cached("short_2", {**cfg, "gamma": 0.1}, 2)
    model = Path("models/short_2.pt")
    model.write_bytes(b"damaged")
    with pytest.raises(ValueError):
        cached("short_2", cfg, 2)
    model.unlink()
    with pytest.raises(ValueError):
        cached("short_2", cfg, 2)


def test_cli(tmp_path, monkeypatch):
    shutil.copytree("configs", tmp_path / "configs")
    monkeypatch.chdir(tmp_path)
    calls = []
    monkeypatch.setattr(train, "train", lambda c, seed, name: calls.append((c, seed, name)))
    monkeypatch.setattr(sys, "argv", ["train", "--config", "configs/double.yaml"])
    train.main()
    assert Path.cwd().parent == tmp_path / "runs"
    assert calls == [({**read_from_root(tmp_path), "double": True}, 0, "double")]


def read_from_root(root):
    import yaml
    def load(name):
        return yaml.safe_load((root / f"configs/{name}.yaml").read_text(encoding="utf-8-sig"))
    return {**load("base"), **load("selected")}


def test_force(tmp_path, monkeypatch):
    shutil.copytree("configs", tmp_path / "configs")
    monkeypatch.chdir(tmp_path)
    fresh()
    assert Path("configs/base.yaml").exists()
    assert not Path("configs/original.json").exists()
    assert not Path("results").exists()


def test_training_blocks():
    run = {"training": [[1, 1], [4, 3], [8, 4], [9, 1]]}
    assert training_blocks(run, [4, 8], 4) == [2, 4]
