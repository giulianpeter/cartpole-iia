import pytest

from cartpole_rl.experiments import read
from cartpole_rl.train import train
from cartpole_rl.sb3_reference import reference


@pytest.mark.parametrize("kind", ["double", "dueling", "neither", "sb3"])
def test_short_run(kind, tmp_path, monkeypatch):
    cfg = dict(read("base"), steps=80, learning_starts=16, batch=8, capacity=100,
               target_update_freq=20, eval_freq=40, eval_episodes=1, final_episodes=2,
               double=kind == "double", dueling=kind == "dueling",
               target=kind != "neither", replay=kind != "neither")
    monkeypatch.chdir(tmp_path)
    run = reference if kind == "sb3" else train
    data = run(cfg, 0, kind)
    assert [step for step, scores in data["curve"]] == [40, 80]
    assert len(data["final"]) == 2
    assert (tmp_path / "results" / f"{kind}_0.json").exists()
