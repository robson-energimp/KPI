"""Compõe o vídeo final: rosto + animação + legendas + efeitos sonoros.
Uso: python3 compose.py <build_dir> <ig|yt> <saida.mp4>
  ig = Instagram/Reels 1080x1920 · yt = YouTube 1920x1080
"""
import json, subprocess, sys
from PIL import Image, ImageDraw

B, FMT, OUT = sys.argv[1:4]
plan = json.load(open(f'{B}/plan.json'))
segs = plan['segments']
total = plan['total']
FADE = 0.18

# trechos contínuos de animação
runs = []
for s in segs:
    if s['kind'] == 'G':
        if runs and abs(runs[-1][1] - s['start']) < 1e-3:
            runs[-1][1] = s['end']
        else:
            runs.append([s['start'], s['end']])

def alpha_expr(T):
    terms = []
    for a, b in runs:
        inn = f'min(1,max(0,({T}-{a})/{FADE}))'
        out = '1' if b >= total - 0.01 else f'min(1,max(0,({b}-{T})/{FADE}))'
        terms.append(f'{inn}*{out}')
    return '(' + '+'.join(terms) + ')'

def between_any(T, kind):
    return '+'.join(f'between({T},{s["start"]},{s["end"]})' for s in segs if s['kind'] == kind)

# zoom do rosto: alterna "aproximação lenta" e "corte fechado" a cada trecho de rosto
zterms = []
for k, s in enumerate([s for s in segs if s['kind'] == 'F']):
    z0, z1 = ((1.00, 1.06) if k % 2 == 0 else (1.14, 1.18))
    d = s['end'] - s['start']
    zterms.append(f'between(t,{s["start"]},{s["end"]})*({z0}+{z1 - z0}*(t-{s["start"]})/{d:.3f})')
inside_f = between_any('t', 'F')
Z = f'(({"+".join(zterms)})+(1-({inside_f})))'

# máscara circular e anel da bolha do rosto
BUB = 210
m = Image.new('L', (BUB * 4, BUB * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, BUB * 4 - 1, BUB * 4 - 1), fill=255)
m.resize((BUB, BUB), Image.LANCZOS).save(f'{B}/mask.png')
r = Image.new('RGBA', ((BUB + 16) * 4,) * 2, (0, 0, 0, 0))
ImageDraw.Draw(r).ellipse((0, 0, (BUB + 16) * 4 - 1, (BUB + 16) * 4 - 1), outline=(224, 122, 85, 255), width=7 * 4)
r.resize((BUB + 16, BUB + 16), Image.LANCZOS).save(f'{B}/ring.png')

A_geq = alpha_expr('T')
A_t = alpha_expr('t')

if FMT == 'ig':
    W, H = 1080, 1920
    fc = (
        # rosto em tela cheia com zoom
        f"[0:v]split=2[f0][fb];"
        f"[f0]scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame,"
        f"crop=1080:1920:'(iw-1080)/2':'(ih-1920)*0.7',setsar=1,format=yuv420p[face];"
        # máscara de transição da animação
        f"color=black:s=2x2:r=30:d={total},format=gray,geq=lum='255*{A_geq}',scale=1080:1920,setsar=1[am];"
        f"[1:v]setsar=1,format=yuva420p[g0];[g0][am]alphamerge[g];"
        f"[face][g]overlay=0:0:format=auto[c1];"
        # bolha do rosto (só durante a animação)
        f"[fb]crop=560:560:100:400,scale={BUB}:{BUB},format=yuva420p[bb];[bb][2:v]alphamerge[bub];"
        f"[c1][bub]overlay={W - 40 - BUB}:48:enable='gt({A_t},0.5)'[c2];"
        f"[c2][3:v]overlay={W - 40 - BUB - 8}:40:enable='gt({A_t},0.5)'[c3];"
        f"[c3]ass={B}/legendas_ig.ass[v];"
    )
else:
    W, H = 1920, 1080
    PW = 608  # painel vertical 9:16 dentro do 16:9
    fc = (
        f"[0:v]split=2[f0][f1];"
        # fundo: o próprio rosto desfocado e escurecido
        f"[f1]scale=480:-2,crop=480:270,boxblur=12:2,eq=brightness=-0.18:saturation=0.7,scale=1920:1080,setsar=1[bg];"
        f"[f0]scale=w='trunc({PW}*{Z}/2)*2':h='trunc(1080*{Z}/2)*2':eval=frame,"
        f"crop={PW}:1080:'(iw-{PW})/2':'(ih-1080)*0.35',setsar=1[face];"
        f"color=black:s=2x2:r=30:d={total},format=gray,geq=lum='255*{A_geq}',scale={PW}:1080,setsar=1[am];"
        f"[1:v]scale={PW}:1080,setsar=1,format=yuva420p[g0];[g0][am]alphamerge[g];"
        # o rosto desliza para a esquerda quando a animação entra
        f"[bg][face]overlay=x='{(W - PW) // 2}-{(W - PW) // 2 - 300}*{A_t}':y=0[c1];"
        f"[c1][g]overlay=x='{W - 300 - PW}+120*(1-{A_t})':y=0[c3];"
        f"[c3]ass={B}/legendas_yt.ass[v];"
    )
fc += "[0:a][4:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]"
open(f'{B}/compose_{FMT}.filter', 'w').write(fc)
cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{B}/face.mov', '-i', f'{B}/graphics.mp4',
       '-loop', '1', '-i', f'{B}/mask.png', '-loop', '1', '-i', f'{B}/ring.png', '-i', f'{B}/sfx.wav',
       '-filter_complex_script', f'{B}/compose_{FMT}.filter', '-map', '[v]', '-map', '[a]',
       '-t', str(total), '-r', '30', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19', '-preset', 'medium',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-threads', '3', OUT]
subprocess.run(cmd, check=True)
print('ok', OUT)
