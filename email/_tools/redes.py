"""Os botoes das redes da D&P para o e-mail, como imagem com link.

Uso: python3 email/_tools/redes.py

Mesmo desenho do rodape da pagina da musica (e do e-mail de Thanksgiving):
quadrado acido de canto 3, fio e icone em vermelho-escuro, sombra deslocada.
Os icones saem do sprite SVG de _tools/molde.html. Imagem, e nao HTML, para o
Gmail nao repintar nada no tema escuro.

Cada PNG ja traz o vinho do fundo em volta (com a sombra), em 3x: aparece com
36 px no e-mail.
"""
import os, re, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOLDE = os.path.join(os.path.dirname(ROOT), "_tools", "molde.html")
IMG = os.path.join(ROOT, "img")
FUNDO, ACID, TINTA = "#3e020a", "#e6f032", "#be001e"
ESC = 3
NOMES = ["linkedin", "instagram", "x", "facebook", "mail", "site"]
# O sprite da pagina nao tem o do site; o e-mail de Thanksgiving tinha (globo,
# para o archive). Desenhado aqui, no mesmo traco.
GLOBO = ('<symbol id="ic-site" viewBox="0 0 30 30"><g fill="none" stroke="currentColor" '
         'stroke-width="1.7"><circle cx="15" cy="15" r="8.2"/><ellipse cx="15" cy="15" '
         'rx="3.6" ry="8.2"/><path d="M6.8 15h16.4M8.2 10.6h13.6M8.2 19.4h13.6"/></g></symbol>')

sprite = open(MOLDE).read() + GLOBO
for nome in NOMES:
    m = re.search(r'<symbol id="ic-%s" viewBox="([^"]+)">(.*?)</symbol>' % nome, sprite, re.S)
    vx, vy, vw, vh = map(float, m.group(1).split())
    # caixa de 40: quadrado de 34 em (1,1), sombra de 2 deslocada, sobra de fundo
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{40*ESC}" height="{40*ESC}" viewBox="0 0 40 40">
  <rect width="40" height="40" fill="{FUNDO}"/>
  <rect x="5" y="5" width="32" height="32" rx="3" fill="#000" fill-opacity=".35"/>
  <rect x="3.25" y="3.25" width="31.5" height="31.5" rx="3" fill="{ACID}" stroke="{TINTA}" stroke-width=".5"/>
  <svg x="3" y="3" width="32" height="32" viewBox="{vx} {vy} {vw} {vh}" fill="{TINTA}" color="{TINTA}">{m.group(2)}</svg>
</svg>'''
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
    out = os.path.join(IMG, f"rede-{nome}.png")
    subprocess.run(["rsvg-convert", "-o", out, f.name], check=True)
    os.unlink(f.name)
    print(out, os.path.getsize(out) // 1024, "KB")
