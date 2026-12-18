from .config import load
import sys

import gymnasium as gym
import torch

from .agent import DQNAgent
from .train import evaluate


if __name__ == "__main__":
    tag = sys.argv[1]
    result = load(tag)
    c = result["config"]
    torch.set_num_threads(c["threads"])
    agent = DQNAgent(c)
    agent.net.load_state_dict(torch.load(f"models/{tag}.pt", weights_only=True))
    env = gym.make(c["env"], max_episode_steps=c["limit"])
    scores = evaluate(env, agent.act, c["final_episodes"], c["final_seed"])
    env.close()
    if scores != result["final"]:
        raise ValueError("Los retornos no coinciden")
    print(len(scores), sum(scores)/len(scores), scores.count(c["limit"]))
