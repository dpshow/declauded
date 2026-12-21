"""Monta o e-mail de Natal: natal.mjml -> natal.html (preview) e
mailchimp.html (para colar no template "Code your own" do Mailchimp).

Uso: python3 email/_tools/monta.py [--circo] [--mailchimp]

--circo monta a OPCAO B (21/12): no lugar da trupe da arte, a cena do circo
do filme (02b-circo.gif, de circo.py), em email/circo.html. Fora isso, igual.

Mesmo molde do e-mail de Thanksgiving (dp-thanksgiving/build2-mjml.py):
- a arte e uma coluna de 640 que encolhe inteira, nunca empilha;
- cada fatia tem atras dela um LADRILHO de imagem da cor da arte, que tapa o
  fio de 1 px entre fatias no celular. Cor declarada o Gmail inverte no tema
  escuro; imagem ele nao toca;
- o rodape e o unico texto vivo (o Mailchimp exige endereco e descadastro),
  direto no vinho (ladrilho), com texto de luminosidade perto de 50%, que e o
  ponto fixo da inversao do Gmail.

O preview e servido em dpshow.github.io/declauded/email/, entao {{BASE}} vira
"img" com carimbo ?v=. Para o Mailchimp, as imagens precisam estar no Content
Studio: o mapa nome->URL fica em email/mailchimp/content-studio.json.
"""
import hashlib, json, os, re, subprocess, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "img")
MJML_BIN = "/Users/felipeprecoma/Felipe Claude/dp-thanksgiving/node_modules/.bin/mjml"

LARG = 640
SONG = "https://dpshow.github.io/declauded/film/"  # o clipe, com a letra (Felipe, 20/12)
SITE = "https://archive.dpshow.com/"  # logo do topo, igual ao globo (Felipe, 19/12)
VCARD = ("https://dpshow.us7.list-manage.com/vcard"
         "?u=ac60e7b971c01a0e0e4b8af52&amp;id=493be9ad81")
ASSUNTO = "What the Claude?! A holiday song from the troupe"
PREVIA = "We DeClauded Christmas. Press play, sing along, and happy holidays from Dog & Pony."

FUNDO = "#3e020a"        # = borda.FUNDO        # borda da arte: o que fica em volta da coluna
MIOLO = "#4a0410"        # o meio da arte: o que fica atras das fatias
# O endereco escrito aqui, e nao pela tag *|LIST:ADDRESSLINE|* do Mailchimp:
# a tag sai numa linha so e nao da para quebrar o que ela preenche. O Felipe
# quis "San Jose" na linha de baixo no celular (18/12). Sem CSS (cliente que
# tira o <style>) fica em duas linhas; com CSS, de 481 px para cima, volta a
# ser uma linha so, com o ponto no meio. Se mudar o endereco da lista no
# Mailchimp, mude aqui.
ENDERECO = ('Dog &amp; Pony Show, Inc. &middot; PO Box 8261'
            '<span class="sj-sep" style="display:none;"> &middot; </span>'
            '<br class="sj-br" />San Jose, CA 95155 &middot; USA')
TEXTO = "#a07c80"        # rodape: rosa-papel apagado, L = 56%

# As mesmas redes do e-mail de Thanksgiving, mas o e-mail e hello@ (Felipe,
# 18/12; o Thanksgiving usava sales@) (dp-thanksgiving/
# build1-fatias.py). Os icones saem de redes.py.
REDES = [
    ("linkedin", "https://www.linkedin.com/company/dog-pony-show/", "LinkedIn"),
    ("instagram", "https://www.instagram.com/heyitsdpshow/", "Instagram"),
    ("x", "https://x.com/dpshowsj", "X"),
    ("facebook", "https://www.facebook.com/dpshowsj1", "Facebook"),
    ("mail", "mailto:hello@dpshow.com", "Email"),
    ("site", "https://archive.dpshow.com/", "Website"),   # por enquanto (Felipe, 18/12), como no Thanksgiving
]

FATIAS = [
    # arquivo, altura na arte de 1080, link, alt
    ("00-logo.jpg", 135, SITE, "Dog & Pony"),
    ("01-topo.jpg", 189, SONG, "From our circus to yours."),
    ("02-trupe.gif", 783, SONG, "The Dog & Pony troupe waving a THANK YOU! sign"),
    ("03-holidays.jpg", 189, SONG, "Happy holidays!"),
    ("04-ouvir.png", 216, SONG, "Ho! Ho! Hit play! Watch our holiday film, What the Claude?!"),
    ("05-pe.jpg", 54, SONG, ""),
]


# opcao B: a cena do circo do filme no lugar da trupe da arte
CIRCO = "--circo" in sys.argv
if CIRCO:
    FATIAS[2] = ("02b-circo.gif", 837, SONG,
                 "Santa, the ringmaster and the Dog & Pony troupe under the big top. Press play to watch the film.")
SUF = "-circo" if CIRCO else ""
# o fio acima do rodape: na opcao B, uma listra de bengala doce (Felipe, 21/12)
FIO, FIO_H = ("fio-bengala.png", 5) if CIRCO else ("fio.png", 1)


