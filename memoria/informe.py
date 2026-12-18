"""Generar desde la raíz con python memoria/informe.py. Todos los datos son locales."""
from pathlib import Path
import base64, html, csv, statistics as stats, math, sys, os
import pymupdf as pdf
from playwright.sync_api import sync_playwright
from PIL import Image

M=Path('memoria')
import re
import yaml
import medidas as m
from cartpole_rl.config import load as data
from medidas import c, fmt, limit, threshold, episodes, protocol, demo_seed, start, change, end
delivery=yaml.safe_load((M/'entrega.yaml').read_text(encoding='utf-8-sig'))
repo=(os.getenv('CARTPOLE_REPO') or delivery['repositorio'] or '').strip()
if repo and not re.fullmatch(r'https://github[.]com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?', repo):
    sys.exit('Se necesita una URL de repositorio de GitHub.')
if '--entrega' in sys.argv and not repo:
    sys.exit('Falta la URL del repositorio en memoria/entrega.yaml. No se exportó la entrega.')
m.validate()
rows=list(csv.reader((Path('figures/metricas.csv')).read_text(encoding='utf-8-sig').splitlines()))[1:]
def avg(i): return fmt(rows[i][2],2)
def degrees(seq): return fmt(abs(math.degrees(seq[-1][1])))
def line_no(name,anchor):
    lines=text(src(name)).splitlines()
    return next(i for i,line in enumerate(lines,1) if line.lstrip().startswith(anchor))
def function_code(name, function):
    import ast
    tree=ast.parse(text(src(name)))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==function)
    return snippet(name,node.lineno+1,node.end_lineno)
def fragment(name,anchor,count):
    i=line_no(name,anchor)
    return snippet(name,i,i+count-1)
autor='Giulian Catalin Peterlecean Neag'
def text(path): return Path(path).read_text(encoding='utf-8-sig')
def uri(p,mime='image/png'):return 'data:'+mime+';base64,'+base64.b64encode(Path(p).read_bytes()).decode()
def src(name):
    if name.startswith('test_'):return Path('tests')/(name+'.py')
    if name=='replay':return Path('docs/demo/replay.py')
    if name in ('clips','comprobar','medidas'):return M/(name+'.py')
    return Path('src/cartpole_rl')/(name+'.py')
def snippet(name,a,b):
    from textwrap import dedent
    lines=text(src(name)).splitlines()[a-1:b]
    return '<pre>'+html.escape(dedent(chr(10).join(lines)))+'</pre>'
def fig(name,caption):
    return f'<figure><img alt="{caption}" src="{uri("figures/"+name+".png")}"><figcaption>{caption}</figcaption></figure>'
def page(section,title,body):
    i=len(pages)
    pages.append(f"""<section class="page" id="p{i}"><header><span>IIA &nbsp; / &nbsp; CartPole-v1</span><span>{section}</span></header>
    <main><h2>{title}</h2>{body}</main><footer><span>Giulian C. Peterlecean Neag &nbsp; / &nbsp; UMH</span><span>{i+1:02d} &nbsp; / &nbsp; 10</span></footer></section>""")
def svg(w,h,body,alt):
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{alt}" xmlns="http://www.w3.org/2000/svg">{body}</svg>'
def line(x,y,x2,y2,c='#dddddd',w=1):
    return f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"/>'
def label(x,y,t,c='#444444',size=13,align='start'):
    return f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" text-anchor="{align}" font-family="Segoe UI">{t}</text>'
def cart(x,y,a,s=1,c='#1F4E79',pole='#111111',alpha=1):
    return f"""<g opacity="{alpha}" transform="translate({x} {y}) scale({s})">
    <circle cx="-24" cy="24" r="9" fill="{pole}"/><circle cx="24" cy="24" r="9" fill="{pole}"/>
    <rect x="-42" y="-19" width="84" height="36" rx="6" fill="{c}"/>
    <g transform="rotate({a})"><path d="M0 0V-153" stroke="{pole}" stroke-width="10" stroke-linecap="round"/></g>
    <circle r="6" fill="{c}" stroke="{pole}" stroke-width="2"/></g>"""
def cover():
    s=line(0,225,685,225,'#555555',2)
    for x in range(10,680,16):s+=line(x,227,x,234 if x%80==10 else 231,'#999999')
    for x,a,op in [(84,-12,.42),(207,-7,.62),(343,0,1),(478,7,.62),(601,12,.42)]:
        s+=cart(x,192,a,1,'#1F4E79','#111111',op)
    s+=label(0,264,'−2,4 m','#555555',15)+label(343,264,'0','#555555',15,'middle')+label(684,264,'+2,4 m','#555555',15,'end')
    return svg(685,286,s,'Esquema de la pista y de las posiciones límite')
def state():
    s=line(32,171,652,171,'#6a8b94',2)
    for x,t in [(32,'−2,4 m'),(652,'+2,4 m')]:
        s+=line(x,157,x,181,'#333333',3)+label(x,199,t,'#333333',13,'middle')
    s+=line(337,11,337,141,'#85a4aa',1.5)+cart(337,144,10,.82)
    s+=line(360,40,420,40)+label(429,45,'Ángulo θ · radianes')+line(377,143,439,143)+label(448,148,'Posición x · metros')
    s+=label(248,52,'Velocidad angular · rad/s',align='end')+line(253,48,326,48)
    s+=label(224,148,'Velocidad del carro · m/s',align='end')+line(230,144,295,144)
    s+=label(337,199,'←  0   empujar   1  →','#1F4E79',15,'middle')
    return svg(685,209,s,'Las cuatro componentes del estado y las dos acciones posibles')
def trace():
    d=m.video['curve']
    s=''
    for y in [0,250,500]:
        v=122-y*.2
        s+=line(39,v,661,v)+label(32,v+4,y,align='end')
    points=[(39+i*622/(len(d)-1),122-v*.2) for i,v in enumerate(d)]
    for i,((x,y),(xx,yy)) in enumerate(zip(points,points[1:])):
        s+=line(x,y,xx,yy,'#1F4E79',2.6)
    for i,(x,y) in enumerate(points):
        if i in m.indices:
            s+=f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="#111111"/>'
        else:
            s+=f'<circle cx="{x}" cy="{y}" r="3" fill="#1F4E79"/>'
        if i in (0,5,9,14,19):s+=label(x,143,fmt((i+1)*m.freq,0),align='middle')
    s+=label(5,11,"Puntos",size=12)+label(350,164,"Pasos de entrenamiento",size=12,align="middle")
    return svg(685,168,s,f"Media de {c['eval_episodes']} episodios de seguimiento para DQN con semilla {demo_seed}")
