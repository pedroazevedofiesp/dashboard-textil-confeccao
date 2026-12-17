"""Classifica as NCMs e os Prodlists da cesta por material (fibra predominante).

Gera cesta_material.csv (tipo;codigo;material;criterio), lido pelo build_data.py
para o bloco "Mercado por material". O arquivo gerado pode ser editado à mão:
rodar este script de novo SOBRESCREVE as edições, então registre exceções em
AJUSTES abaixo.

Materiais (fibra predominante, como na própria NCM: um tecido "misto" fica na
fibra que predomina em peso):
  algodao      Algodão
  sinteticas   Sintéticas e artificiais (poliéster, poliamida, viscose...)
  naturais     Outras fibras naturais (lã, seda, linho, juta, sisal...)
  outros       Outros e não identificados (TNT, feltros, "de outras matérias
               têxteis", couro, plástico, fibra de vidro...)

Uso: python tools/classificar_material.py [pasta_dos_csv]
"""
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '3_Dados_Tratados_CSV'

ROTULOS = {
    'algodao': 'Algodão',
    'sinteticas': 'Sintéticas e artificiais',
    'naturais': 'Outras fibras naturais',
    'outros': 'Outros e não identificados',
}

# Capítulos do SH em que a própria posição já diz a fibra.
CAPITULO = {'50': 'naturais', '51': 'naturais', '52': 'algodao', '53': 'naturais',
            '54': 'sinteticas', '55': 'sinteticas'}

# Exceções por código (NCM de 8 dígitos ou Prodlist "dddd.dddd").
AJUSTES = {
    '1359.2060': 'outros',    # fios de borracha/plástico recobertos ("categute de seda" é imitação)
    '1414.2130': 'outros',    # peles artificiais
    '1422.2020': 'outros',    # suéteres "exceto lã": demais fibras, sem identificar
}


def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', s)


PAD_SINT = (r'sintetic|artificia|poliamida|poliester|polipropileno|polietileno|nailon|nylon|'
            r'raiom|rayon|viscose|acril|aramida|elastomer|elastano|modal|liocel|acetato')
PAD_ALG = r'algodao'
PAD_NAT = r'naturais|\bla\b|\blas\b|pelos finos|pelos grosseiros|seda|linho|juta|malva|sisal|\brami\b|fibras duras|agave|\bcoco\b|abaca|vegeta'
PAD_EXCLUI = r'outras materias texteis(?! naturais| sinteticas| artificiais)|outras fibras texteis(?! naturais| sinteticas| artificiais)|qualquer materia|qualquer tecido|de materias texteis$'


def por_texto(t):
    """Material citado no texto; None se não houver um só material claro."""
    t = norm(t)
    # "algodão ou outras fibras naturais": predomina o algodão.
    t = re.sub(r'algodao ou (de )?outras (fibras )?(texteis )?naturais', 'algodao', t)
    # "exceto lã", "exceto de algodão": a fibra excluída não conta.
    t = re.sub(r'exceto (de |o |a |os |as )?[a-z]+', ' ', t)
    if re.search(PAD_EXCLUI, t):
        return None
    achados = [m for m, p in (('algodao', PAD_ALG), ('sinteticas', PAD_SINT), ('naturais', PAD_NAT))
               if re.search(p, t)]
    # "algodão ou outras fibras naturais", "lã ou algodão": fica no primeiro
    # citado só quando é o único grupo; misturas ambíguas vão para outros.
    if len(achados) == 1:
        return achados[0]
    if achados:
        pos = {m: re.search(p, t).start() for m, p in
               (('algodao', PAD_ALG), ('sinteticas', PAD_SINT), ('naturais', PAD_NAT)) if m in achados}
        # "de algodão ... combinados com fibras sintéticas": predomina o primeiro.
        if re.search(r'combinad|mistur|predominan', t):
            return min(pos, key=pos.get)
    return None


def classificar_ncm(codigo, descricao):
    if codigo in AJUSTES:
        return AJUSTES[codigo], 'ajuste manual'
    cap = codigo[:2]
    if cap in CAPITULO:
        return CAPITULO[cap], f'capítulo {cap} do SH'
    if cap in ('39', '40', '42', '43', '70'):
        return 'outros', f'capítulo {cap} (não têxtil)'
    m = por_texto(descricao)
    if m:
        return m, 'descrição da NCM'
    return 'outros', 'descrição sem fibra'


def classificar_prodlist(codigo, descricao):
    if codigo in AJUSTES:
        return AJUSTES[codigo], 'ajuste manual'
    m = por_texto(descricao)
    if m:
        return m, 'descrição do Prodlist'
    return 'outros', 'descrição sem fibra'


def main():
    linhas = []
    ncm = pd.concat([pd.read_csv(f, sep=';', dtype=str, usecols=['Codigo_NCM', 'Descricao_NCM'])
                     for f in sorted(SRC.glob('Comex_*_NCM.csv'))])
    ncm['Codigo_NCM'] = ncm['Codigo_NCM'].str.zfill(8)
    ncm = ncm.drop_duplicates('Codigo_NCM', keep='last')
    for c, d in zip(ncm['Codigo_NCM'], ncm['Descricao_NCM']):
        m, crit = classificar_ncm(c, d)
        linhas.append(('NCM', c, m, crit, d))
    pia = SRC.glob('PIA_Produto_*.csv')
    for f in pia:
        p = pd.read_csv(f, sep=';', dtype=str, usecols=['Codigo_Prodlist', 'Descricao'])
        for c, d in p.drop_duplicates('Codigo_Prodlist', keep='last').itertuples(index=False):
            m, crit = classificar_prodlist(c, d)
            linhas.append(('PRODLIST', c, m, crit, d))
    out = pd.DataFrame(linhas, columns=['tipo', 'codigo', 'material', 'criterio', 'descricao'])
    out = out.sort_values(['tipo', 'codigo'])
    out.to_csv(ROOT / 'cesta_material.csv', sep=';', index=False, encoding='utf-8')
    print(out.groupby(['tipo', 'material']).size().to_string())


if __name__ == '__main__':
    main()
