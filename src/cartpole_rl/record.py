"""Graba el primer episodio de evaluación, sin buscar el mejor."""
import sys
from pathlib import Path

import gymnasium as gym
import imageio.v2 as imageio
import torch

from .agent import DQNAgent
from .plots import load


def record(tag):
    result = load(tag)
    c = result["config"]
    torch.set_num_threads(c["threads"])
    agent = DQNAgent(result["config"])
    agent.net.load_state_dict(torch.load(f"models/{tag}.pt", weights_only=True))
    env = gym.make(c["env"], max_episode_steps=c["limit"], render_mode="rgb_array")
    state, _ = env.reset(seed=c["final_seed"])
    frames = []
    steps = 0
    while True:
        if steps % 2 == 0:
            frames.append(env.render()[::2, ::2].copy())
        state, _, terminated, truncated, _ = env.step(agent.act(state))
        steps += 1
        if terminated or truncated:
            break
    frames.append(env.render()[::2, ::2].copy())
    env.close()
    if steps != result["final"][0]:
        raise ValueError("El episodio no coincide con la evaluación")
    Path("figures").mkdir(exist_ok=True)
    imageio.mimsave(f"figures/{tag}.gif", frames, duration=40, loop=0)
    print(tag, steps)


if __name__ == "__main__":
    record(sys.argv[1])