def bars():
    s=''
    labels=['DQN completo',f"Últimas {c['batch']} transiciones",'Sin red objetivo','Ambos cambios']
    for i,(name,idx) in enumerate(zip(labels,[6,8,7,9])):
        v=float(rows[idx][2])
        y=12+i*32
        s+=label(0,y+7,name,size=14)+line(184,y+2,609,y+2,'#eeeeee',13)+line(184,y+2,184+v*.85,y+2,'#1F4E79' if i==0 else '#666666',13)+label(684,y+7,fmt(v,2),size=14,align='end')
    return svg(685,130,s,'Retorno final medio sobre 500, con las semillas 0, 1 y 2')
pages=[]
link=f'<a href="{html.escape(repo)}">{html.escape(repo)}</a>' if repo else 'Repositorio público pendiente de publicación'
pages.append(f"""<section class="page cover" id="p0"><header><span>Universidad Miguel Hernández de Elche</span><span>2026 / 27</span></header>
<main><div class="kicker tag">Introducción a la Inteligencia Artificial</div>
<h1>Aprendizaje por refuerzo<br>en CartPole-v1</h1>
<p class="lead">Comparación de DQN, Double DQN y Dueling DQN</p>
{cover()}
<div class="by"><strong>{autor}</strong><p>Trabajo final &nbsp;·&nbsp; Diciembre de 2026</p>
<p style="margin-top:24px">{link}</p></div>
</main><footer><span>Aprendizaje por refuerzo</span><span>CartPole-v1 &nbsp; / &nbsp; Gymnasium</span></footer></section>""")
page('CartPole-v1 &nbsp; / &nbsp; Planteamiento','1. Introducción',f"""
<p class="lead">Un carro puede salirse de la pista con el palo casi vertical. Para completar un episodio de CartPole, el agente debe mantener el equilibrio y, al mismo tiempo, controlar el desplazamiento del carro.</p>
<p>El interés de este problema reside en que cada decisión tiene un efecto visible. Un empujón puede frenar la caída del palo y acercar el carro al borde de la pista. La recompensa, sin embargo, solo indica cuánto dura la partida. ¿Basta esa señal para que el agente aprenda a cumplir ambos objetivos?</p>
<p>El estudio compara DQN, Double DQN y Dueling DQN con el mismo presupuesto de entrenamiento. Dos referencias sencillas permiten valorar qué aporta el aprendizaje frente a una estrategia fija [7].</p>
<h2 id="mdp">2. Entorno y formulación como MDP</h2>
<p>CartPole-v1 se modela como un proceso de decisión de Markov (MDP). El simulador de Gymnasium [1] recibe la acción y calcula el estado siguiente a partir del estado actual y de la dinámica del sistema.</p>
<figure>{state()}<figcaption>Figura 1. Estado y acciones de CartPole-v1. La red recibe cuatro mediciones continuas, sin discretización ni procesamiento de imágenes.</figcaption></figure>
<h3>Estado, acciones y recompensa</h3>
<p>El estado <b>s = (x, v, θ, ω)</b> reúne la posición y la velocidad del carro, el ángulo del palo y su velocidad angular. Ante una misma inclinación, el signo de ω permite distinguir si el palo sigue cayendo o se está enderezando. El agente empuja a la izquierda (0) o a la derecha (1).</p>
<p>Cada paso aporta un punto, incluido el último. La evaluación suma esos puntos sin descuento. Durante el aprendizaje se aplica un factor γ = {fmt(c["gamma"],2)} a las recompensas futuras.</p>
<div class="two"><div><h3>Fin del episodio</h3><p>Si |θ| supera 12° o |x| supera 2,4 m, el episodio termina. En ese paso el objetivo de aprendizaje se reduce a la recompensa inmediata.</p></div><div><h3>Truncamiento por tiempo</h3><p>Si el único motivo de parada es el límite de {limit} pasos, el sistema podría seguir en equilibrio. El cálculo conserva el valor futuro [2].</p></div></div>""")
page('Métodos &nbsp; / &nbsp; Estimación del valor','3. Métodos',f"""
<p class="lead">Para cada estado, la red estima el retorno descontado que cabe esperar al empujar en cada dirección y seguir después la política voraz. Cada estimación se representa mediante Q(s, a).</p>
<div class="call row"><b>4 mediciones</b><span>→</span><b>{c["hidden"][0]} · ReLU</b><span>→</span><b>{c["hidden"][1]} · ReLU</b><span>→</span><b>Q izquierda &nbsp;·&nbsp; Q derecha</b></div>
<h3>3.1. DQN y la red objetivo [3]</h3>
<p>El agente almacena hasta {fmt(c["capacity"],0)} transiciones y extrae lotes aleatorios de {c["batch"]} para mezclar experiencias alejadas en el tiempo. El entrenamiento ajusta la predicción de la red actual Q a un objetivo <i>y</i> calculado con una copia Q̄, que permanece fija entre sincronizaciones.</p>
<p class="formula">DQN &nbsp; y = r + γ (1 − d) máx<sub>a′</sub> Q̄(s′, a′)</p>
<p>La recompensa inmediata es <i>r</i> y el siguiente estado es <i>s′</i>. El indicador <i>d</i> vale 1 ante un fallo real y 0 en los demás casos. En el código, <code>argmax</code> elige una acción por fila y <code>gather</code> consulta su valor en la copia.</p>
{function_code('agent','bellman')}
<h3>3.2. Double DQN y la selección de acciones [4]</h3>
<p class="formula">Double &nbsp; y = r + γ (1 − d) Q̄(s′, arg máx<sub>a′</sub> Q(s′, a′))</p>
<p>Double DQN elige la acción con la red actual y la evalúa con la copia. Esta separación busca reducir la sobreestimación que puede producirse al elegir y valorar con las mismas predicciones imprecisas.</p>
<p>En una prueba con γ = 0,5, r = 1 y d = 0, Q predice [4, 1] y Q̄ predice [2, 8]. DQN escoge la derecha y obtiene <b>1 + 0,5 × 8 = 5</b>. Double elige la izquierda y consulta esa posición en la copia. Su objetivo es <b>1 + 0,5 × 2 = 2</b>.</p>
<h3>3.3. Dueling DQN y el valor del estado [5]</h3>
<p class="formula">Q(s, a) = V(s) + A(s, a) − [A(s, 0) + A(s, 1)] / 2</p>
<p>Una rama estima el valor del estado <i>V</i> y otra la ventaja <i>A</i> de cada acción. Al restar la ventaja media, las dos salidas comparten el valor del estado. El objetivo de DQN se mantiene para aislar el efecto de la arquitectura.</p>
{fragment('agent','return self.value',1)}
<p>Los tres métodos se implementan en PyTorch con pérdida de Huber, norma del gradiente limitada a {c["clip_norm"]} y optimizador Adam. Stable-Baselines3 (SB3) [6] se usa solo como referencia externa.</p>""")
page('Diseño experimental &nbsp; / &nbsp; Protocolo','4. Diseño experimental',f"""
<p class="lead">En el primer piloto, DQN alcanzó {limit} puntos en {m.streak} controles consecutivos y terminó con una media de {fmt(stats.mean(m.pilot["final"]),2)}. Para evitar que un máximo puntual oculte una caída posterior, la comparación utiliza siempre el último modelo.</p>
<h3>Políticas de referencia</h3>
<p>La política aleatoria elige cada dirección con igual probabilidad. La heurística empuja a la derecha si θ + {fmt(protocol["gain"])}ω &gt; 0 y a la izquierda en caso contrario. Así anticipa hacia dónde gira el palo, aunque ignora la posición del carro.</p>
<h3>Presupuesto y exploración</h3>
<p>El entrenamiento termina a los {end} pasos. Las primeras {fmt(c["learning_starts"],0)} acciones son aleatorias. Después, la red se actualiza una vez por paso. La probabilidad de explorar baja linealmente de {c["epsilon_start"]:g} a {fmt(c["epsilon_end"],2)} durante el primer {fmt(c["decay_fraction"]*100,0)} % del entrenamiento y luego permanece constante.</p>
<h3>Evaluación independiente</h3>
<p>Cada {fmt(m.freq,0)} pasos, un segundo entorno evalúa la red en {c["eval_episodes"]} episodios. La prueba final utiliza {episodes} episodios distintos. En ambas pruebas los pesos permanecen fijos y el agente elige la acción de mayor valor (ε = 0). La eficiencia se mide por los pasos hasta el primer control con una media de al menos {threshold} puntos.</p>
{fig('barrido','Figura 2. Retorno de validación de DQN. Cada punto resume tres entrenamientos. Las barras indican una desviación típica entre semillas y el círculo señala el valor elegido en cada barrido.')}
<h3>Selección de hiperparámetros</h3>
<p>Con una copia cada {m.read("base")["target_update_freq"]} pasos, la tasa de aprendizaje {fmt(m.rates[0][0],4)} obtuvo {fmt(m.rates[0][1],2)} puntos, frente a {fmt(m.rates[1][1],2)} con {fmt(m.rates[1][0],4)}. Con la tasa elegida se probaron {len(m.copies)} intervalos. El mejor fue de {m.copies[0][0]} pasos ({fmt(m.copies[0][1],2)} puntos), seguido de {m.copies[1][0]} ({fmt(m.copies[1][1],2)}). El barrido secuencial deja combinaciones sin probar.</p>
<p>El ajuste usó las semillas {m.seeds('sweep')} y los inicios {m.interval(protocol['validation_seed'],episodes)}. La comparación empleó las semillas {m.seeds('main')} y los inicios {m.interval(c['final_seed'],episodes)}. Los controles usaron los inicios {m.interval(c['eval_seed'],c['eval_episodes'])}. Los pilotos con semilla {m.seeds('pilots')} quedaron fuera de las medias.</p>
""")
page('Resultados &nbsp; / &nbsp; Curvas de aprendizaje','5. Resultados',f"""
<p class="lead">La mejora más clara se produjo en la segunda mitad del entrenamiento. Las curvas recogen las partidas de entrenamiento y las evaluaciones periódicas sin exploración.</p>
<h3>5.1. Retorno durante el entrenamiento</h3>
{fig('entrenamiento',f'Figura 3. En cada bloque de {fmt(m.freq,0)} pasos se promedian los retornos de los episodios que terminaron en él y después las medias de las semillas. Las líneas horizontales representan las dos políticas sin entrenamiento.')}
<h3>5.2. Evaluación sin exploración</h3>
{fig('aprendizaje','Figura 4. Retorno medio en los controles de evaluación. Las bandas muestran una desviación típica entre cinco semillas, recortada al área visible. Cada referencia horizontal resume 100 episodios.')}
<p>Durante el entrenamiento, una acción aleatoria puede interrumpir una partida estable. En los controles, la red siempre elige la acción que considera mejor. El anexo B muestra el efecto del estado inicial.</p>""")

