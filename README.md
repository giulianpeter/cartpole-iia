# Equilibrio en CartPole-v1

Trabajo individual de Introducción a la Inteligencia Artificial, UMH, 2026/27. El agente observa posición, velocidad, ángulo y velocidad angular. Elige empujar a izquierda o derecha. Cada paso suma un punto hasta que cae el palo, el carro sale de la pista o se alcanzan 500 pasos.

DQN, Double DQN y Dueling DQN están implementados en PyTorch en [agent.py](src/cartpole_rl/agent.py) y [train.py](src/cartpole_rl/train.py). Stable-Baselines3 (SB3) interviene solo como referencia externa. La [memoria en PDF](memoria/CartPole.pdf) lleva adjuntos cuatro vídeos y el [informe interactivo](memoria/CartPole.html). Los vídeos se encuentran en el anexo B. Para usar los controles y ver el código explicado, descarga el HTML y ábrelo en Chrome o Edge.

## Instalación limpia

Comandos para PowerShell. Si el repositorio ya está clonado, abre su carpeta y comienza en el tercer comando. Se utilizó Windows, Python 3.13, CPU y uv. El entorno de cálculo y las versiones se fijan en pyproject.toml y uv.lock.

```powershell
git clone https://github.com/giulianpeter/cartpole-iia.git
Set-Location cartpole-iia
uv sync --locked
$env:PYTHONPATH = (Resolve-Path src).Path
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m cartpole_rl.verify dqn_0
.venv/Scripts/python.exe -m cartpole_rl.plots
```

Alternativa con Python 3.13 y pip en un entorno vacío, en lugar de uv sync.

```powershell
py -3.13 -m venv .venv
.venv/Scripts/python.exe -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
$env:PYTHONPATH = (Resolve-Path src).Path
```

Al abrir otra consola vuelve a definir PYTHONPATH. En sistemas POSIX usa `export PYTHONPATH="$PWD/src"` y `.venv/bin/python`.

## Comprobar los datos archivados

```powershell
.venv/Scripts/python.exe memoria/comprobar.py --todo
.venv/Scripts/python.exe docs/demo/replay.py
.venv/Scripts/python.exe -m cartpole_rl.record dqn_0
```

El primer comando coteja las dos referencias sin entrenamiento y vuelve a evaluar los 61 modelos. Compara 6.300 puntuaciones individuales, incluidas las de validación y los pilotos. Sin `--todo` limita la revisión a las tablas y las dos referencias. El segundo repite los 50.000 pasos de DQN con semilla 0 en una carpeta temporal. Solo reconstruye la demostración tras cotejar entrenamiento, controles y evaluación final. El GIF representa el primer inicio de la primera semilla de DQN.

## Repetir desde cero

```powershell
.venv/Scripts/python.exe -m cartpole_rl.experiments all --force
```

Incluye los dos pilotos, las 30 ejecuciones del ajuste secuencial, las 20 de comparación, las 9 ablaciones adicionales y las dos referencias fijas. El barrido se ejecuta en serie. La comparación usa hasta cuatro procesos de CPU. Se imprimirá una ruta nueva bajo `runs/` con una copia de los YAML, selección, modelos, JSON, gráficos, CSV y GIF. No modifica el estudio archivado. Son 3.050.000 pasos de entrenamiento y las evaluaciones correspondientes. Para repetir solo una fase añade `--force` al comando de esa fase. Cada invocación con esa opción empieza en otra carpeta. Para reanudar un cálculo interrumpido, entra en su carpeta y usa el mismo intérprete y PYTHONPATH absolutos sin `--force`.

### Fases y reutilización de datos

```powershell
.venv/Scripts/python.exe -m cartpole_rl.baselines
.venv/Scripts/python.exe -m cartpole_rl.experiments pilots
.venv/Scripts/python.exe -m cartpole_rl.experiments sweep
.venv/Scripts/python.exe -m cartpole_rl.experiments main
.venv/Scripts/python.exe -m cartpole_rl.experiments ablation
.venv/Scripts/python.exe -m cartpole_rl.plots
```

`main` incluye SB3. Para ejecutarlo por separado usa `-m cartpole_rl.sb3_reference`. Tras el barrido, `-m cartpole_rl.finish` agrupa referencias, comparación, ablaciones y figuras. Sin `--force`, los entrenadores por lotes reutilizan resultados con la misma configuración y semilla y con pesos cuya huella SHA-256 coincide. Si falta un miembro del par o difieren los datos, se detienen. Si faltan ambos, entrenan. Si cambias la lógica del algoritmo, repite con `--force`. La caché no detecta cambios del código.