def ladrilho(cor, nome):
    p = os.path.join(IMG, nome)
    rgb = tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))
    Image.new("RGB", (8, 8), rgb).save(p, optimize=True)
    return nome


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def tabela():
    tile = ladrilho(MIOLO, "bg" + MIOLO[1:] + ".png")
    TD = ("padding:0;margin:0;font-size:0;line-height:0;mso-line-height-rule:exactly;"
          "background-color:%s;background-image:url('{{BASE}}/%s');background-repeat:repeat;"
          % (MIOLO, tile))
    linhas = []
    for arq, h1080, href, alt in FATIAS:
        h = round(h1080 * LARG / 1080)
        im = ('<img src="{{BASE}}/%s" width="%d" height="%d" alt="%s" '
              'style="display:block;width:100%%;height:auto;border:0;outline:none;'
              'text-decoration:none;-ms-interpolation-mode:bicubic;color:#faf5eb;'
              'font-family:Arial,sans-serif;font-size:16px;line-height:20px;" />'
              % (arq, LARG, h, esc(alt)))
        im = '<a href="%s" target="_blank" style="text-decoration:none;">%s</a>' % (href, im)
        linhas.append('        <tr><td bgcolor="%s" background="{{BASE}}/%s" style="%s">%s</td></tr>'
                      % (MIOLO, tile, TD, im))
    return ('      <table role="presentation" align="center" border="0" cellpadding="0" '
            'cellspacing="0" width="%d" style="width:100%%;max-width:%dpx;'
            'border-collapse:collapse;margin:0 auto;">\n%s\n      </table>'
            % (LARG, LARG, "\n".join(linhas)))


def redes():
    """A fileira de icones, centrada. Cada um: imagem de 40 (o quadrado tem 34
    e o resto e a sombra e o fundo), 6 px de respiro de cada lado."""
    tds = "".join(
        '<td style="padding:0 6px;font-size:0;line-height:0;">'
        '<a href="%s" target="_blank" style="text-decoration:none;">'
        '<img src="{{BASE}}/rede-%s.png" width="40" height="40" alt="%s" '
        'style="display:block;width:40px;height:40px;border:0;color:%s;'
        'font-family:Arial,sans-serif;font-size:11px;" /></a></td>' % (href, nome, alt, TEXTO)
        for nome, href, alt in REDES)
    return ('<table role="presentation" align="center" border="0" cellpadding="0" '
            'cellspacing="0" style="margin:0 auto;border-collapse:collapse;"><tr>%s</tr></table>' % tds)