def table(group):
    s=f'<div class="scroll"><table><thead><tr><th>Método</th><th>Media ± DE</th><th>DE semillas</th><th>Éxito</th><th>≥{threshold}</th><th>Pasos</th><th>Tiempo</th></tr></thead><tbody>'
    for i,r in enumerate(group):
        label_,n,avg,sd,seed,success,hits,steps,time=r
        name=label_.replace('Ablación · ','')
        values=[name,fmt(avg,2)+' ± '+fmt(sd,2),fmt(seed,2) if seed else '–',fmt(success)+' %',f'{hits}/{n}' if hits else '–',fmt(steps,0) if steps else '–',fmt(time)+' s' if seed else '–']
        s+=('<tr class="win">' if i==0 else '<tr>')+''.join('<td>'+x+'</td>' for x in values)+'</tr>'
    return s+'</tbody></table></div>'
def media_incompletos(metodo):
    return fmt(stats.mean(v for i in protocol['main'] for v in data(f'{metodo}_{i}')['final'] if v < limit),2)
page('Resultados &nbsp; / &nbsp; Evaluación final','5.3. Comparación de las políticas finales',f"""
<p class="lead">DQN obtuvo la mejor media entre las redes, con {avg(0)} puntos. La regla basada en el ángulo y la velocidad angular completó los {episodes} episodios sin entrenamiento.</p>
{table(rows[:6])}
<p class="note">Tabla 1. Retorno medio y desviación típica (DE) entre episodios, en puntos. «DE semillas» mide la dispersión de las medias por entrenamiento. El éxito equivale a durar {limit} pasos. «≥{threshold}» cuenta los entrenamientos que alcanzaron el umbral en un control. «Pasos» indica la mediana hasta alcanzarlo entre los que lo lograron. El tiempo es la media por entrenamiento en CPU, sin evaluaciones.</p>
<h3>Duración de los episodios y tasa de éxito</h3>
<p>DQN completó {m.final('dqn').count(limit)} de {len(m.final('dqn'))} episodios. Double completó {m.final('double').count(limit)} y Dueling, {m.final('dueling').count(limit)}. Sin embargo, cuando el episodio acabó antes del límite, Double duró {media_incompletos('double')} pasos de media y Dueling, {media_incompletos('dueling')}. Esa diferencia explica por qué Dueling obtuvo mayor retorno medio con menos éxitos.</p>
<h3>5.4. Efecto de la red objetivo y la memoria de repetición</h3>
<figure>{bars()}<figcaption>Figura 5. Retorno medio de DQN en puntos. Las cuatro condiciones comparten las semillas {m.seeds('ablation')}. Por eso el control completo alcanza {avg(6)} puntos en esta comparación y {avg(0)} en la tabla 1.</figcaption></figure>
{table(rows[6:])}
<p class="note">Tabla 2. Estudio de ablación con {episodes*len(protocol['ablation'])} episodios por fila. Se aplican las mismas métricas de la tabla 1. Un guion en la columna «Pasos» indica que ninguna semilla alcanzó el umbral.</p>
<p>Sin red objetivo, DQN quedó por debajo del azar ({avg(7)} frente a {avg(4)} puntos). Con la copia y una memoria de un solo lote obtuvo {avg(8)} puntos.</p>""")
page('Interpretación de los resultados','6. Discusión y limitaciones',f"""
<h3>Estabilidad del aprendizaje</h3>
<p>Cuando se elimina la red objetivo, la misma red calcula la predicción y el valor futuro que sirve para corregirla. Cada actualización puede desplazar ambos valores. Esta dependencia podría explicar el bajo retorno de la tabla 2. Para contrastar la hipótesis habría que seguir la evolución del objetivo sobre un lote fijo.</p>
<p>Al limitar la memoria a {c['batch']} transiciones, dos lotes consecutivos comparten {c['batch']-1} experiencias. El agente vuelve a aprender de situaciones casi idénticas. La intervención cambia a la vez la variedad y la antigüedad de las muestras, por lo que el experimento no permite separar ambos efectos.</p>
<h3>Alcance de la comparación</h3>
<p>Los hiperparámetros se ajustaron con DQN y se aplicaron a las demás redes. Double podría necesitar otro intervalo de copia si las redes discrepan con frecuencia. En Dueling, compartir el valor del estado entre solo dos acciones quizá aporte una ventaja pequeña. El estudio no midió directamente ninguno de esos efectos.</p>
<p>Los {len(m.final('dqn'))} episodios de cada método proceden de {len(protocol['main'])} entrenamientos que comparten inicios de evaluación. DQN promedió {fmt(m.seed_means[demo_seed],2)} puntos con la semilla {demo_seed} y {fmt(m.seed_means[m.worst],2)} con la semilla {m.worst}. La dispersión entre semillas limita la precisión de las comparaciones. SB3 alcanzó el umbral en {rows[3][6]} entrenamientos, pero su media final fue de {avg(3)} puntos.</p>
<h2 id="conclusiones">7. Conclusiones</h2>
<p>La recompensa de un punto por paso permitió aprender a mantener el equilibrio dentro de la pista. Con el presupuesto fijado, DQN completó el {fmt(rows[0][5])} % de los episodios y superó a las dos variantes en retorno medio. La mayor pérdida de rendimiento se produjo al retirar la red objetivo.</p>
<p>Para controlar este carro en las condiciones ensayadas, la regla heurística fue la opción más eficaz. Para averiguar si la ventaja de DQN sobre las demás redes se mantiene, el siguiente experimento debería ajustar cada método por separado y ampliar el número de semillas.</p>
<h2 id="ia">8. Declaración de uso de IA</h2>
<p>Claude se utilizó para generar el informe. ChatGPT y Codex ayudaron a diseñar los experimentos y a generar y depurar el código, en especial la actualización de las redes y la automatización de los entrenamientos. También se emplearon para ejecutar pruebas, interpretar datos y preparar figuras y vídeos.</p>
<p>Con ayuda de la IA, programé en Python versiones simplificadas de los objetivos de DQN y Double DQN. Comprobé a mano los cálculos de ambos métodos.</p>
""")