### Entrenar un solo modelo sin sobrescribir resultados

```powershell
.venv/Scripts/python.exe -m cartpole_rl.train --config configs/dqn.yaml --seeds 0
.venv/Scripts/python.exe -m cartpole_rl.train --config configs/double.yaml --seeds 0
.venv/Scripts/python.exe -m cartpole_rl.train --config configs/dueling.yaml --seeds 0
```

Cada llamada crea una carpeta bajo `runs/`. Los métodos usan la selección del barrido y después el YAML indicado. Los pilotos `base.yaml` y `pilot_low.yaml` parten de la base sin ajustar. La semilla fija el entorno, el espacio de acciones, NumPy y PyTorch. En SB3 se pasa a su constructor.

## Protocolo

- [base.yaml](configs/base.yaml) fija el entorno, los límites, las capas, los parámetros de optimización, la exploración, la memoria y los controles. [protocol.yaml](configs/protocol.yaml) define semillas, regla, umbral, ablaciones y paralelismo.
- [sweep.yaml](configs/sweep.yaml) contiene cinco tasas de aprendizaje y cinco intervalos de copia. Para cada valor se promedian primero los episodios y luego las semillas 10–12. Se conserva el primer máximo. La segunda serie parte de la tasa elegida en la primera. [selected.yaml](configs/selected.yaml) guarda los dos valores elegidos.
- Los pilotos usan la semilla 42. Las redes se comparan con las semillas 0–4. La ablación reutiliza DQN con 0–2. Sin red objetivo, la misma red produce el valor futuro y la predicción. Al reducir la memoria al lote se usan las 64 últimas transiciones, con 63 compartidas entre pasos consecutivos.
- Las políticas fijas son una elección aleatoria y la regla que empuja a la derecha si el ángulo más 0,5 veces la velocidad angular es positivo. Las dos usan los 100 inicios de la prueba final.
- Cada JSON de entrenamiento guarda semilla, configuración, segundos sin evaluaciones, pares de paso y retorno en `training`, controles voraces en `curve` y retornos de la última política en `final`. El archivo [original.json](configs/original.json) conserva las huellas de los registros y pesos originales y las constantes que el primer entrenador dejaba implícitas. Se completan en memoria al leer, sin modificar esos JSON. La versión actual escribe la configuración completa y la huella de los pesos al entrenar.
- Cada 2.500 pasos se evalúan diez inicios (10.000–10.009). Para ajustar se usan 30.000–30.099. La comparación final usa 20.000–20.099. En evaluación la red actúa sin exploración ni actualización. El presupuesto es de 50.000 pasos, independientemente de los controles.

## Leer las figuras

[Entrenamiento](figures/entrenamiento.png) promedia los episodios que terminan en cada bloque de 2.500 pasos, con el mismo peso por semilla. [Evaluación](figures/aprendizaje.png) muestra la media y una desviación típica entre semillas de los controles voraces. Las bandas se recortan al área visible. [Barrido](figures/barrido.png) representa media y desviación entre semillas de validación.

[La tabla](figures/metricas.csv) distingue la desviación típica muestral entre retornos y entre medias de semillas. El éxito equivale a durar 500 pasos. La mediana de pasos hasta 475 solo considera las semillas que alcanzaron el umbral en un control. Una celda vacía indica que no se alcanzó o no procede. Los tiempos dependen de la carga del equipo. Las referencias fijas no entrenan. SB3 conserva su propio muestreo y orden de actualización.

## Regenerar el informe

La edición archivada usa Chrome, Segoe UI y dependencias adicionales para Windows. Desde la raíz, después de la instalación anterior, ejecuta lo siguiente.

```powershell
uv pip install --python .venv/Scripts/python.exe -r requirements-informe.txt
.venv/Scripts/python.exe memoria/clips.py
.venv/Scripts/python.exe memoria/informe.py --revision
```

Los clips parten de las trayectorias verificadas en `docs/demo/data.json`. El generador comprueba el archivo del estudio, regenera las figuras, prueba la reproducción, revisa el espacio disponible y verifica los adjuntos del PDF. El relato interpreta este experimento concreto. Si cambias los datos, vuelve a revisar también las conclusiones. El modo `--entrega` exige una URL de GitHub en [entrega.yaml](memoria/entrega.yaml). La URL debe ser la del repositorio público, cuya accesibilidad hay que verificar sin iniciar sesión.

## Asistencia de IA

Utilicé Claude para generar el informe. Con ayuda de ChatGPT y Codex, diseñé y ejecuté los experimentos, programé y depuré los algoritmos, interpreté los resultados y preparé las figuras y los vídeos.
