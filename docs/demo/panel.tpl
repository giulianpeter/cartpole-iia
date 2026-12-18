<!doctype html><html lang="es"><meta charset="utf-8">
<style>
#pole{font-family:var(--font-sans,system-ui);color:var(--foreground,CanvasText);font-variant-numeric:tabular-nums;display:grid;gap:12px;--ink:var(--chart-1, #168f94);--soft:var(--muted-foreground,GrayText)}
#pole .viz-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;justify-content:space-between}
#pole input{width:100%;margin:0;accent-color:var(--ink)}
#pole button,#pole select{font:inherit;color:inherit;background:var(--secondary,ButtonFace);padding:7px 10px;border:1px solid var(--border,ButtonBorder);border-radius:8px}
#pole .text-small{color:var(--soft);font-size:.87em}
#pole svg{width:100%;height:174px}
#pole .track{display:flex;align-items:end;gap:3px;height:78px}
#pole .track div{flex:1;background:var(--ink);opacity:.32;border-radius:3px 3px 0 0}
#pole .track .active{opacity:1}
</style>
<div id="pole">
<div class="viz-row"><strong>CartPole · DQN · Semilla 0</strong><select class="form-select" aria-label="Agente" id="policy"><option value="frames">DQN en entrenamiento</option><option value="random">Aleatorio</option><option value="rule">Regla simple</option></select></div>
<section id="history">
<div class="viz-row"><span id="when"></span><span id="score"></span></div>
<div class="track" role="img" aria-label="Puntuación media sobre 500 en diez episodios por evaluación"></div>
<input class="form-range" id="stage" aria-label="Evaluación de entrenamiento" type="range" min="0" max="19" value="0">
<div class="viz-row text-small"><span>2.500 pasos</span><span>50.000 pasos</span></div>
</section>
<svg viewBox="0 0 600 180" role="img" aria-label="Posición del carro y ángulo del palo en el simulador">
<path d="M12 155H588 M12 148V162 M588 148V162" fill="none" stroke="currentColor" opacity=".5" stroke-width="2"/>
<g id="cart"><circle cx="-16" cy="148" r="7" fill="currentColor"/><circle cx="16" cy="148" r="7" fill="currentColor"/>
<rect x="-28" y="119" width="56" height="25" rx="5" fill="var(--ink)"/>
<line id="stick" x1="0" y1="130" x2="0" y2="10" stroke="currentColor" stroke-width="8" stroke-linecap="round"/>
<circle cy="130" r="5" fill="var(--ink)"/></g></svg>
<div class="viz-row"><span id="action"></span><span id="angle"></span><span id="counter"></span></div>
<input class="form-range" id="time" type="range" min="0" value="0" aria-label="Paso del episodio">
<div class="viz-row"><button type="button" class="btn btn-primary" id="play">▶ Reproducir</button><button type="button" class="btn" id="next">Paso a paso</button><select class="form-select" id="speed" aria-label="Velocidad"><option value="0.25">× 0,25</option><option value="1" selected>× 1</option><option value="4">× 4</option></select></div>
<div class="text-small" id="detail" aria-live="polite"></div>
</div>
<script>
(()=>{
const data=DATA_HERE, root=document.getElementById('pole'), q=id=>root.querySelector('#'+id);
const stage=q('stage'), time=q('time'), policy=q('policy'), play=q('play');
let frames, timer, start, offset;
const bars=data.curve.map((v,i)=>{
 const bar=document.createElement('div');bar.style.height=v/5+'%';
 bar.title=(i+1)*2500+' pasos · '+v+' puntos';
 bar.onclick=()=>{stage.value=i;load()};root.querySelector('.track').append(bar);return bar
});
function draw(){
 const [x,a,u]=frames[+time.value], deg=a*180/Math.PI;
 q('cart').setAttribute('transform','translate('+(300+120*x)+' 0)');
 q('stick').setAttribute('transform','rotate('+deg+' 0 130)');
 q('action').textContent=u===-1?(+time.value===500?'Objetivo logrado':'Fin del episodio'):u?'Empuja →':'← Empuja';
 q('angle').textContent='Ángulo '+deg.toFixed(2).replace('.',',')+'°';
 q('counter').textContent='Paso '+time.value+' / '+time.max;
}
function stop(){cancelAnimationFrame(timer);timer=0;play.textContent='▶ Reproducir'}
function load(){
 stop();const i=+stage.value, dqn=policy.value==='frames';
 q('history').hidden=!dqn;
 frames=dqn?data.frames[i]:data[policy.value];
 bars.forEach((b,j)=>b.classList.toggle('active',i===j));
 q('when').textContent=((i+1)*2500).toLocaleString('de-DE')+' pasos de entrenamiento';
 q('score').textContent='Media de 10 episodios · '+String(data.curve[i]).replace('.',',')+' / 500';
 time.max=frames.length-1;time.value=0;
 q('detail').textContent='Mismo inicio · Semilla 20000 · '+time.max+' de 500 pasos en este episodio';
 draw()
}
function tick(){
 time.value=Math.min(+time.max,offset+Math.floor((performance.now()-start)*Number(q('speed').value)/20));draw();
 if(+time.value>=+time.max)stop();else timer=requestAnimationFrame(tick)
}
play.onclick=()=>{if(timer)return stop();if(time.value===time.max)time.value=0;
 offset=+time.value;start=performance.now();play.textContent='Ⅱ Pausar';tick()};
q('next').onclick=()=>{stop();time.value=(+time.value+1)%frames.length;draw()};
q('speed').onchange=()=>{start=performance.now();offset=+time.value};
time.oninput=()=>{stop();draw()};stage.oninput=policy.onchange=load;load()
})();
</script>
</html>
