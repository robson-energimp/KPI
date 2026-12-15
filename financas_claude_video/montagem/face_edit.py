"""Corta os silêncios do vídeo do rosto, acelera 1.05x e trata o áudio.
Uso: python3 face_edit.py <video_original> <plan.json> <saida.mp4>
"""
import json, subprocess, sys

SRC, PLAN, OUT = sys.argv[1:4]
p = json.load(open(PLAN))
sp = p['speed']
expr = '+'.join(f'between(t,{a},{b})' for a, b in p['keeps'])
# select/aselect processam em fluxo (sem guardar o vídeo inteiro na memória)
fc = (f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[vc];"
      f"[0:a]aselect='{expr}',asetpts=N/SR/TB[ac];")
fc += f'[vc]fps=30,setpts=PTS/{sp}[v];'
# voz: corta graves de ruído, compressão leve, normaliza para -14 LUFS (padrão de redes sociais)
fc += (f'[ac]atempo={sp},highpass=f=80,afftdn=nr=8:nf=-45,'
       'acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2,'
       'loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]')
script = OUT + '.filter'
open(script, 'w').write(fc)
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', SRC, '-filter_complex_script', script,
                '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast',
                '-c:a', 'pcm_s16le', OUT.replace('.mp4', '.mov')], check=True)
print('ok', OUT.replace('.mp4', '.mov'))
