#!/usr/bin/env python3
"""Gera os SVGs do perfil no estilo "contribution squares" e o README.md.

Uso:
    python scripts/generate.py

Com GITHUB_TOKEN no ambiente, busca dados reais na API GraphQL.
Sem token, gera dados de demonstração para testar o visual localmente.
"""
import datetime as dt
import hashlib
import json
import os
import random
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

# ============================================================
# CONFIG — troque aqui
# ============================================================
USERNAME = "DevCordeirocf"  # no Actions é sobrescrito pelo dono do repositório
NAME = "LUIS"  # letras de bloco (A-Z, 0-9, espaço, - . ! _)
TAGLINE = "Desenvolvedor de software · Análise e Desenvolvimento de Sistemas"
CITY = "Açailândia, MA"
PRIMARY = "#e5484d"
PHOTO = "assets/photo.jpg"

# Linhas do "git log", da mais recente para a mais antiga: (ref ou None, mensagem)
ABOUT = [
    ("HEAD -> main", "estagiário em TI, mirando a efetivação em 2027"),
    (None, "finalizando Análise e Desenvolvimento de Sistemas na Facimp"),
    ("tag: freelance", "sistema web para uma corretora de imóveis, com uma sócia"),
    (None, "abriu MEI e começou a atender clientes como PJ"),
    (None, "primeiro deploy em produção"),
    ("tag: v0.1", "git init — começou a programar"),
]

STACK = [
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "HTML", "CSS",
    "SQL", "PostgreSQL", "Git", "Docker", "Linux", "Figma", "VS Code",
]

PROJECTS = [
    {"name": "Discorja", "desc": "Compartilhe a tela com seu grupo em salas privadas, com vídeo direto entre os participantes.",
     "tags": ["electron", "webrtc", "desktop"], "lang": "TypeScript"},
    {"name": "NestJS_prisma_docker_SQL", "desc": "Cadastro e login com autenticação e hash de senha, em Postgres com Docker Compose.",
     "tags": ["nestjs", "prisma", "postgres"], "lang": "TypeScript"},
    {"name": "task-manager", "desc": "Aplicativo desktop para organizar tarefas, prioridades e categorias.",
     "tags": ["electron", "produtividade"], "lang": "TypeScript"},
    {"name": "Jogo-da-velha-2.0", "desc": "Jogo da velha sem empate: a partir da 6ª jogada, as jogadas mais antigas somem.",
     "tags": ["jogo", "python"], "lang": "Python"},
]

# Pendentes: troque pelo seu endereço real e tire o "#" para o botão aparecer no perfil.
LINKS = [
    # ("LinkedIn", "https://linkedin.com/in/seu-usuario"),
    # ("Site", "https://seusite.com"),
    # ("E-mail", "mailto:voce@email.com"),
]

LANG_EXCLUDE = []  # ex.: ["HTML", "Jupyter Notebook"]
LANG_TOP = 6
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT = 'ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace'
CW = 0.6  # largura média de um caractere monoespaçado, em "em"
W = 900
HALF = 440

THEMES = {
    "dark": {"bg": "#0d1117", "bar": "#161b22", "border": "#30363d", "empty": "#161b22",
             "text": "#e6edf3", "muted": "#7d8590"},
    "light": {"bg": "#ffffff", "bar": "#f6f8fa", "border": "#d0d7de", "empty": "#ebedf0",
              "text": "#1f2328", "muted": "#59636e"},
}

MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000", "-": "00000 00000 00000 11111 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 01100 01100", "!": "00100 00100 00100 00100 00100 00000 00100",
    "_": "00000 00000 00000 00000 00000 00000 11111",
}


# ---------- utilidades ----------

def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def levels(th):
    """5 níveis, igual ao gráfico de contribuições: vazio → cor principal."""
    return [th["empty"]] + [mix(th["empty"], PRIMARY, t) for t in (0.3, 0.55, 0.8, 1.0)]


def tw(s, size):
    return len(s) * size * CW


def e(s):
    return escape(str(s), {'"': "&quot;"})


def fmt_int(v):
    return f"{int(round(v)):,}".replace(",", ".")


def fmt_pct(v):
    return f"{v:.1f}%".replace(".", ",")


def ms(v):
    return f"{int(round(v))}ms"