refs=[
('Farama Foundation','Cart Pole · Classic Control','https://gymnasium.farama.org/environments/classic_control/cart_pole/','Estado, acciones, recompensa y límites del entorno.'),
('Farama Foundation','Handling Time Limits','https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/','Tratamiento de un estado terminal y de un corte temporal.'),
('Mnih, V. et al. (2015)','Human-level control through deep reinforcement learning','https://doi.org/10.1038/nature14236','Nature, 518, 529–533. Red objetivo y memoria de repetición.'),
('Van Hasselt, H., Guez, A. y Silver, D. (2016)','Deep Reinforcement Learning with Double Q-learning','https://arxiv.org/abs/1509.06461','AAAI. Separación de la selección y la evaluación de acciones.'),
('Wang, Z. et al. (2016)','Dueling Network Architectures for Deep Reinforcement Learning','https://proceedings.mlr.press/v48/wangf16.html','ICML, PMLR 48, 1995–2003. Valor del estado y ventajas.'),
('Stable-Baselines3','DQN','https://stable-baselines3.readthedocs.io/en/master/modules/dqn.html','API y parámetros de la implementación de referencia.')]
refs_html=''.join(f'<div class="ref"><b>[{i}]</b><div>{a}. <a href="{u}">{t}</a>.<br><small>{d}</small></div></div>' for i,(a,t,u,d) in enumerate(refs,1))
page('Fuentes y materiales','9. Referencias',f"""
{refs_html}
<div class="ref"><b>[7]</b><div>Universidad Miguel Hernández de Elche (2026/27). <i>Introducción a la Inteligencia Artificial</i>.<br><small>Propuesta del trabajo, temas 6 y 7 y prácticas de Q-learning. El tema 7 presenta DQN y propone estudiar Double y Dueling en las diapositivas 77 y 78.</small></div></div>
<h3>Datos y entorno de ejecución</h3>
<p>Los experimentos se ejecutaron en Windows con un AMD Ryzen 9 8945HS, Python 3.13, PyTorch 2.15.0+cpu, Gymnasium 1.4.0 y SB3 2.9.2. Cada proceso utilizó un hilo de PyTorch. Los tiempos dependen de la carga concurrente del equipo.</p>
<p>Los registros de <code>results/</code> contienen los retornos de entrenamiento, las evaluaciones periódicas y la prueba final. El archivo <code>figures/metricas.csv</code> reúne los estadísticos de las tablas 1 y 2. Los parámetros y las semillas se recogen en <code>configs/</code>.</p>
<h3>Reproducción de los resultados</h3>
<p>El programa <code>memoria/comprobar.py --todo</code> vuelve a evaluar los modelos guardados y compara cada episodio con el registro original. La verificación automática reprodujo las 6.300 puntuaciones de los 61 modelos y las dos políticas de referencia. El recuento incluye los pilotos y el barrido. El programa <code>docs/demo/replay.py</code> repite el entrenamiento de DQN con semilla {demo_seed} y coteja los retornos y las evaluaciones antes de generar la demostración.</p>
<p class="note">El repositorio indicado en la portada incluye las instrucciones de instalación y ejecución. El anexo A describe la implementación y el anexo B reúne los vídeos.</p>
""")
def block(name,lines,desc):
    dest='test_agent' if name=='tests/' else name.split('.')[0]
    return f'<div class="block"><b><a href="#code-{dest}">{name}</a><span>{lines}</span></b><div>{desc}</div></div>'
