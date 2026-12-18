"""Configuración y comprobación de los registros y pesos asociados."""
import hashlib
import json
from pathlib import Path

import yaml


def read(name):
    config = yaml.safe_load(Path(f"configs/{name}.yaml").read_text(encoding="utf-8-sig"))
    return {**read("base"), **config} if name == "selected" else config


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_path(tag):
    return Path("models") / (tag + (".zip" if tag.startswith("sb3_") else ".pt"))


def load(tag):
    path = Path(f"results/{tag}.json")
    result = json.loads(path.read_text())
    # Los originales no registraban los parámetros que eran constantes en Python.
    archive = Path("configs/original.json")
    if archive.exists():
        index = json.loads(archive.read_text())
        if tag in index["files"]:
            record = index["files"][tag]
            if digest(path) != record["json"]:
                raise ValueError(f"Registro modificado: {path}")
            if "config" in result:
                result["config"] = {**index["defaults"], **result["config"]}
                result["model_sha256"] = record["model"]
    return result


def cached(tag, config, seed):
    path = Path(f"results/{tag}.json")
    weights = model_path(tag)
    if not path.exists() and not weights.exists():
        return None
    if not path.is_file() or not weights.is_file():
        raise ValueError(f"Par incompleto de registro y pesos: {tag}. Usa --force.")
    result = load(tag)
    if (result["config"] != config or result["seed"] != seed
            or result.get("model_sha256") != digest(weights)
            or len(result["final"]) != config["final_episodes"]):
        raise ValueError(f"Datos incompatibles: {tag}. Usa --force en una carpeta nueva.")
    return result
