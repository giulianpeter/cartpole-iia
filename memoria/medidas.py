"""Datos que alimentan el texto. Las interpretaciones corresponden al estudio archivado."""
from itertools import groupby
import json
import statistics as stats
from pathlib import Path

from cartpole_rl.config import cached, load, read
from cartpole_rl.experiments import jobs, pilots, sweep
from cartpole_rl.plots import comparison, training_plot, sweep_plot, OUT


def fmt(v, n=1):
    return f"{float(v):,.{n}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def interval(start, count):
    return f"{fmt(start, 0)}–{fmt(start+count-1, 0)}"


def seeds(which):
    return ", ".join(map(str, protocol[which]))


def final(method):
    return [x for i in protocol["main"] for x in load(f"{method}_{i}")["final"]]


def validation(key):
    values = {}
    for value in read("sweep")[key]:
        scores = [stats.mean(load(f"sweep_{key}_{value}_{i}")["final"])
                  for i in protocol["sweep"]]
        values[value] = stats.mean(scores)
    return sorted(values.items(), key=lambda pair: pair[1], reverse=True)


def validate():
    cases = list(jobs()) + list(pilots())
    sweep(check_only=True, collect=cases)
    for name, seed, config in cases:
        if cached(f"{name}_{seed}", config, seed) is None:
            raise FileNotFoundError(f"{name}_{seed}")
    # Recalcular también las figuras evita mezclar una tabla antigua con datos nuevos.
    OUT.mkdir(exist_ok=True)
    comparison()
    training_plot()
    sweep_plot()
    if not (all(seq[0][:2] == random_clip[0][:2] for seq in video["frames"])
            and len(random_clip)-1 == load("random")["final"][0]
            and [stats.mean(v) for _, v in demo["curve"]] == video["curve"]
            and len(last)-1 == demo["final"][0] == limit
            and first[-1][0] < -2.4 and middle[-1][0] < -2.4
            and video["curve"][indices[1]] == limit
            and stats.mean(final("dqn")) > max(stats.mean(final(m)) for m in ("sb3", "double", "dueling"))
            and load("heuristic")["final"].count(limit) == episodes
            and seed_means[worst] < seed_means[demo_seed]):
        raise ValueError("Han cambiado las conclusiones. Revisa el relato y las trayectorias.")


protocol, c = read("protocol"), read("selected")
limit, episodes, freq = c["limit"], c["final_episodes"], c["eval_freq"]
demo_seed, threshold = protocol["demo_seed"], protocol["threshold"]
demo = load(f"dqn_{demo_seed}")
video = json.loads(Path("docs/demo/data.json").read_text())
indices = [step // freq - 1 for step in protocol["clips"]]
first, middle, last = (video["frames"][i] for i in indices)
random_clip = video["random"]
start, change, end = [fmt(step, 0) for step in protocol["clips"]]
seed_means = {i: stats.mean(load(f"dqn_{i}")["final"]) for i in protocol["main"]}
worst = min(seed_means, key=seed_means.get)
pilot = load(f"base_{protocol['pilots'][0]}")
streak = max(sum(1 for _ in g) for full, g in groupby(
    stats.mean(v) == limit for _, v in pilot["curve"]) if full)
rates, copies = validation("learning_rate"), validation("target_update_freq")