page('Anexo A &nbsp; / &nbsp; Código del agente','Anexo A. Implementación del agente',f"""
<p class="lead">Cada interacción genera una transición. La memoria permite que esa experiencia participe en una actualización inmediata o en otra miles de pasos después.</p>
{block('agent.py','Network · forward','El constructor define las capas y <code>forward</code> las aplica. Un lote de 64 estados tiene forma (64, 4). La red devuelve (64, 2). En Dueling se añade una columna (64, 1) con el valor común a ambas acciones.')}
{block('train.py','train · interacción','El entrenamiento y la evaluación usan entornos independientes. Durante la exploración se sortea la acción. En los demás pasos, <code>act</code> devuelve el índice del máximo. La transición se guarda antes de reiniciar el episodio.')}
{fragment('train','action = env.',4)}
{block('agent.py','ReplayBuffer','La memoria reserva cinco arrays. El resto de dividir el contador por la capacidad determina la posición de escritura. Cuando se llena, vuelve al índice cero. El muestreo extrae índices sin repetir dentro del lote.')}
{block('agent.py','DQNAgent','La red objetivo empieza como una copia de la principal. El contexto <code>no_grad()</code> evita que el cálculo del objetivo genere gradientes. La página 3 detalla la función de Bellman.')}
{fragment('agent','prediction =',8)}
{block('agent.py','learn · gradiente','El agente selecciona el valor de la acción ejecutada y lo compara con <i>y</i>. Tras borrar los gradientes anteriores, calcula los nuevos y limita su norma. Adam actualiza los pesos. Durante el aprendizaje, la copia se sincroniza cada 250 pasos.')}
{block('train.py','evaluate · salida','La evaluación usa la política voraz. Los pesos se guardan en un archivo PT y las puntuaciones en JSON. Los argumentos de consola permiten cambiar la configuración y las semillas.')}
<p class="note screen"><a href="#fuentes">Consultar el código completo con las explicaciones de cada bloque</a></p>
""")

def film(tag,title,explanation):
    poster=uri(M/(tag+'.png'))
    return f"""<figure><video controls playsinline preload="metadata" aria-label="{title}" poster="{poster}" src="{uri(M/(tag+'.mp4'),'video/mp4')}"></video><img src="{poster}" alt="{title}"><h3>{title}</h3><figcaption>{explanation}</figcaption></figure>"""
page('Anexo B &nbsp; / &nbsp; Demostración','Anexo B. Evolución del aprendizaje',f"""
<p class="lead">Los cuatro episodios parten del mismo estado. Al azar, el palo cae casi de inmediato. En las dos etapas intermedias, el agente mantiene el palo erguido, pero el carro sale de la pista por la izquierda.</p>
<div class="media">
{film('azar',f'01 &nbsp; Al azar · {len(m.random_clip)-1} puntos',f'El carro sigue cerca del centro. El palo se inclina {degrees(m.random_clip)}° y cae. Reproducción a una décima de la velocidad real.')}
{film('inicio',f'02 &nbsp; A los {start} pasos · {len(m.first)-1} puntos',f'El carro alcanza {fmt(m.first[-1][0],3)} m con el palo inclinado solo {degrees(m.first)}°. El episodio termina al cruzar el límite. Reproducción a media velocidad.')}
{film('cambio',f'03 &nbsp; A los {change} pasos · {len(m.middle)-1} puntos',f'El episodio dura {len(m.middle)-len(m.first)} pasos más y vuelve a salir por la izquierda. La media del control fue de {fmt(m.video["curve"][m.indices[1]],0)}. Reproducción a media velocidad.')}
{film('final',f'04 &nbsp; A los {end} pasos · {len(m.last)-1} puntos',f'A velocidad real se aprecian las correcciones. El carro permanece entre {fmt(min(x for x,_,_ in m.last),2)} y {fmt(max(x for x,_,_ in m.last),2)} m. Se agota el tiempo.')}
</div>
<h3 id="momento">A los {change} pasos, el resultado dependía del punto de partida</h3>
{trace()}
<figcaption>Figura 6. Media de los controles de DQN, semilla {demo_seed}. Los cuadrados marcan los vídeos. Tras alcanzar {limit}, el siguiente control baja a {fmt(m.video['curve'][m.indices[1]+1])}. Fuente · dqn_{demo_seed}.json.</figcaption>
<p class="note">Al repetir el entrenamiento coincidieron los retornos, los {len(m.demo['curve'])} controles y las {episodes} puntuaciones finales. El inicio {fmt(c['final_seed'],0)} se empleó para la demostración tras seleccionar los parámetros.</p>
<p class="note print"><b>Vídeos adjuntos al PDF.</b> El panel de adjuntos contiene azar.mp4, inicio.mp4, cambio.mp4 y final.mp4. La versión HTML permite reproducirlos directamente.</p>""")

