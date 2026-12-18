import argparse
import json
from pathlib import Path
from time import perf_counter

import gymnasium as gym
import numpy as np
import torch
import yaml

from .agent import DQNAgent
from .config import digest, read


def evaluate(env, act, episodes, start):
    scores = []
    for seed in range(start, start + episodes):
        state, _ = env.reset(seed=seed)
        score = 0
        while True:
            state, reward, terminated, truncated, _ = env.step(act(state))
            score += reward
            if terminated or truncated:
                scores.append(score)
                break
    return scores


def train(c, seed, name):
    torch.set_num_threads(c["threads"])
    torch.manual_seed(seed)
    np.random.seed(seed)
    env = gym.make(c["env"], max_episode_steps=c["limit"])
    test = gym.make(c["env"], max_episode_steps=c["limit"])
    env.action_space.seed(seed)
    state, _ = env.reset(seed=seed)
    agent = DQNAgent(c)
    curve, episodes = [], []
    score = 0
    elapsed = 0
    begin = perf_counter()
    for step in range(1, c["steps"] + 1):
        progress = (step - 1) / (c["decay_fraction"] * c["steps"])
        epsilon = max(c["epsilon_end"], c["epsilon_start"] - (c["epsilon_start"] - c["epsilon_end"]) * progress)
        explore = step <= c["learning_starts"] or np.random.random() < epsilon
        action = env.action_space.sample() if explore else agent.act(state)
        following, reward, terminated, truncated, _ = env.step(action)
        # Conservamos el estado anterior al reset incluso al llegar a 500.
        agent.buffer.add(state, action, reward, following, terminated)
        state = following
        score += reward
        if terminated or truncated:
            episodes.append([step, score])
            state, _ = env.reset()
            score = 0
        if step > c["learning_starts"]:
            agent.learn(step)
        if step % c["eval_freq"] == 0:
            elapsed += perf_counter() - begin
            scores = evaluate(test, agent.act, c["eval_episodes"], c["eval_seed"])
            curve.append([step, scores])
            print(step, np.mean(scores), flush=True)
            begin = perf_counter()
    elapsed += perf_counter() - begin
    final = evaluate(test, agent.act, c["final_episodes"], c["final_seed"])
    env.close()
    test.close()
    for folder in ("models", "results"):
        Path(folder).mkdir(exist_ok=True)
    tag = f"{name}_{seed}"
    torch.save(agent.net.state_dict(), f"models/{tag}.pt")
    result = dict(config=c, seed=seed, seconds=elapsed, training=episodes,
                  curve=curve, final=final, model_sha256=digest(Path(f"models/{tag}.pt")))
    Path(f"results/{tag}.json").write_text(json.dumps(result), encoding="utf8")
    print(tag, np.mean(final), elapsed)
    return result


def main():
    import tempfile
    import os
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/dqn.yaml"))
    parser.add_argument("--seeds", nargs="+", type=int)
    args = parser.parse_args()
    name = args.config.stem
    config = read("base" if name in ("base", "pilot_low") else "selected")
    config.update(yaml.safe_load(args.config.read_text(encoding="utf-8-sig")))
    protocol = read("protocol")
    seeds = args.seeds or (protocol["pilots"] if name in ("base", "pilot_low") else [protocol["demo_seed"]])
    if len(seeds) != len(set(seeds)):
        parser.error("Hay semillas repetidas")
    Path("runs").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="prueba-", dir="runs")).resolve()
    print("Resultados en", folder, flush=True)
    os.chdir(folder)
    for seed in seeds:
        train(config, seed, name)


if __name__ == "__main__":
    main()
