import json
from pathlib import Path

import gymnasium as gym
import numpy as np

from .config import load, read
from .train import evaluate


def heuristic(state, gain):
    return int(state[2] + gain * state[3] > 0)


def baselines():
    c, protocol = read("base"), read("protocol")
    env = gym.make(c["env"], max_episode_steps=c["limit"])
    env.action_space.seed(protocol["random_seed"])
    policies = {"random": lambda s: env.action_space.sample(),
                "heuristic": lambda s: heuristic(s, protocol["gain"])}
    Path("results").mkdir(exist_ok=True)
    for name, act in policies.items():
        scores = evaluate(env, act, c["final_episodes"], c["final_seed"])
        print(name, np.mean(scores), scores.count(c["limit"]))
        path = Path(f"results/{name}.json")
        if path.exists():
            if load(name)["final"] != scores:
                raise ValueError(f"Resultados distintos en {path}. Usa una carpeta nueva.")
        else:
            path.write_text(json.dumps(dict(final=scores)))
    env.close()


if __name__ == "__main__":
    baselines()