def main():
    fora = ladrilho(FUNDO, "bg" + FUNDO[1:] + ".png")
    # Rodape sem caixa branca (Felipe, 18/12): texto vivo direto no vinho da
    # arte, que e ladrilho de imagem e o Gmail nao repinta. A cor do texto tem
    # luminosidade (HSL) perto de 50%: a inversao total do Gmail no iPhone
    # troca L por 1-L, e um tom no meio fica legivel nos dois temas.
    C = TEXTO
    A = f'style="color:{C};text-decoration:underline;"'
    P = f'align="center" color="{C}" font-size="13px" line-height="20px"'
    rodape = f'''    <mj-wrapper background-url="{{{{BASE}}}}/{fora}" background-repeat="repeat" background-color="{FUNDO}" padding="8px 20px 0 20px" css-class="rodape">
      <mj-section padding="0">
      <mj-column>
        <mj-raw>{redes()}</mj-raw>
        <mj-image src="{{{{BASE}}}}/{FIO}" width="560px" height="{FIO_H}px" alt="" padding="28px 0 22px 0" />
        <mj-text {P} padding="0 0 10px 0">Our mailing address is:<br />{ENDERECO}</mj-text>
        <mj-text {P} padding="0 0 10px 0">Want to change how you receive these emails?<br /><a href="*|UPDATE_PROFILE|*" {A}>Update your preferences</a> &nbsp;·&nbsp; <a href="*|UNSUB|*" {A}>Unsubscribe from this list</a></mj-text>
        <mj-text {P} padding="0"><a href="{VCARD}" {A}>Add us to your address book</a><br /><a href="*|ARCHIVE|*" {A}>View in browser</a></mj-text>
      </mj-column>
      </mj-section>
    </mj-wrapper>
    <mj-wrapper background-url="{{{{BASE}}}}/{fora}" background-repeat="repeat" background-color="{FUNDO}" padding="0">
      <mj-section padding="0"><mj-column><mj-spacer height="36px" /></mj-column></mj-section>
    </mj-wrapper>'''

    mjml = f'''<mjml>
  <mj-head>
    <mj-title>{esc(ASSUNTO)}</mj-title>
    <mj-preview>{esc(PREVIA)}</mj-preview>
    <mj-breakpoint width="20px" />
    <mj-attributes>
      <mj-all font-family="Onest, Arial, sans-serif" />
      <mj-section padding="0" background-color="transparent" />
      <mj-column padding="0" />
      <mj-text padding="0" />
    </mj-attributes>
    <mj-style>
      body {{ background-color:{FUNDO}; }}
      img {{ -ms-interpolation-mode:bicubic; }}
      .rodape a {{ color:{TEXTO}; }}
      @media only screen and (min-width:481px) {{
        .sj-sep {{ display:inline !important; }}
        .sj-br {{ display:none !important; }}
      }}
    </mj-style>
  </mj-head>
  <mj-body background-color="{FUNDO}" width="{LARG}px">
    <mj-raw>
      <div style="display:none;font-size:1px;color:{FUNDO};line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">&nbsp;</div>
    </mj-raw>
    <mj-wrapper background-url="{{{{BASE}}}}/{fora}" background-repeat="repeat" background-color="{FUNDO}" padding="0">
      <mj-section padding="0"><mj-column><mj-raw>
{tabela()}
      </mj-raw></mj-column></mj-section>
    </mj-wrapper>
{rodape}
  </mj-body>
</mjml>
'''
    fonte = os.path.join(ROOT, "natal%s.mjml" % SUF)
    open(fonte, "w").write(mjml)
    saida = os.path.join(ROOT, "natal%s.html" % SUF)
    r = subprocess.run([MJML_BIN, fonte, "-o", saida], capture_output=True, text=True)
    if r.returncode or not os.path.exists(saida):
        print(r.stdout, r.stderr); sys.exit("mjml falhou")
    t = open(saida).read()
    # O div de fora (largura toda) sai do MJML so com cor declarada. No iPhone
    # o Gmail inverte essa cor e o vinho em volta da coluna viraria rosa-claro:
    # ele tambem leva o ladrilho, que imagem o Gmail nao toca.
    alvo = 'lang="und" dir="auto" style="word-spacing:normal;background-color:%s;"' % FUNDO
    assert alvo in t, "o div de fora do MJML mudou"
    t = t.replace(alvo, 'lang="en" dir="ltr" style="word-spacing:normal;background-color:%s;'
                  "background-image:url('{{BASE}}/%s');background-repeat:repeat;\"" % (FUNDO, fora))
    t = t.replace('<body style="word-spacing:normal;background-color:%s;">' % FUNDO,
                  '<body style="word-spacing:normal;background-color:%s;" background="{{BASE}}/%s">' % (FUNDO, fora))
    open(saida, "w").write(t)

    # preview: {{BASE}} -> img/<arq>?v=<md5>, para o cache de 10 min do Pages
    def carimbo(m):
        n = m.group(1)
        v = hashlib.md5(open(os.path.join(IMG, n), "rb").read()).hexdigest()[:8]
        return "img/%s?v=%s" % (n, v)
    prev = re.sub(r"\{\{BASE\}\}/([A-Za-z0-9_.-]+)", carimbo, t)
    assert "{{BASE}}" not in prev
    open(os.path.join(ROOT, "circo.html" if CIRCO else "index.html"), "w").write(prev)
    usadas = sorted(set(re.findall(r"\{\{BASE\}\}/([A-Za-z0-9_.-]+)", t)))
    kb = sum(os.path.getsize(os.path.join(IMG, n)) for n in usadas) / 1024
    print("index.html %.1f KB  ·  %d imagens (%.0f KB)" % (len(prev) / 1024, len(usadas), kb))
    for n in sorted(os.listdir(IMG)):
        if n not in usadas and n not in ("02-trupe.gif", "02b-circo.gif", "fio.png", "fio-bengala.png"):
            print("sobrando em img/:", n)

    if "--mailchimp" in sys.argv:
        mp = os.path.join(ROOT, "mailchimp", "content-studio%s.json" % SUF)
        if not os.path.exists(mp):
            os.makedirs(os.path.dirname(mp), exist_ok=True)
            json.dump({n: "" for n in usadas}, open(mp, "w"), indent=2)
            sys.exit("criei %s: suba as imagens no Content Studio e preencha as URLs" % mp)
        mapa = json.load(open(mp))
        falta = [n for n in usadas if not mapa.get(n)]
        assert not falta, "sem URL do Content Studio para: %s" % falta
        mc = re.sub(r"\{\{BASE\}\}/([A-Za-z0-9_.-]+)", lambda m: mapa[m.group(1)], t)
        mc = re.sub(r"@import url\(https://fonts\.googleapis\.com[^)]*\);\n?", "", mc)
        pre = "*|MC_PREVIEW_TEXT|*" + "&#847;&zwnj;&nbsp;" * 110
        mc, n = re.subn(r'(<div style="display:none;font-size:1px;color:%s;[^"]*">)[^<]*(</div>)' % FUNDO,
                        lambda m: m.group(1) + pre + m.group(2), mc, count=1)
        assert n == 1
        assert "*|UNSUB|*" in mc and "PO Box 8261" in mc
        open(os.path.join(ROOT, "mailchimp", "mailchimp%s.html" % SUF), "w").write(mc)
        print("mailchimp.html %.1f KB (corte do Gmail: 102 KB)" % (len(mc) / 1024))


if __name__ == "__main__":
    main()
