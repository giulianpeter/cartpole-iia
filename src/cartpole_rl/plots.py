"""Figuras y métricas calculadas exclusivamente desde los JSON."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .config import load, read

OUT = Path("figures")
METHODS = {"dqn": "DQN", "double": "Double DQN", "dueling": "Dueling DQN",
           "sb3": "DQN de SB3"}
ABLATIONS = {"dqn": "Completo", "no_target": "Sin red objetivo",
             "no_replay": "Ventana corta", "neither": "Ambos cambios"}
COLORS = ["#1F4E79", "#373737", "#666666", "#505050"]


def group(name, seeds):
    return [load(f"{name}_{seed}") for seed in seeds]


def metrics(label, runs):
    scores = np.array([r["final"] for r in runs])
    threshold = read("protocol")["threshold"]
    limit = read("base")["limit"]
    hits = []
    for r in runs:
        first = next((t for t, values in r.get("curve", []) if np.mean(values) >= threshold), None)
        if first is not None:
            hits.append(first)
    return [label, len(runs), scores.mean(), scores.std(ddof=1),
            scores.mean(1).std(ddof=1) if len(runs) > 1 else "",
            100 * np.mean(scores == limit), len(hits) if "curve" in runs[0] else "",
            np.median(hits) if hits else "",
            np.mean([r.get("seconds", 0) for r in runs])]


def save(fig, name):
    for ax in fig.axes:
        ax.spines[["right", "top"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=210)
    plt.close(fig)


def sweep_plot():
    grid = read("sweep")
    seeds = read("protocol")["sweep"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
    for ax, (key, values), title in zip(axes, grid.items(),
            ["Tasa de aprendizaje", "Intervalo de copia (pasos)"]):
        scores = np.array([[np.mean(r["final"]) for r in group(f"sweep_{key}_{v}", seeds)]
                           for v in values])
        x = np.arange(len(values))
        ax.errorbar(x, scores.mean(1), yerr=scores.std(1, ddof=1), fmt="o-",
                    color=COLORS[2], capsize=4, label=f"DQN · {len(seeds)} semillas")
        ax.scatter(scores.mean(1).argmax(), scores.mean(1).max(), s=95,
                   facecolors="none", edgecolors=COLORS[0], linewidths=2, label="Elegido", zorder=5)
        ax.set_xticks(x, [str(v).replace(".", ",") for v in values], fontsize=9)
        ax.set_xlabel(title)
        ax.grid(axis="y", alpha=.2)
        ax.legend(fontsize=9, frameon=False)
    axes[0].set_ylabel("Retorno de validación (puntos)")
    save(fig, "barrido")


def comparison():
    fig, ax = plt.subplots(figsize=(9, 4.4))
    rows = []
    p, c = read("protocol"), read("base")
    styles = [("-", None), ("--", "o"), ("-.", "s"), (":", "^")]
    for (name, label), color, (style, marker) in zip(METHODS.items(), COLORS, styles):
        runs = group(name, p["main"])
        rows.append(metrics(label, runs))
        x = [t for t, _ in runs[0]["curve"]]
        y = np.array([[np.mean(v) for _, v in r["curve"]] for r in runs])
        mean, sd = y.mean(0), y.std(0, ddof=1)
        ax.plot(x, mean, color=color, linestyle=style, marker=marker,
                markersize=3, linewidth=2 if name == "dqn" else 1.4, label=f"{label} · {len(runs)} semillas")
        ax.fill_between(x, mean-sd, mean+sd, color=color, alpha=.12 if name == "dqn" else .045)
    for name, label, style in [("random", "Aleatorio", ":"), ("heuristic", "Heurística", "--")]:
        row = metrics(label, [load(name)])
        rows.append(row)
        ax.axhline(row[2], linestyle=style, color="#303842", label=f"{label} · {c['final_episodes']} episodios")
    ax.set(xlabel="Pasos de entrenamiento", ylabel="Retorno de evaluación (puntos)",
           ylim=(-10, c["limit"] + 30), xlim=(0, c["steps"]))
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.18), ncol=3, fontsize=9, frameon=False)
    ax.grid(alpha=.2)
    save(fig, "aprendizaje")
    for name, label in ABLATIONS.items():
        if name == "no_replay":
            label = f"Ventana de {c['batch']}"
        rows.append(metrics("Ablación · " + label, group(name, p["ablation"])))
    with (OUT / "metricas.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["método", "ejecuciones", "media", "DE episodios", "DE entre semillas",
                         "éxito (%)", f"ejecuciones con {p['threshold']}", "mediana pasos si alcanza", "segundos medios"])
        writer.writerows(rows)


def training_blocks(run, ends, width):
    # Un episodio se asigna al bloque en que terminó, aunque empezara antes.
    return [np.mean([score for step, score in run["training"] if end-width < step <= end])
            for end in ends]


def training_plot():
    c, p = read("base"), read("protocol")
    width = c["eval_freq"]
    ends = np.arange(width, c["steps"] + 1, width)
    fig, ax = plt.subplots(figsize=(9, 3.75))
    for (name, label), color, style in zip(METHODS.items(), COLORS, ["-", "--", "-.", ":"]):
        runs = group(name, p["main"])
        blocks = [training_blocks(run, ends, width) for run in runs]
        ax.plot(ends, np.mean(blocks, axis=0), color=color, linestyle=style,
                linewidth=2, label=f"{label} · {len(runs)} semillas")
    for name, title, style in [("random", "Aleatorio", ":"), ("heuristic", "Heurística", "--")]:
        scores = load(name)["final"]
        ax.axhline(np.mean(scores), color="#303842", linestyle=style,
                   label=f"{title} · {len(scores)} episodios")
    ax.set(xlabel="Pasos de entrenamiento", ylabel="Retorno por episodio (puntos)",
           xlim=(0, c["steps"]), ylim=(0, c["limit"] + 25))
    ax.grid(alpha=.2)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.2), ncol=3, fontsize=9, frameon=False)
    save(fig, "entrenamiento")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    sweep_plot()
    comparison()
    training_plot()