sections={
'agent':[
(1, 'Preparación', 'Utiliza NumPy para la memoria y PyTorch para los tensores y el cálculo de gradientes. deepcopy crea una red independiente.'),
('class Network', 'Arquitectura', 'Transforma cuatro medidas en dos capas ocultas. ReLU pone a cero los valores negativos entre capas. Las salidas finales conservan valores reales.'),
('def forward', 'Predicción', 'Si existe la rama de valor, la red resta la media por fila. keepdim mantiene una columna para sumarla a las dos acciones del mismo estado.'),
('def bellman', 'Objetivo de Bellman', 'Elige el índice con la red correspondiente y lo consulta siempre en target. squeeze elimina la dimensión de tamaño uno. La máscara booleana corta el futuro únicamente si hubo un final real.'),
('class ReplayBuffer', 'Memoria', 'Reserva una columna por componente. Cada fila representa un paso. Utiliza enteros para las acciones y booleanos para el fin del episodio.'),
('def add', 'Escritura circular', 'Un contador absoluto y el operador módulo permiten reutilizar posiciones sin desplazar otras filas. zip con strict exige las cinco componentes.'),
('def sample', 'Muestreo', 'El muestreo se limita a posiciones ya escritas. Utiliza los mismos índices en todas las columnas para mantener cada transición unida.'),
('class DQNAgent', 'Construcción del agente', 'Sin red objetivo, ambas variables apuntan a la misma red. Al desactivar replay, el agente reduce la memoria a 64 filas. Como el lote también contiene 64 transiciones, cada ajuste utiliza la ventana completa.'),
('@torch.no_grad', 'Acción voraz', 'Convierte el estado en tensor. El índice de la mayor salida es la acción y item devuelve un entero que entiende Gymnasium.'),
('def learn', 'Estimación del futuro', 'Double requiere una pasada adicional con la red actual. El cálculo del objetivo se realiza sin gradientes.'),
('prediction =', 'Actualización', 'La pérdida es cuadrática cerca de cero y lineal para errores grandes. Adam usa su gradiente. El agente sincroniza la red objetivo después del ajuste en los pasos programados.')],
'train':[
(1, 'Entorno y utilidades', 'Gymnasium proporciona el simulador. Los parámetros se leen de archivos YAML y las medidas se guardan en JSON. Un reloj monotónico mide el tiempo de entrenamiento.'),
('def evaluate', 'Evaluación', 'Cada episodio parte de una semilla distinta y suma las recompensas hasta un fin o truncamiento. La evaluación no modifica la memoria del agente.'),
('def train', 'Inicialización', 'Separa entrenamiento y evaluación para que los controles nunca reinicien una partida de aprendizaje. La misma semilla inicializa NumPy, PyTorch, el entorno y su espacio de acciones.'),
('for step in', 'Exploración', 'El agente elige al azar durante el arranque. Después compara un número aleatorio uniforme con ε. Al bajar ε, la red toma más decisiones.'),
('following, reward', 'Experiencia', 'Guarda el estado de llegada antes de reemplazarlo por el de un nuevo episodio. Registra el par de paso global y retorno al terminar cada partida.'),
('if step >', 'Controles', 'Entrena tras el arranque. Detiene el cronómetro antes de cada control y vuelve a arrancarlo después. Cada registro guarda diez puntuaciones individuales.'),
('final = evaluate', 'Resultados', 'Calcula las puntuaciones finales sin modificar la red. Guarda sus pesos y un JSON con configuración, semilla, tiempos, episodios y evaluaciones.'),
('def main', 'Ejecución', 'Los pilotos parten de la configuración base. Las variantes utilizan la selección del barrido. Cada prueba se guarda en una carpeta nueva para conservar los originales.')],
'baselines':[
(1, 'Dependencias', 'Comparte la misma función de evaluación para que solo cambie la forma de elegir la acción.'),
('def heuristic', 'Regla', 'El signo de la combinación de ángulo y velocidad decide el lado. int transforma verdadero en 1 y falso en 0.'),
('def baselines', 'Referencias', 'Fija la semilla del muestreo aleatorio, evalúa ambas políticas y guarda sus retornos sin asignarles un tiempo de entrenamiento.')],
'experiments':[
(1, 'Entrenadores', 'Utiliza la misma función de entrenamiento para los métodos propios. Solo la referencia externa importa SB3.'),
('def run', 'Reanudación', 'Comprueba cada par de archivos. Entrena solo cuando no existe y devuelve la media de las medias por semilla.'),
('def sweep', 'Selección', 'Para cada parámetro recorre los candidatos y conserva el mejor como base del siguiente barrido. En empate queda el primero.'),
('def pilots', 'Pilotos', 'Ambos entrenamientos preliminares quedan fuera de la tabla principal.'),
('def jobs', 'Comparaciones', 'Combina cada método con las semillas del protocolo y reutiliza DQN como control de la ablación.'),
('def fresh', 'Aislamiento', 'Copia los YAML a un directorio nuevo. Allí no hay registros anteriores que reutilizar.'),
('if __name__', 'Fases', 'Elige una fase o la secuencia completa. Con --force trabaja en una carpeta nueva.')],
'finish':[
(1, 'Procesos', 'Cada tarea identifica un método y una semilla. Los módulos de visualización generan las figuras y el GIF.'),
('def execute', 'Tareas', 'Cada proceso recibe una configuración y ejecuta una sola semilla del método indicado.'),
('def finish', 'Comparación completa', 'Crea primero los trabajos de las cinco semillas y luego las tres variantes de ablación. Espera a reunir todos los datos antes de crear la tabla y el GIF.'),
('if __name__', 'Arranque', 'Protege el inicio para que los procesos nuevos de Windows no vuelvan a crear otro grupo de procesos.')],
'sb3_reference':[
(1, 'Referencia independiente', 'Importa el DQN de la biblioteca exclusivamente para esta comparación. Utiliza el evaluador común.'),
('def reference', 'Ajustes', 'Iguala el presupuesto, las capas, los parámetros de exploración y la frecuencia de actualización. Cada interacción produce una actualización después del arranque.'),
('def act', 'Predicción', 'Solicita una acción determinista y convierte su formato al entero del simulador.'),
('class Monitor', 'Monitor', 'Recoge los retornos guardados por el entorno. En el inicio de la siguiente recogida de datos ya se ha aplicado el gradiente del paso anterior.'),
('def measure', 'Cronómetro', 'Acumula el coste de cada control para descontarlo. El control de 50.000 pasos se hace tras finalizar el entrenamiento.'),
('final = evaluate', 'Exportación', 'Evalúa los cien inicios finales. Guarda el modelo ZIP de la biblioteca y sigue el mismo esquema JSON que en el resto de métodos.'),
('if __name__', 'Semillas', 'Repite la configuración seleccionada con las cinco semillas principales.')],
'plots':[
(1, 'Agrupación', 'Define etiquetas legibles para cada método. Los nombres internos se corresponden con los prefijos de los archivos.'),
('def group', 'Lectura', 'Agrupa las ejecuciones solicitadas sin mezclar semillas del ajuste y de la comparación.'),
('def metrics', 'Estadísticos', 'Busca el primer control que cruza 475. Calcula dos dispersiones muestrales distintas, entre episodios y entre medias de semillas. Los fallos no entran en la mediana de pasos.'),
('def save', 'Salida', 'Ajusta los márgenes y exporta cada figura a 210 puntos por pulgada.'),
('def sweep_plot', 'Barrido', 'Cada fila agrupa tres medias para un valor. Las barras muestran desviación típica y argmax señala el primer máximo.'),
('def comparison', 'Curvas', 'Promedia los diez episodios de cada control por semilla. Después dibuja la media y la banda de las cinco semillas.'),
('for name, label, style', 'Referencias', 'Las políticas sin entrenamiento tienen una media horizontal. La leyenda indica cuántas evaluaciones se hicieron.'),
('for name, label in ABLATIONS', 'Tabla', 'Agrega las cuatro condiciones de ablación, esta vez usando tres semillas. Escribe el archivo de métricas con cabeceras explícitas.'),
('def training_blocks', 'Bloques', 'Asigna el retorno al bloque en que terminó el episodio, sin repartirlo ni contar dos veces el mismo final.'),
('def training_plot', 'Aprendizaje', 'Cada semilla aporta una media por bloque. Añade las dos referencias sin entrenamiento.'),
('if __name__', 'Regeneración', 'Crea la carpeta de figuras y regenera los gráficos a partir de resultados guardados.')],
'verify':[
(1, 'Preparación', 'Utiliza el evaluador original para comparar las salidas episodio por episodio.'),
('if __name__', 'Comprobación de pesos', 'Reconstruye la arquitectura a partir de la configuración. La comprobación se detiene si una sola puntuación difiere, aunque la media coincida.')],
'record':[
(1, 'Preparación', 'ImageIO codifica el GIF y Gymnasium proporciona las imágenes originales.'),
('def record', 'Modelo', 'Recupera la red y reinicia con el primer estado de la evaluación final.'),
('frames =', 'Fotogramas', 'Toma una de cada dos imágenes y reduce la resolución. Mantiene todos los pasos físicos aunque se omita una imagen.'),
('env.close()', 'Control', 'Comprueba la duración contra el primer retorno y guarda el GIF con 40 milisegundos por imagen.'),
('if __name__', 'Uso', 'El argumento identifica el modelo que se graba.')],
'replay':[
(1, 'Registra de referencia', 'Abre el resultado de la semilla 0 y guarda una referencia a la función de evaluación original.'),
('def episode', 'Trayectoria', 'Desde el mismo estado inicial (semilla 20.000), el programa registra la posición, el ángulo y la acción. El último estado no tiene acción y lo marca con −1.'),
('def capture', 'Captura', 'Al terminar cada control genera un episodio extra en otro entorno. Ese episodio queda fuera del aprendizaje.'),
('t.evaluate =', 'Repetición', 'Ejecuta train en una carpeta temporal para conservar los modelos originales. Exige que coincidan las series de entrenamiento, seguimiento y evaluación final.'),
('env.action_space.seed', 'Demostración', 'Guarda también las referencias, inserta los datos en el reproductor y conserva el JSON que alimenta los cuatro clips.')],
'clips':[
(1, 'Entradas', 'Lee las trayectorias verificadas y define la tipografía y los colores para la representación del simulador.'),
('for tag,seq', 'Selección', 'Elige la referencia aleatoria y los controles sexto, decimoquinto y vigésimo. El último estado indica cómo acabó el episodio.'),
('fps=', 'Tiempo', 'La velocidad determina cuántos pasos corresponden a un fotograma a 25 imágenes por segundo. Deja una pausa al final para leer el desenlace.'),
('for k in', 'Escena', 'Transforma la posición en coordenadas horizontales. El seno y el coseno del ángulo sitúan el extremo del palo. Los textos muestran la acción y las mediciones de ese instante.'),
('d.rectangle((0,380', 'Exportación', 'Añade una explicación en pantalla. El fotograma final sirve de resumen en papel y el codificador guarda la secuencia completa.')],
'test_agent':[
(1, 'Objetivos distintos', 'La prueba emplea dos redes que discrepan. La prueba exige que el objetivo valga 5 en DQN y 2 en Double.'),
(13, 'Corte temporal', 'Con los mismos valores futuros, un fallo real devuelve 1 y una transición no terminal devuelve 3.'),
(20, 'Dueling', 'Comprueba que cada estado tiene dos salidas y que su media es el valor del estado.'),
(27, 'Capacidad', 'Al añadir tres elementos en dos plazas, se deben conservar los dos últimos.')],
'test_plots':[
(1, 'Métricas', 'Un conjunto pequeño permite contrastar a mano el éxito, la desviación, la mediana y la media de tiempos.'),
(17, 'Figuras', 'Sustituye la carga por datos sintéticos en una carpeta temporal. Verifica que aparecen diez filas y dos gráficos sin tocar los experimentos.')],
'test_training':[
(1, 'Pruebas de integración', 'Ejecuta 80 pasos para Double, Dueling, la ablación conjunta y SB3. Comprueba dos controles, dos evaluaciones finales y el JSON de cada caso.')],
'comprobar':[
(1, 'Comprobación independiente', 'Prepara un entorno nuevo con las semillas de evaluación originales. La rutina evalúa los modelos guardados sin entrenar de nuevo.'),
('for method, seed', 'Recarga', 'Revisa la configuración y las huellas antes de recuperar la red. SB3 lee su propio ZIP. Los demás métodos cargan pesos de PyTorch.'),
('scores = evaluate', 'Igualdad episodio a episodio', 'Repite los cien inicios con cada política y compara la lista completa con el JSON. Comprueba también el número de episodios disponibles por método.')],
'config':[
(1, 'Lectura', 'Combina los valores seleccionados con la base y lee YAML con o sin marca de codificación.'),
('def digest', 'Integridad', 'Calcula SHA-256 sobre los bytes. Los pesos de SB3 son un ZIP y los demás son archivos PT.'),
('def load', 'Originales', 'Recupera las constantes del primer entrenamiento que aún no se escribían en el JSON. Comprueba la huella antes de completar la configuración en memoria.'),
('def cached', 'Reanudación', 'Si faltan ambos archivos, se inicia el entrenamiento. Si solo falta uno o algún dato difiere, el programa interrumpe la ejecución para evitar una mezcla.')],
'medidas':[
(1, 'Formato', 'Presenta las cantidades con coma decimal y agrupa los inicios de evaluación.'),
('def final', 'Puntuaciones', 'Reúne las puntuaciones finales y ordena los candidatos por su retorno medio en validación.'),
('def validate', 'Consistencia', 'Comprueba los registros, vuelve a dibujar las figuras y detiene la exportación si las interpretaciones ya no se corresponden con la prueba.'),
('protocol, c =', 'Datos del relato', 'Localiza la peor semilla, las trayectorias mostradas y la racha del piloto directamente en los registros.')],
'test_protocol':[
(1, 'Separación', 'Comprueba que los grupos de inicios no se solapan y que el barrido tiene suficientes valores.'),
('def test_archive', 'Archivo', 'Repite la selección desde los resultados guardados y verifica la comparación.'),
('def test_cache', 'Fallos controlados', 'Una configuración cambiada, un modelo dañado o la ausencia del archivo deben impedir reutilizar el registro.'),
('def test_cli', 'Consola', 'Sustituye el entrenador y comprueba qué configuración y directorio recibe.'),
('def test_force', 'Repetición', 'Verifica que la carpeta nueva contiene la configuración y arranca sin datos.'),
('def test_training_blocks', 'Extremos', 'Un episodio que acaba en el límite del bloque solo pertenece a ese bloque.')],
}
def library():
    result='<div class="library" id="fuentes"><h2>Código explicado por bloques</h2><p>Cada archivo se puede desplegar para consultar las líneas originales y su explicación. Los números corresponden a los archivos del proyecto.</p>'
    for name,b in sections.items():
        b=[(line_no(name,k) if isinstance(k,str) else k,t,n) for k,t,n in b]
        lines=text(src(name)).splitlines()
        result+=f'<details id="code-{name}"><summary>{src(name).as_posix()} · {len(lines)} líneas</summary>'
        for j,(start,title,notes) in enumerate(b):
            end=b[j+1][0]-1 if j+1<len(b) else len(lines)
            assert 0<start<=end<=len(lines), (name,start,end)
            result+=f'<h3>{title}</h3><p>{notes}</p><pre>'
            for n in range(start,end+1):
                line_=html.escape(lines[n-1])
                if line_.strip().startswith('#'):line_='<span class="comment">'+line_+'</span>'
                result+=f'<i>{n}</i>{line_}'+chr(10)
            result+='</pre>'
        result+='</details>'
    return result+'</div>'
