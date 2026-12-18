import json
import os
import tempfile
from pathlib import Path
import gymnasium as gym
from cartpole_rl import train as t
from cartpole_rl.baselines import heuristic

from cartpole_rl.config import read, load

root = Path.cwd()
protocol = read("protocol")
seed = protocol["demo_seed"]
original = load(f"dqn_{seed}")
c = original["config"]
evaluate = t.evaluate
env = gym.make(c["env"], max_episode_steps=c["limit"])
frames = []
def episode(act):
    state, _ = env.reset(seed=c["final_seed"])
    data = []
    while True:
        action = int(act(state))
        data.append([round(float(state[0]), 4), round(float(state[2]), 5), action])
        state, _, end, limit, _ = env.step(action)
        if end or limit:
            data.append([round(float(state[0]), 4), round(float(state[2]), 5), -1])
            return data

def capture(test, act, episodes, start):
    scores = evaluate(test, act, episodes, start)
    if start == c["eval_seed"]:
        frames.append(episode(act))
    return scores

t.evaluate = capture
with tempfile.TemporaryDirectory() as folder:
    os.chdir(folder)
    try:
        replay = t.train(c, seed, "demo")
    finally:
        t.evaluate = evaluate
        os.chdir(root)
for key in ("training", "curve", "final"):
    if replay[key] != original[key]:
        raise ValueError(f"Diferencia en {key}")
assert len(frames) == c["steps"] // c["eval_freq"]
env.action_space.seed(protocol["random_seed"])
data = dict(frames=frames, curve=[sum(s)/len(s) for _,s in replay["curve"]],
            random=episode(lambda s: env.action_space.sample()), rule=episode(lambda s: heuristic(s, protocol["gain"])))
env.close()
print([len(x)-1 for x in frames])
folder = root / "docs/demo"
(folder / "data.json").write_text(json.dumps(data, separators=(",",":")), encoding="utf-8")
template = (folder / "panel.tpl").read_text(encoding="utf-8")
(folder / "cartpole.html").write_text(template.replace("DATA_HERE", json.dumps(data,separators=(",",":"))), encoding="utf-8")