def sq(x, y, s, fill, cls="", delay=None, extra=""):
    rx = max(1.5, s * 0.2)
    style = f' style="animation-delay:{ms(delay)}"' if delay is not None else ""
    c = f' class="{cls}"' if cls else ""
    return f'<rect{c} x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" rx="{rx:.1f}" fill="{fill}"{style}{extra}/>'


def text(x, y, s, size, fill, weight=None, anchor=None, cls="", delay=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    w = f' font-weight="{weight}"' if weight else ""
    c = f' class="{cls}"' if cls else ""
    st = f' style="animation-delay:{ms(delay)}"' if delay is not None else ""
    return f'<text{c} x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{w}{a}{st}>{e(s)}</text>'


def counter(x, y, value, size, fill, delay=300, dur=900, fmt=fmt_int, weight="700", anchor=None, frames=16):
    """Número que conta de 0 até o valor: um <text> por quadro, cada um visível só na sua janela.
    O último quadro fica visível para sempre (e é o único sem animação)."""
    step = dur / (frames - 1)
    a = f' text-anchor="{anchor}"' if anchor else ""
    out = []
    for i in range(frames):
        t = i / (frames - 1)
        v = value * (1 - (1 - t) ** 3)
        start = delay + i * step
        if i < frames - 1:
            st = f"animation-duration:{ms(step)};animation-delay:{ms(start)}"
            cls = "cf"
        else:
            v = value
            st = f"animation-delay:{ms(start)}"
            cls = "cl"
        out.append(f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
                   f'font-weight="{weight}"{a} style="{st}">{e(fmt(v))}</text>')
    return "".join(out)


CSS = f"""
text{{font-family:{FONT}}}
.pop{{animation:pop .35s cubic-bezier(.2,.8,.3,1.3) both;transform-box:fill-box;transform-origin:center}}
.fade{{animation:fade .45s ease-out both}}
.cf{{opacity:0;animation-name:on;animation-timing-function:linear}}
.cl{{animation:fi 1ms linear both}}
.blink{{animation:blink 1s step-end 3 both}}
@keyframes pop{{from{{opacity:0;transform:scale(.2)}}to{{opacity:1;transform:scale(1)}}}}
@keyframes fade{{from{{opacity:0;transform:translateX(-8px)}}to{{opacity:1;transform:none}}}}
@keyframes on{{from,to{{opacity:1}}}}
@keyframes fi{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes blink{{0%{{opacity:0}}50%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h:.0f}" viewBox="0 0 {w} {h:.0f}" '
            f'role="img" aria-label="{e(label)}"><style>{CSS}</style>{body}</svg>\n')


def card(w, h, th):
    return f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1:.0f}" rx="8" fill="{th["bg"]}" stroke="{th["border"]}"/>'


def card_title(th, title, x=20, y=32):
    L = levels(th)
    return sq(x, y - 11, 12, L[4]) + text(x + 20, y, title, 14, th["text"], "700")


def save(name, content):
    (ASSETS / name).write_text(content, encoding="utf-8")


def plain(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()


# ---------- foto em pixel art ----------

def load_photo(n=28):
    path = ROOT / PHOTO
    if not path.exists():
        print(f"[aviso] {PHOTO} não encontrada — usando avatar gerado.")
        return None
    try:
        from PIL import Image, ImageOps
    except ImportError:
        print("[aviso] Pillow não instalado (pip install pillow) — usando avatar gerado.")
        return None
    im = ImageOps.exif_transpose(Image.open(path)).convert("L")
    im = ImageOps.fit(im, (n, n), Image.LANCZOS)
    im = ImageOps.autocontrast(im, cutoff=2)
    return [[min(4, int(im.getpixel((x, y)) / 256 * 5)) for x in range(n)] for y in range(n)]


def identicon(n=28):
    """Avatar simétrico 7x7 (cada bloco = 4x4 quadradinhos) derivado do username."""
    h = hashlib.md5(USERNAME.encode()).digest()
    blocks = [[0] * 7 for _ in range(7)]
    for y in range(7):
        for x in range(4):
            b = h[(y * 4 + x) % 16]
            v = (b % 4) + 1 if b % 3 else 0
            blocks[y][x] = blocks[y][6 - x] = v
    return [[blocks[y // 4][x // 4] for x in range(n)] for y in range(n)]


# ---------- header ----------

def build_header(th, photo):
    L = levels(th)
    chars = [c if c in GLYPHS else " " for c in plain(NAME)]
    rows = [[] for _ in range(7)]
    for i, c in enumerate(chars):
        g = GLYPHS[c].split()
        for r in range(7):
            rows[r] += [int(b) for b in g[r]] + ([0] if i < len(chars) - 1 else [])
    gw, gh = len(rows[0]) + 2, 9

    ph_n, ph_p = 28, 8
    ph_size = ph_n * ph_p
    area = W - ph_size - 36
    p = min(22.0, area / gw)
    cell = p * 0.78
    rng = random.Random(NAME)
    body = []

    for r in range(gh):
        for c in range(gw):
            x, y = c * p, 8 + r * p
            lit = 0 < r < 8 and 0 < c < gw - 1 and rows[r - 1][c - 1]
            body.append(sq(x, y, cell, L[0]))
            if lit:
                lv = rng.choice([3, 4, 4, 4])
                body.append(sq(x, y, cell, L[lv], "pop", 80 + c * (950 / gw) + r * 12))

    px0 = W - ph_size + (ph_p - ph_p * 0.8) / 2
    pc = ph_p * 0.8
    for y in range(ph_n):
        for x in range(ph_n):
            v = photo[y][x]
            X, Y = px0 + x * ph_p, 8 + y * ph_p
            body.append(sq(X, Y, pc, L[0]))
            if v:
                body.append(sq(X, Y, pc, L[v], "pop", 300 + (x + y) * 25))

    ty = 8 + max(gh * p, ph_size) + 34
    body.append(text(p, ty, TAGLINE, 17, th["text"], "600", cls="fade", delay=1350))
    body.append(sq(p, ty + 16, 10, L[4], "pop", 1550))
    body.append(text(p + 18, ty + 26, f"{CITY}  ·  @{USERNAME}", 14, th["muted"], cls="fade", delay=1600))
    h = max(8 + ph_size + 8, ty + 40)
    return svg(W, h, "".join(body), f"{NAME} — {TAGLINE}")


# ---------- terminal (about / stack) ----------

def terminal(th, title, body, h):
    L = levels(th)
    top = (f'<path d="M8.5 .5h{W - 17}a8 8 0 0 1 8 8v24h-{W - 1}v-24a8 8 0 0 1 8-8z" fill="{th["bar"]}"/>'
           f'<line x1=".5" y1="32.5" x2="{W - .5}" y2="32.5" stroke="{th["border"]}"/>')
    dots = "".join(sq(16 + i * 18, 11, 11, L[4 - i]) for i in range(3))
    t = text(W / 2, 21, title, 12, th["muted"], anchor="middle")
    return svg(W, h, card(W, h, th) + top + dots + t + body, title)


def prompt(th, y, cmd, delay):
    L = levels(th)
    return (f'<text class="fade" x="24" y="{y}" font-size="14" style="animation-delay:{ms(delay)}">'
            f'<tspan fill="{L[4]}" font-weight="700">$</tspan>'
            f'<tspan fill="{th["text"]}"> {e(cmd)}</tspan></text>')


def build_about(th):
    L = levels(th)
    user = plain(NAME).lower().strip() or "user"
    body = [prompt(th, 60, "git log --graph --oneline", 100)]
    y0, step = 92, 30
    for i, (ref, msg) in enumerate(ABOUT):
        y = y0 + i * step
        d = 350 + i * 260
        h7 = hashlib.sha1(msg.encode()).hexdigest()[:7]
        body.append(sq(26, y - 11, 12, L[4], "pop", d))
        if i < len(ABOUT) - 1:
            for k in (1, 2):
                body.append(sq(29, y - 11 + k * step / 3 + 1, 6, L[2], "pop", d + 120 + k * 40))
        parts = f'<tspan fill="{L[4]}" font-weight="700">{h7}</tspan> '
        if ref:
            parts += (f'<tspan fill="{th["muted"]}">(</tspan><tspan fill="{L[3]}" font-weight="700">{e(ref)}</tspan>'
                      f'<tspan fill="{th["muted"]}">)</tspan> ')
        room = int((W - 60) / (14 * CW)) - 9 - (len(ref) + 3 if ref else 0)
        m = msg if len(msg) <= room else msg[:room - 1] + "…"
        parts += f'<tspan fill="{th["text"]}">{e(m)}</tspan>'
        body.append(f'<text class="fade" x="52" y="{y}" font-size="14" style="animation-delay:{ms(d)}">{parts}</text>')
    h = y0 + (len(ABOUT) - 1) * step + 30
    return terminal(th, f"{user}@github: ~/about", "".join(body), h)


def build_stack(th):
    L = levels(th)
    user = plain(NAME).lower().strip() or "user"
    body = [prompt(th, 60, "ls ~/stack", 100),
            text(24, 84, f"total {len(STACK)}", 12, th["muted"], cls="fade", delay=300)]
    x, y, bh, gap = 24, 100, 34, 10
    for i, name in enumerate(STACK):
        bw = 46 + tw(name, 14)
        if x + bw > W - 24:
            x, y = 24, y + bh + gap
        d = 400 + i * (1500 / max(1, len(STACK)))
        lv = [4, 3, 4, 2][i % 4]
        body.append(f'<g class="pop" style="animation-delay:{ms(d)}">'
                    f'<rect x="{x}" y="{y}" width="{bw:.1f}" height="{bh}" rx="6" fill="{th["bar"]}" stroke="{th["border"]}"/>'
                    + sq(x + 13, y + 12, 10, L[lv])
                    + text(x + 32, y + 22, name, 14, th["text"]) + "</g>")
        x += bw + gap
    py = y + bh + 34
    body.append(prompt(th, py, "", 2000))
    body.append(f'<rect class="blink" x="40" y="{py - 13}" width="9" height="16" fill="{L[4]}" style="animation-delay:2000ms"/>')
    return terminal(th, f"{user}@github: ~/stack", "".join(body), py + 22)


# ---------- dados do GitHub ----------

API = "https://api.github.com/graphql"

Q_USER = """query($login:String!){user(login:$login){
 pullRequests{totalCount} issues{totalCount}
 contributionsCollection{contributionYears totalCommitContributions restrictedContributionsCount
  contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""

Q_REPOS = """query($login:String!,$cursor:String){user(login:$login){
 repositories(first:100,after:$cursor,ownerAffiliations:OWNER,isFork:false){
  pageInfo{hasNextPage endCursor}
  nodes{stargazerCount forkCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

Q_YEAR = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
 contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def gql(token, query, **variables):
    req = urllib.request.Request(
        API, data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-squares"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]["user"]


def streaks(days):
    """days: lista ordenada de (date, count). Retorna (atual, início, fim), (maior, início, fim)."""
    best = (0, None, None)
    run, start = 0, None
    for d, c in days:
        if c > 0:
            if run == 0:
                start = d
            run += 1
            if run > best[0]:
                best = (run, start, d)
        else:
            run = 0
    i = len(days) - 1
    if i >= 0 and days[i][1] == 0:  # hoje ainda sem contribuição não quebra a sequência
        i -= 1
    cur, end = 0, days[i][0] if i >= 0 else None
    while i >= 0 and days[i][1] > 0:
        cur += 1
        i -= 1
    cur_start = days[i + 1][0] if cur else None
    return (cur, cur_start, end if cur else None), best


def fetch_real(token, login):
    u = gql(token, Q_USER, login=login)
    cc = u["contributionsCollection"]
    weeks = [[{"date": d["date"], "weekday": d["weekday"], "count": d["contributionCount"],
               "level": LEVEL.get(d["contributionLevel"], 0)} for d in w["contributionDays"]]
             for w in cc["contributionCalendar"]["weeks"]]

    stars = forks = 0
    langs, colors = {}, {}
    cursor = None
    while True:
        repos = gql(token, Q_REPOS, login=login, cursor=cursor)["repositories"]
        for n in repos["nodes"]:
            stars += n["stargazerCount"]
            forks += n["forkCount"]
            for edge in n["languages"]["edges"]:
                name = edge["node"]["name"]
                if name in LANG_EXCLUDE:
                    continue
                langs[name] = langs.get(name, 0) + edge["size"]
                colors[name] = edge["node"]["color"] or PRIMARY
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]

    today = dt.date.today()
    alldays = {}
    for year in sorted(cc["contributionYears"]):
        cal = gql(token, Q_YEAR, login=login, **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"})
        for w in cal["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                if dt.date.fromisoformat(d["date"]) <= today:
                    alldays[d["date"]] = d["contributionCount"]

    return {
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": u["pullRequests"]["totalCount"],
        "issues": u["issues"]["totalCount"],
        "stars": stars,
        "forks": forks,
        "total": cc["contributionCalendar"]["totalContributions"],
        "weeks": weeks,
        "langs": langs,
        "colors": colors,
        "days": sorted((dt.date.fromisoformat(k), v) for k, v in alldays.items()),
    }


def fetch_demo():
    rng = random.Random(42)
    today = dt.date.today()
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    days, d = [], start
    while d <= today:
        busy = rng.random() < 0.72
        days.append((d, rng.choice([1, 2, 3, 4, 6, 9, 12]) if busy else 0))
        d += dt.timedelta(days=1)
    for k in range(1, 23):  # garante uma sequência atual bonita na demo
        days[-k] = (days[-k][0], max(days[-k][1], 2))
    q = sorted(c for _, c in days if c)
    cuts = [q[len(q) // 4], q[len(q) // 2], q[3 * len(q) // 4]]
    weeks, cur = [], []
    for d, c in days:
        lv = 0 if c == 0 else 1 + sum(c > x for x in cuts)
        cur.append({"date": d.isoformat(), "weekday": (d.weekday() + 1) % 7, "count": c, "level": min(lv, 4)})
        if cur[-1]["weekday"] == 6:
            weeks.append(cur)
            cur = []
    if cur:
        weeks.append(cur)
    return {
        "commits": 1287, "prs": 64, "issues": 31, "stars": 148, "forks": 23,
        "total": sum(c for _, c in days), "weeks": weeks,
        "langs": {"TypeScript": 48000, "Python": 31000, "JavaScript": 22000, "HTML": 9000, "CSS": 7000, "Shell": 2000},
        "colors": {"TypeScript": "#3178c6", "Python": "#3572A5", "JavaScript": "#f1e05a", "HTML": "#e34c26",
                   "CSS": "#663399", "Shell": "#89e051"},
        "days": days,
    }


# ---------- stats / linguagens / streak ----------

def build_stats(th, data):
    L = levels(th)
    body = []
    weeks = data["weeks"]
    nweeks = len(weeks)
    hp, hc = 15, 11
    hx0 = (W - nweeks * hp) / 2 + 14
    metrics = [("commits", data["commits"], "commits · 12 meses"), ("prs", data["prs"], "pull requests"),
               ("issues", data["issues"], "issues"), ("stars", data["stars"], "estrelas"),
               ("forks", data["forks"], "forks")]
    h0 = 0
    body.append(card_title(th, f"@{USERNAME} no GitHub"))
    colw = (W - 40) / len(metrics)
    for i, (_, v, label) in enumerate(metrics):
        x = 20 + i * colw
        d = 200 + i * 100
        body.append(sq(x, 102, 9, L[4 - i % 3], "pop", d))
        body.append(counter(x, 88, v, 28, th["text"], delay=d, dur=1000))
        body.append(text(x + 15, 110, label, 12, th["muted"], cls="fade", delay=d))

    y0 = 160
    last_month = None
    for c, w in enumerate(weeks):
        m = dt.date.fromisoformat(w[0]["date"]).month
        if m != last_month and c < nweeks - 2:
            if last_month is not None or w[0]["weekday"] == 0:
                body.append(text(hx0 + c * hp, y0 - 8, MONTHS[m - 1], 10, th["muted"]))
            last_month = m
        for d in w:
            x, y = hx0 + c * hp, y0 + d["weekday"] * hp
            body.append(sq(x, y, hc, L[0]))
            if d["level"]:
                body.append(sq(x, y, hc, L[d["level"]], "pop", 250 + c * 26 + d["weekday"] * 8))
    for r, lab in ((1, "seg"), (3, "qua"), (5, "sex")):
        body.append(text(hx0 - 8, y0 + r * hp + 9, lab, 10, th["muted"], anchor="end"))

    ly = y0 + 7 * hp + 26
    body.append(counter(hx0, ly, data["total"], 13, th["text"], delay=300, dur=1300))
    body.append(text(hx0 + tw(fmt_int(data["total"]), 13) + 7, ly, "contribuições no último ano", 13, th["muted"]))
    lx = hx0 + nweeks * hp - 5 * hp - 40
    body.append(text(lx - 8, ly, "menos", 11, th["muted"], anchor="end"))
    for i in range(5):
        body.append(sq(lx + i * hp, ly - 10, hc, L[i]))
    body.append(text(lx + 5 * hp + 4, ly, "mais", 11, th["muted"]))
    h = ly + 22 + h0
    return svg(W, h, card(W, h, th) + "".join(body), "Estatísticas do GitHub")


SIDE_H = 260


def build_langs(th, data):
    L = levels(th)
    body = [card_title(th, "linguagens")]
    total = sum(data["langs"].values()) or 1
    top = sorted(data["langs"].items(), key=lambda kv: -kv[1])[:LANG_TOP]
    cells, cp = 20, 11
    if not top:
        body.append(text(20, 80, "sem dados de linguagens ainda", 13, th["muted"]))
    for r, (name, size) in enumerate(top):
        y = 70 + r * 30
        pct = size / total * 100
        d = 250 + r * 140
        body.append(sq(20, y - 10, 11, data["colors"].get(name, PRIMARY), "pop", d))
        n = name if len(name) <= 13 else name[:12] + "…"
        body.append(text(38, y, n, 13, th["text"], cls="fade", delay=d))
        filled = max(1, round(pct / 100 * cells))
        for i in range(cells):
            x = 160 + i * cp
            body.append(sq(x, y - 10, 9, L[0]))
            if i < filled:
                lv = 4 if i >= filled - 1 or pct > 25 else 3
                body.append(sq(x, y - 10, 9, L[lv], "pop", d + i * 30))
        body.append(counter(HALF - 20, y, pct, 13, th["muted"], delay=d, dur=900, fmt=fmt_pct, weight="400", anchor="end"))
    return svg(HALF, SIDE_H, card(HALF, SIDE_H, th) + "".join(body), "Linguagens mais usadas")


def fdate(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}" if d else "—"


def build_streak(th, data):
    L = levels(th)
    (cur, cs, ce), (best, bs, be) = streaks(data["days"])
    body = [card_title(th, "sequência")]
    for cx, v, label, a, b, color, d in ((115, cur, "sequência atual", cs, ce, L[4], 300),
                                         (325, best, "maior sequência", bs, be, th["text"], 500)):
        body.append(counter(cx, 108, v, 44, color, delay=d, dur=1100, anchor="middle"))
        body.append(text(cx, 132, f"dias · {label}", 12, th["muted"], anchor="middle", cls="fade", delay=d))
        rng_txt = f"{fdate(a)} – {fdate(b)}" if v else "—"
        body.append(text(cx, 152, rng_txt, 11, th["muted"], anchor="middle", cls="fade", delay=d + 200))

    last = data["days"][-30:]
    mx = max([c for _, c in last] + [1])
    x0 = (HALF - 30 * 13) / 2
    body.append(text(x0, 200, "últimos 30 dias", 11, th["muted"]))
    for i, (_, c) in enumerate(last):
        x = x0 + i * 13
        body.append(sq(x, 212, 10, L[0]))
        if c:
            lv = 1 + min(3, int(c / mx * 4 - 1e-9))
            body.append(sq(x, 212, 10, L[lv], "pop", 700 + i * 40))
    return svg(HALF, SIDE_H, card(HALF, SIDE_H, th) + "".join(body), "Sequência de contribuições")


# ---------- projetos / links ----------

def wrap(s, n, lines=2):
    words, out, cur = s.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) + (1 if cur else 0) <= n:
            cur = f"{cur} {w_}".strip()
        else:
            out.append(cur)
            cur = w_
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: n - 1] + "…"
    return out


def build_project(th, p, idx):
    L = levels(th)
    h = 140
    base = 150 + idx * 180
    b = [card(HALF, h, th)]
    for k, (dx, dy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
        b.append(sq(18 + dx, 15 + dy, 6.5, L[[4, 3, 2, 4][k]], "pop", base + k * 60))
    b.append(text(40, 28, p["name"], 15, L[4], "700", cls="fade", delay=base))
    px = 40 + tw(p["name"], 15) + 10
    b.append(f'<g class="fade" style="animation-delay:{ms(base + 100)}"><rect x="{px:.1f}" y="13" width="52" height="20" rx="10" '
             f'fill="none" stroke="{th["border"]}"/>' + text(px + 26, 27, "Public", 11, th["muted"], anchor="middle") + "</g>")
    for i, line in enumerate(wrap(p["desc"], 52)):
        b.append(text(18, 58 + i * 18, line, 13, th["muted"], cls="fade", delay=base + 150))
    x = 18
    for i, t in enumerate(p.get("tags", [])[:4]):
        w_ = tw(t, 11) + 20
        b.append(f'<g class="pop" style="animation-delay:{ms(base + 300 + i * 90)}">'
                 f'<rect x="{x:.1f}" y="88" width="{w_:.1f}" height="20" rx="10" fill="{mix(th["bg"], PRIMARY, .15)}"/>'
                 + text(x + w_ / 2, 102, t, 11, L[4], "600", anchor="middle") + "</g>")
        x += w_ + 6
    if p.get("lang"):
        b.append(sq(18, 117, 10, L[3]) + text(34, 126, p["lang"], 12, th["muted"]))
    return svg(HALF, h, "".join(b), p["name"])


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", plain(s).lower()).strip("-")


def build_link(th, label, i):
    L = levels(th)
    w_ = tw(label, 14) + 48
    h = 40
    b = (f'<g class="pop" style="animation-delay:{ms(100 + i * 120)}">'
         f'<rect x=".5" y=".5" width="{w_ - 1:.1f}" height="{h - 1}" rx="8" fill="{th["bar"]}" stroke="{th["border"]}"/>'
         + sq(14, 14, 12, L[4]) + text(34, 25, label, 14, th["text"], "600") + "</g>")
    return svg(round(w_), h, b, label)


# ---------- README ----------

def picture(name, alt, width):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<source media="(prefers-color-scheme: light)" srcset="assets/{name}-light.svg">'
            f'<img alt="{e(alt)}" src="assets/{name}-dark.svg" width="{width}"></picture>')


def build_readme():
    proj = []
    for p in PROJECTS:
        url = p.get("url") or f"https://github.com/{USERNAME}/{p['name']}"
        proj.append(f'<a href="{url}">{picture("project-" + slug(p["name"]), p["name"], "49%")}</a>')
    rows = "\n".join(" ".join(proj[i:i + 2]) for i in range(0, len(proj), 2))
    links = " ".join(f'<a href="{u}">{picture("link-" + slug(l), l, "")}</a>'.replace(' width=""', "")
                     for l, u in LINKS)
    return f"""<div align="center">

{picture("header", NAME, "100%")}

{picture("about", "git log", "100%")}

{picture("stack", "stack", "100%")}

{picture("stats", "estatísticas do GitHub", "100%")}

{picture("languages", "linguagens", "49%")} {picture("streak", "sequência", "49%")}

{rows}

{links}

</div>
"""


# ---------- main ----------

def main():
    global USERNAME
    USERNAME = os.environ.get("GITHUB_USERNAME") or USERNAME
    ASSETS.mkdir(exist_ok=True)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token and USERNAME != "SEU_USERNAME":
        print(f"Buscando dados reais de @{USERNAME}…")
        data = fetch_real(token, USERNAME)  # se falhar, o script para e nada é sobrescrito
    else:
        print("[aviso] sem GITHUB_TOKEN (ou USERNAME não configurado) — usando dados de demonstração.")
        data = fetch_demo()

    photo = load_photo()
    if photo is None:
        photo = identicon()

    for mode, th in THEMES.items():
        save(f"header-{mode}.svg", build_header(th, photo))
        save(f"about-{mode}.svg", build_about(th))
        save(f"stack-{mode}.svg", build_stack(th))
        save(f"stats-{mode}.svg", build_stats(th, data))
        save(f"languages-{mode}.svg", build_langs(th, data))
        save(f"streak-{mode}.svg", build_streak(th, data))
        for i, p in enumerate(PROJECTS):
            save(f"project-{slug(p['name'])}-{mode}.svg", build_project(th, p, i % 2))
        for i, (label, _) in enumerate(LINKS):
            save(f"link-{slug(label)}-{mode}.svg", build_link(th, label, i))

    (ROOT / "README.md").write_text(build_readme(), encoding="utf-8")
    print(f"Pronto: {len(list(ASSETS.glob('*.svg')))} SVGs em assets/ e README.md atualizado.")


if __name__ == "__main__":
    sys.exit(main())
