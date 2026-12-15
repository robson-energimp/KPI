"""Monta o plano de edição: cortes de silêncio, mapa de tempo, legendas ASS e trilha de efeitos.

Uso: python3 plan.py <video_original> <words.json> <saida_dir>
"""
import json, re, subprocess, sys, unicodedata, difflib, wave
import numpy as np

SRC, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
SPEED = 1.05
FPS = 30
PAD = 0.07          # respiro mantido antes/depois da fala
MIN_CUT = 0.12      # só corta silêncio que sobra maior que isso

# ---------- 1. silêncios -> trechos mantidos ----------
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC]))
log = subprocess.run(['ffmpeg', '-hide_banner', '-i', SRC, '-af', 'silencedetect=noise=-32dB:d=0.25', '-f', 'null', '-'],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
words = json.load(open(WORDS))
first_word, last_word = words[0]['start'], words[-1]['end']
cuts = [(0.0, max(0.0, first_word - 0.15))]
for s, e in zip(starts, ends):
    a, b = s + PAD, e - PAD
    if b - a > MIN_CUT:
        cuts.append((a, b))
cuts.append((min(dur, last_word + 0.55), dur))
cuts.sort()
keeps, t = [], 0.0
for a, b in cuts:
    if a > t + 0.05:
        keeps.append((round(t, 3), round(a, 3)))
    t = max(t, b)
if dur > t + 0.05:
    keeps.append((round(t, 3), round(dur, 3)))

def o2e(x):
    """tempo original -> tempo no vídeo final (sem silêncios e acelerado)"""
    acc = 0.0
    for a, b in keeps:
        if x >= b:
            acc += b - a
        else:
            acc += max(0.0, x - a)
            break
    return acc / SPEED

total = o2e(dur)

# ---------- 2. segmentos (rosto x animação) em tempo original ----------
# G = animação em tela cheia (com bolha do rosto); F = rosto em tela cheia
END = dur
segs = [
    ('F', 0.0, 4.6, None),
    ('G', 4.6, 7.8, [(4.6, 0.3), (7.8, 5.6)]),
    ('F', 7.8, 11.0, None),
    ('G', 11.0, 13.55, [(11.0, 6.3), (13.55, 10.6)]),
    ('F', 13.55, 15.3, None),
    ('G', 15.3, 38.75, [(15.3, 11.6), (17.6, 12.2), (22.2, 14.4), (27.7, 16.6), (31.6, 18.8), (38.75, 21.6)]),
    ('G', 38.75, 55.95, [(38.75, 22.5), (39.6, 23.0), (41.0, 24.6), (44.6, 26.2), (48.0, 27.8), (50.5, 29.4), (53.6, 31.0), (55.95, 33.6)]),
    ('F', 55.95, 58.6, None),
    ('G', 58.6, 66.2, [(58.6, 34.3), (61.1, 36.0), (63.6, 39.6), (64.4, 40.4), (66.2, 41.6)]),
    ('F', 66.2, 70.3, None),
    ('G', 70.3, 83.3, [(70.3, 43.7), (70.6, 44.0), (83.3, 46.9)]),
    ('F', 83.3, 91.45, None),
    ('G', 91.45, 108.1, [(91.45, 50.0), (101.4, 53.0), (108.1, 55.9)]),
    ('F', 108.1, 112.45, None),
    ('G', 112.45, 118.2, [(112.45, 59.0), (118.2, 61.6)]),
    ('G', 118.2, 139.55, [(118.2, 62.2), (120.4, 63.8), (123.5, 66.4), (127.8, 67.0), (129.3, 67.8), (134.0, 68.6), (137.6, 69.4), (139.55, 70.6)]),
    ('G', 139.55, 149.45, [(139.55, 71.3), (141.5, 72.2), (149.45, 79.8)]),
    ('F', 149.45, 154.4, None),
    ('G', 154.4, END, [(154.4, 80.1), (155.3, 81.8), (156.5, 84.9), (157.9, 85.9), (END, 86.8)]),
]
plan_segs = []
for kind, a, b, keys in segs:
    seg = {'kind': kind, 'start': round(o2e(a), 3), 'end': round(o2e(b), 3)}
    if keys:
        seg['keys'] = [[round(o2e(x), 3), y] for x, y in keys]
    plan_segs.append(seg)
plan_segs[0]['start'] = 0.0
plan_segs[-1]['end'] = round(total, 3)

# ---------- 3. legendas alinhadas com a fala ----------
TEXT = """Conta num banco, cartão no outro, investimento num terceiro… E no fim do mês você nem sabe o quanto tem de verdade.
Então eu coloquei o Claude pra juntar tudo. Sozinho. Todo dia.
Primeira coisa que eu fui ver: isso já existe pronto no Claude? Conector oficial de Open Finance aqui do Brasil… ainda não existe. Existem conectores de finanças de terceiros, focados lá fora. Só que a comunidade já criou servidores MCP pra Pluggy, e o Claude Code tem tarefas agendadas na nuvem. Então juntei as duas coisas pra montar o meu próprio.
Funciona assim: você autoriza seus bancos pelo Open Finance, que é regulado pelo Banco Central. A Pluggy junta todos numa API só. O MCP é a tomada que liga isso ao Claude. E o Claude soma, categoriza e monta o seu próprio dashboard.
E aqui tá o pulo do gato: uma tarefa agendada. Todo dia às sete da manhã ele sincroniza e atualiza tudo. Eu não aperto nada.
Agora a parte que importa: segurança. Número um: o acesso é por consentimento do Open Finance. Você autoriza no app do banco e revoga quando quiser. A senha do banco não passa pelo Claude. Número dois: só leitura. Ele consulta o saldo e extrato. Nada de Pix, nada de transferência. Número três: as chaves da Pluggy ficam guardadas como segredo do ambiente. Nunca no chat, nunca no GitHub. Número quatro: rede fechada. O ambiente só conversa com o que você liberar. Cinco: o dashboard nasce privado. Compartilhar é escolha sua. E seis: MCP da comunidade? Lê o código antes e trava a versão.
E dá pra rodar de dois jeitos. Na nuvem, roda mesmo com o PC desligado. No Windows, pelo Claude Desktop, ele acessa seus arquivos, mas o computador precisa estar ligado. Lá, guarda as chaves no cofre de credenciais do Windows e deixa o BitLocker ativo.
O resultado é esse: patrimônio consolidado, cada conta, gastos do mês. Tudo numa tela, todo dia de manhã.
Suas finanças num lugar só, sem precisar abrir cinco apps. Se curtiu a ideia, salva pra montar o seu."""

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    w = re.sub(r'[^a-z0-9]', '', w)
    return {'pra': 'para', 'ta': 'esta'}.get(w, w)

script = TEXT.split()
sn = [norm(w) for w in script]
vn = [norm(w['word']) for w in words]
times = [None] * len(script)
sm = difflib.SequenceMatcher(None, sn, vn, autojunk=False)
for blk in sm.get_matching_blocks():
    for k in range(blk.size):
        vw = words[blk.b + k]
        times[blk.a + k] = (vw['start'], vw['end'])
# interpola palavras não reconhecidas entre vizinhas reconhecidas
known = [i for i, t in enumerate(times) if t]
for i in range(len(script)):
    if times[i]:
        continue
    prev = max([k for k in known if k < i], default=None)
    nxt = min([k for k in known if k > i], default=None)
    t0 = times[prev][1] if prev is not None else words[0]['start']
    t1 = times[nxt][0] if nxt is not None else words[-1]['end']
    lo = prev if prev is not None else -1
    hi = nxt if nxt is not None else len(script)
    n = hi - lo - 1
    pos = i - lo
    s = t0 + (t1 - t0) * (pos - 1) / n
    e = t0 + (t1 - t0) * pos / n
    times[i] = (s, e)
matched = len(known)

# agrupa em blocos curtos (máx. 3 palavras / 18 letras, quebra na pontuação)
chunks, cur = [], []
for i, w in enumerate(script):
    cur.append(i)
    txt = ' '.join(script[j] for j in cur)
    if len(cur) >= 3 or len(txt) >= 16 or re.search(r'[.,:?!…]$', w):
        chunks.append(cur); cur = []
if cur:
    chunks.append(cur)

def ass_time(x):
    x = max(0.0, x)
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f'{h}:{m:02d}:{s:05.2f}'

def esc(s):
    return s.replace('{', '(').replace('}', ')')

def build_ass(W, H, fs, marginv, sticker_y, sticker_fs):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,{fs*0.11:.1f},{fs*0.06:.1f},2,60,60,{marginv},1
Style: Tag,Inter ExtraBold,{sticker_fs},&H00101A1A,&H00FFFFFF,&H00557AE0,&H00000000,0,0,0,0,100,100,1,0,3,{sticker_fs*0.32:.1f},0,8,60,60,{sticker_y},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for ci, ch in enumerate(chunks):
        c_start = o2e(times[ch[0]][0])
        nxt = o2e(times[chunks[ci + 1][0]][0]) if ci + 1 < len(chunks) else o2e(times[ch[-1]][1]) + 0.8
        c_end = min(nxt, o2e(times[ch[-1]][1]) + 0.7)
        for k, wi in enumerate(ch):
            ws = o2e(times[wi][0]) if k else c_start
            we = o2e(times[ch[k + 1]][0]) if k + 1 < len(ch) else c_end
            if we <= ws:
                continue
            parts = []
            for j in ch:
                w = re.sub(r'[,.;:]$', '', esc(script[j])).upper()
                parts.append('{\\c&H4EC1F2&}' + w + '{\\c&HFFFFFF&}' if j == wi else w)
            pop = '{\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)}' if k == 0 else ''
            ev.append(f'Dialogue: 1,{ass_time(ws)},{ass_time(we)},Cap,,0,0,0,,{pop}' + ' '.join(parts))
    return head, ev

# figurinhas (só nos trechos de rosto): tempo original, texto
STICKERS = [(1.2, 'CONTA'), (2.0, 'CARTÃO'), (2.9, 'INVESTIMENTO'), (9.0, 'O CLAUDE JUNTA TUDO'),
            (13.7, 'JÁ EXISTE PRONTO?'), (56.9, 'O PULO DO GATO'), (67.6, 'SEGURANÇA'),
            (84.0, 'SÓ LEITURA'), (87.8, 'SEM PIX · SEM TRANSFERÊNCIA'), (109.3, 'DASHBOARD PRIVADO'),
            (149.8, 'TUDO NUM LUGAR SÓ')]

def stickers(seg_list):
    ev = []
    for i, (t, txt) in enumerate(STICKERS):
        s = o2e(t)
        seg = next(sg for sg in seg_list if sg['start'] <= s < sg['end'])
        nxt = [o2e(x[0]) for x in STICKERS[i + 1:]]
        e = min([seg['end']] + [n for n in nxt if n < seg['end']])
        rot = (-4, 3, -2, 4)[i % 4]
        anim = f'{{\\frz{rot}\\fscx0\\fscy0\\t(0,140,\\fscx115\\fscy115)\\t(140,240,\\fscx100\\fscy100)\\fad(0,120)}}'
        ev.append(f'Dialogue: 2,{ass_time(s)},{ass_time(e)},Tag,,0,0,0,,{anim}{txt}')
    return ev

for name, W, H, fs, mv, sy, sfs in [('ig', 1080, 1920, 76, 360, 250, 64), ('yt', 1920, 1080, 58, 70, 70, 50)]:
    head, ev = build_ass(W, H, fs, mv, sy, sfs)
    ev += stickers(plan_segs)
    open(f'{OUT}/legendas_{name}.ass', 'w').write(head + '\n'.join(ev) + '\n')

# ---------- 4. efeitos sonoros (whoosh nas transições, pop nas figurinhas) ----------
SR = 48000
n = int((total + 1) * SR)
sfx = np.zeros(n, dtype=np.float32)
rng = np.random.default_rng(7)

def whoosh(at, vol=0.16, d=0.42):
    L = int(d * SR)
    noise = rng.standard_normal(L).astype(np.float32)
    # varredura simples: filtro passa-baixa móvel
    out = np.zeros(L, dtype=np.float32); y = 0.0
    for i in range(L):
        a = 0.02 + 0.5 * (i / L)
        y += a * (noise[i] - y); out[i] = y
    env = np.sin(np.linspace(0, np.pi, L)) ** 2
    i0 = int((at - d * 0.6) * SR)
    if i0 < 0:
        return
    sfx[i0:i0 + L] += out * env * vol * 3

def pop(at, vol=0.22):
    L = int(0.09 * SR); t = np.arange(L) / SR
    f = 1400 - 6000 * t
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)
    i0 = int(at * SR)
    sfx[i0:i0 + L] += (s * vol).astype(np.float32)

for a, b in zip(plan_segs, plan_segs[1:]):
    if a['kind'] != b['kind'] or (a['kind'] == 'G'):
        whoosh(b['start'])
for t, _ in STICKERS:
    pop(o2e(t))
sfx = np.clip(sfx, -0.9, 0.9)
with wave.open(f'{OUT}/sfx.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((sfx * 32767).astype(np.int16).tobytes())

json.dump({'speed': SPEED, 'fps': FPS, 'keeps': keeps, 'total': round(total, 3), 'segments': plan_segs},
          open(f'{OUT}/plan.json', 'w'), indent=1)
print(f'trechos mantidos: {len(keeps)}  duração original: {dur:.1f}s  final: {total:.1f}s  palavras alinhadas: {matched}/{len(script)}')
