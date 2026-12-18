"""Referencia externa. Se usa solo para contrastar la implementación propia."""
import json
from pathlib import Path
from time import perf_counter

import gymnasium as gym
from stable_baselines3 import DQN
from stable_baselines3.common.callbacks import BaseCallback
import torch

from .config import digest, read
from .train import evaluate


def reference(c, seed, name="sb3"):
    torch.set_num_threads(c["threads"])
    env = gym.make(c["env"], max_episode_steps=c["limit"])
    test = gym.make(c["env"], max_episode_steps=c["limit"])
    model = DQN("MlpPolicy", env, device="cpu", seed=seed,
                policy_kwargs=dict(net_arch=c["hidden"]),
                learning_rate=c["learning_rate"], gamma=c["gamma"],
                batch_size=c["batch"], buffer_size=c["capacity"],
                learning_starts=c["learning_starts"], train_freq=1,
                gradient_steps=1, target_update_interval=c["target_update_freq"],
                exploration_fraction=c["decay_fraction"], max_grad_norm=c["clip_norm"],
                exploration_initial_eps=c["epsilon_start"], exploration_final_eps=c["epsilon_end"])

    def act(state):
        return int(model.predict(state, deterministic=True)[0].item())

    class Monitor(BaseCallback):
        def _on_step(self):
            for info in self.locals["infos"]:
                if "episode" in info:
                    episodes.append([self.num_timesteps, info["episode"]["r"]])
            return True

        def _on_rollout_start(self):
            # Con train_freq=1, aquí ya se aplicó el gradiente del paso anterior.
            if self.num_timesteps and self.num_timesteps % c["eval_freq"] == 0:
                measure(self.num_timesteps)

    def measure(step):
        nonlocal evaluation_time
        start = perf_counter()
        curve.append([step, evaluate(test, act, c["eval_episodes"], c["eval_seed"])])
        evaluation_time += perf_counter() - start

    curve, episodes = [], []
    evaluation_time = 0
    start = perf_counter()
    model.learn(c["steps"], callback=Monitor())
    seconds = perf_counter() - start - evaluation_time
    measure(c["steps"])
    final = evaluate(test, act, c["final_episodes"], c["final_seed"])
    env.close()
    test.close()
    tag = f"{name}_{seed}"
    Path("models").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    model.save(f"models/{tag}")
    result = dict(config=c, seed=seed, seconds=seconds, training=episodes,
                  curve=curve, final=final, model_sha256=digest(Path(f"models/{tag}.zip")))
    Path(f"results/{tag}.json").write_text(json.dumps(result))
    return result


if __name__ == "__main__":
    from .experiments import run
    run(read("selected"), "sb3", read("protocol")["main"])
