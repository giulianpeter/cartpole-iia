from pathlib import Path
import math,json
from cartpole_rl.config import read
c, protocol = read("selected"), read("protocol")
indices = [step // c["eval_freq"] - 1 for step in protocol["clips"]]
labels = [f"{step:,} pasos".replace(",", ".") for step in protocol["clips"]]
import imageio_ffmpeg as ff
from PIL import Image, ImageDraw, ImageFont
data=json.loads(Path('docs/demo/data.json').read_text())
out=Path('memoria')
fonts={(n,b):ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if b else '')+'.ttf',n) for n in (20,24,30,40) for b in (0,1)}
ink='#102f43';teal='#007c74';red='#bb492d'
for tag,seq,title,note in [
 ('azar',data['random'],'Al azar','Con acciones al azar, el palo supera los 12° cuando el carro aún está cerca del centro.'),
 ('inicio',data['frames'][indices[0]],labels[0],'El palo sigue casi vertical, pero el carro puede salirse de la pista.'),
 ('cambio',data['frames'][indices[1]],labels[1],f"La media fue de {data['curve'][indices[1]]:g} en el control. Con este inicio, el carro sale por la izquierda." ),
 ('final',data['frames'][indices[2]],labels[2],'Los pequeños ajustes mantienen el equilibrio durante los 500 pasos.')]:
    n=len(seq)-1
    print(tag,n,seq[-1])
    reason='Límite de tiempo' if n==500 else ('Fuera de la pista' if abs(seq[-1][0])>2.4 else 'Caída del palo')
    fps=25
    speed=0.1 if n<30 else 0.5 if n<200 else 1
    writer=ff.write_frames(str(out/(tag+'.mp4')),(960,480),fps=fps,codec='libx264',quality=8,macro_block_size=1,output_params=['-movflags','+faststart'])
    writer.send(None)
    for k in range(round(n/(2*speed))+65):
        j=min(n,max(0,int((k-15)*2*speed)))
        x,a,u=seq[j]
        im=Image.new('RGB',(960,480),'#f2f7f6');d=ImageDraw.Draw(im)
        def txt(x,y,t,z=24,b=0,c=ink,anchor='lm'):d.text((x,y),t,font=fonts[z,b],fill=c,anchor=anchor)
        txt(32,38,title,30,1);txt(928,38,f'{j} / 500 puntos',30,1,teal,'rm')
        d.line((32,70,928,70),'#cfdfdf',6)
        d.line((32,70,32+896*j/500,70),teal,6)
        d.line((60,304,900,304),ink,3)
        for t in (60,900):d.line((t,284,t,314),red,5)
        cx=480+175*x
        for dx in [-19,19]:d.ellipse((cx+dx-9,285,cx+dx+9,303),ink)
        d.rounded_rectangle((cx-38,256,cx+38,288),6,teal)
        d.line((cx,269,cx+173*math.sin(a),269-173*math.cos(a)),ink,11)
        d.ellipse((cx-6,263,cx+6,275),'white')
        txt(32,344,f'x = {x:+.2f} m'.replace('.',','),24,1);txt(320,344,f'Ángulo {math.degrees(a):+.1f}°'.replace('.',','),24,1)
        txt(928,344,reason if j==n else ('Empuje a la derecha' if u else 'Empuje a la izquierda'),24,1,red if j==n else teal,'rm')
        d.rectangle((0,380,960,480),ink)
        txt(32,411,note,20,0,'white')
        txt(32,450,f'Inicio {c["final_seed"]}    /    Velocidad ×{speed:g}    /    '+('Política aleatoria' if tag=='azar' else f"DQN · semilla {protocol['demo_seed']}"),20,1,'#84dfcd')
        if k==15+int(n/(2*speed)): im.save(out/(tag+'.png'))
        writer.send(im.tobytes())
    writer.close()
