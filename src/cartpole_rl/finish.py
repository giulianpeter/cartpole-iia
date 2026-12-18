"""Comparación y ablaciones después del barrido."""
from concurrent.futures import ProcessPoolExecutor

from .baselines import baselines
from .experiments import jobs, read, run
from .plots import OUT, comparison, sweep_plot, training_plot
from .record import record


def execute(job):
    name, seed, config = job
    run(config, name, [seed])
    return name, seed


def finish():
    protocol = read("protocol")
    baselines()
    OUT.mkdir(exist_ok=True)
    sweep_plot()
    with ProcessPoolExecutor(max_workers=protocol["workers"]) as pool:
        for name, seed in pool.map(execute, jobs()):
            print("Completado", name, seed, flush=True)
    comparison()
    training_plot()
    record(f"dqn_{protocol['demo_seed']}")


if __name__ == "__main__":
    finish()