menu=''.join(f'<a href="#{key}">{t}</a>' for key,t in [('p0','Portada'),('p1','Introducción'),('mdp','MDP'),('p2','Métodos'),('p3','Diseño'),('p4','Resultados'),('p6','Discusión'),('conclusiones','Conclusiones'),('ia','IA'),('p7','Referencias'),('p8','Código'),('p9','Vídeos')])
doc=f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Aprendizaje por refuerzo en CartPole</title><style>{text(M/'estilo.css')}</style><body><nav>{menu}</nav>{''.join(pages)}{library()}
<script>document.addEventListener('play',e=>document.querySelectorAll('video').forEach(v=>{{if(v!==e.target)v.pause()}}),true);
document.querySelectorAll('a[href^="#code-"]').forEach(a=>a.addEventListener('click',()=>{{document.querySelector(a.hash).open=true}}))
</script></body></html>"""
panel=text('docs/demo/cartpole.html').replace('<style>','<style>body{margin:0;color:#112f43;font:15px Segoe UI,sans-serif} #pole{--ink:#1F4E79!important} #pole .track div{cursor:pointer}')
extra='<details class="screen" id="laboratorio"><summary>Explorar las 20 etapas del aprendizaje, paso a paso</summary><iframe title="Reproducción de las 20 evaluaciones de DQN" sandbox="allow-scripts" srcdoc="'+html.escape(panel,quote=True)+'"></iframe></details>'
doc=doc.replace('<h3 id="momento">',extra+'<h3 id="momento">')
seedtable='<details class="screen"><summary>Ver las cinco semillas de cada método</summary><div class="scroll"><table><tr><th>Media de 100 episodios</th>'+''.join(f'<th>Semilla {i}</th>' for i in protocol['main'])+'</tr>'
for method,title in [('dqn','DQN'),('double','Double DQN'),('dueling','Dueling DQN'),('sb3','DQN de SB3')]:
    scores=[stats.mean(data(f'{method}_{i}')['final']) for i in protocol['main']]
    seedtable+='<tr><td>'+title+'</td>'+''.join(f'<td>{fmt(s,2)}</td>' for s in scores)+'</tr>'
seedtable+='</table></div></details>'
doc=doc.replace('<h3>Duración de los episodios y tasa de éxito</h3>',seedtable+'<h3>Duración de los episodios y tasa de éxito</h3>')
target=M/'CartPole.html'
import tempfile
temporary=tempfile.TemporaryDirectory()
staged=Path(temporary.name)/target.name
staged.write_text(doc,encoding='utf-8')
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    tab=browser.new_page(viewport={'width':1050,'height':920})
    tab.goto(staged.resolve().as_uri())
    tab.wait_for_function('Array.from(document.querySelectorAll("video")).every(v=>v.readyState>=1)',timeout=10000)
    print('Duraciones',tab.locator('video').evaluate_all('vs=>vs.map(v=>v.duration)'))
    for i in range(4):
        v=tab.locator('video').nth(i)
        v.evaluate('async v=>{v.muted=true;await v.play()}')
        tab.wait_for_function('(i)=>document.querySelectorAll("video")[i].currentTime>0.08',arg=i)
        v.evaluate('v=>v.pause()')
    tab.locator('#laboratorio summary').click()
    player=tab.frame_locator('iframe')
    player.locator('#stage').fill('19')
    assert '500 de 500' in player.locator('#detail').inner_text()
    player.locator('#next').click()
    assert 'Paso 1 / 500' in player.locator('#counter').inner_text()
    tab.locator('#p8 a').first.click()
    tab.wait_for_selector('#code-agent[open]')
    assert tab.locator('.library details[open] pre').count()>0
    tab.set_viewport_size({'width':390,'height':844})
    print('Móvil',tab.evaluate('document.documentElement.scrollWidth'))
    tab.set_viewport_size({'width':1050,'height':920})
    tab.evaluate("""() => {document.querySelectorAll('details').forEach(d=>d.open=false);document.querySelectorAll('a[href^="#code-"]').forEach(a=>a.removeAttribute('href'))}""")
    tab.emulate_media(media='print')
    gaps=tab.locator('.page').evaluate_all("""ps=>ps.map(p=>Math.floor(p.querySelector('footer').getBoundingClientRect().top-p.querySelector('main').getBoundingClientRect().bottom))""")
    print('Espacio hasta el pie',gaps)
    raw=tab.pdf(print_background=True,prefer_css_page_size=True,tagged=True,outline=True)
    browser.close()
d=pdf.open(stream=raw,filetype='pdf')
print('Páginas',len(d))
d.set_metadata({'author':autor,'title':'Aprendizaje por refuerzo en CartPole-v1','subject':'Introducción a la Inteligencia Artificial. UMH, 2026/27'})
for tag in ['azar','inicio','cambio','final']:
    f=M/(tag+'.mp4')
    d.embfile_add(f.name,f.read_bytes(),filename=f.name,desc='CartPole · '+tag)
d.embfile_add(target.name,staged.read_bytes(),filename=target.name,desc='Informe interactivo con vídeos y código')
d.set_toc([[1,title,num] for num,title in [
    (1,'Portada'),(2,'1. Introducción'),(2,'2. Entorno y formulación como MDP'),
    (3,'3. Métodos'),(4,'4. Diseño experimental'),(5,'5. Resultados'),
    (6,'5.3. Comparación de las políticas finales'),(7,'6. Discusión y limitaciones'),
    (7,'7. Conclusiones'),(7,'8. Declaración de uso de IA'),(8,'9. Referencias'),
    (9,'Anexo A. Implementación del agente'),(10,'Anexo B. Evolución del aprendizaje')]])
preview=Image.new('RGB',(5*250,2*355),'#dddddd')
for i,p in enumerate(d):
    pix=p.get_pixmap(matrix=pdf.Matrix(.41,.41))
    preview.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),(250*(i%5),355*(i//5)))
if '--revision' in sys.argv:preview.save(M/'revision.png')
if min(gaps)<8 or len(d)!=10:sys.exit('Revisar el ajuste antes de exportar.')
target.write_bytes(staged.read_bytes())
temporary.cleanup()
out=M/'CartPole.pdf'
out.write_bytes(d.tobytes(garbage=4, deflate=True))
d.close()
with pdf.open(out) as check:
    assert check.page_count==10 and check.embfile_count()==5
    for entry in check.embfile_names(): assert check.embfile_get(entry)==(M/entry).read_bytes()
    if repo:
        assert any(link.get('uri','').rstrip('/')==repo.rstrip('/') for link in check[0].get_links())
    print(check.embfile_names(),out.stat().st_size)
