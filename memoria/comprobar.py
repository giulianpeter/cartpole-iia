"""Vuelve a evaluar los pesos sin entrenar y coteja cada episodio."""
import sys
import gymnasium as gym
import torch
from stable_baselines3 import DQN
from cartpole_rl.agent import DQNAgent
from cartpole_rl.train import evaluate
from cartpole_rl.baselines import baselines
from cartpole_rl.config import cached, read
from cartpole_rl.experiments import jobs, sweep, pilots

baselines()
protocol = read("protocol")
cases = list(jobs())
if "--todo" in sys.argv:
    cases += list(pilots())
    sweep(check_only=True, collect=cases)
total = 2 * read("base")["final_episodes"]
for method, seed, c in cases:
    tag = f"{method}_{seed}"
    info = cached(tag, c, seed)
    if info is None:
        raise FileNotFoundError(tag)
    torch.set_num_threads(c["threads"])
    if method == "sb3":
        net = DQN.load(f"models/{tag}.zip", device="cpu")
        act = lambda state: int(net.predict(state, deterministic=True)[0].item())
    else:
        agent = DQNAgent(c)
        agent.net.load_state_dict(torch.load(f"models/{tag}.pt", weights_only=True))
        act = agent.act
    env = gym.make(c["env"], max_episode_steps=c["limit"])
    scores = evaluate(env, act, c["final_episodes"], c["final_seed"])
    env.close()
    if scores != info["final"]:
        raise ValueError(tag)
    total += len(scores)
    print(tag, len(scores), flush=True)
print("Episodios coincidentes", total)
