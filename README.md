# Painel do Setor Têxtil e de Confecções — CNAE 13 e 14

Painel executivo estático (sem framework, sem build step de JS) sobre a indústria
têxtil e de confecção no Brasil. Feito a partir do painel de celulose, papel e
gráfico (`pedroazevedofiesp/dashboard-copagrem`), com os recursos do painel de
borracha (`pedroazevedofiesp/dashboard-borracha`).

> **Versão preliminar.** Os dados de emprego (RAIS e CAGED) ainda estão em coleta:
> o CI gera o painel com `PAINEL_PREVIA=1` e as seções de emprego aparecem como
> "em coleta". Quando os CSVs de emprego estiverem em `3_Dados_Tratados_CSV/`,
> apague a variável `PAINEL_PREVIA` de `.github/workflows/build.yml`.

O seletor de segmento tem 23 recortes:

| Recorte | Código no painel | O que soma |
|---|---|---|
| Têxtil e confecções - Total | `total` | as 20 classes |
| Têxtil - Total | `13` | classes 13.11 a 13.59 |
| Confecção - Total | `14` | classes 14.11 a 14.22 |
| 20 classes CNAE | `1311` … `1359`, `1411` … `1422` | todas as subclasses da classe |

Cada NCM está em uma só classe, então não há dupla contagem no comércio exterior.
A cesta de NCM está em `cesta_componentes.csv`. O algodão em pluma (5201) fica fora
do setor e aparece como produto relacionado. A classe 13.40 (acabamentos) é
serviço e não tem comércio exterior.

**Mercado por material.** O bloco do mercado doméstico separa consumo aparente,
importação e penetração por fibra predominante: algodão, sintéticas e artificiais,
outras fibras naturais e "outros e não identificados". A classificação de cada NCM
e Prodlist está em `cesta_material.csv`, gerado por `tools/classificar_material.py`.
Na confecção a PIA não separa a produção por fibra, então o painel mostra só o
comércio por material.

Blocos: produção física (índice IBGE por divisão), financeiro (PIA), emprego
formal (RAIS), CAGED, comércio exterior (Comex Stat e Comtrade), mercado
doméstico (com mercado por material), BNDES, estudos especiais, simulador de
cenários, cadeia produtiva, inovação (PINTEC) e energia industrial (EPE/MME-ANEEL).

## Estrutura

```
config_painel.json      Tudo o que é específico do setor (divisões, CNAEs, totais, rótulos, prefixos de arquivo, notas)
cadeia_config.json      Aba Cadeia Produtiva e pesos do cenário de demanda do simulador
cesta_componentes.csv   NCM e PRODLIST de cada produto (componente do algoritmo da FIESP) e a classe CNAE dele
3_Dados_Tratados_CSV/   CSVs tratados, separador ';' e decimal ','
build_data.py           Lê os CSVs e gera data/data.json, data/setores/*.json e data/energia/*.json
build_downloads.py      Lê os CSVs e gera data/downloads/*.xlsx (botão "Baixar dados" de cada seção)
extrair_cadeia.py       Gera os CSVs Cadeia_* a partir das tabelas do IBGE (TRU/MIP)
index.html, css/, js/   O site (js/charts.js: gráficos SVG; js/main.js: filtros, cálculos e gráficos)
tests/test_build_data.py Testes de fumaça do pipeline (pytest)
ATUALIZACAO.md          Como atualizar os dados, fonte por fonte
```

### Divisões CNAE

O IBGE só publica alguns dados por divisão (17 e 18), não por classe: o índice
de produção física (PIM-PF), o IPP e a série histórica da PIA-Empresa. Eles
ficam em `shared` (`producao.por_divisao`, `financeiro.grupos`, `macro[].ipp`)
e cada recorte usa os da sua divisão (campo `divisao` no `config_painel.json`).
O total do setor, que abrange as duas, mostra a divisão 17 nos gráficos mensais
e as duas no comparativo anual, com aviso no texto.

### Um arquivo por recorte

Com 18 recortes, um `data.json` único passaria de 20 MB. Por isso
`data/data.json` (~0,6 MB) traz só o que é comum e os limites de período de cada
recorte (`meta.setores`); os dados de cada recorte ficam em
`data/setores/<codigo>.json`, e o painel só baixa o recorte que for aberto.

## Como regenerar os dados

Pré-requisito: Python 3.10+.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python build_data.py
.venv\Scripts\python build_downloads.py
```

## Como rodar localmente

```powershell
.venv\Scripts\python -m http.server 8793
```

Abre em `http://localhost:8793`.

## Testes

```powershell
.venv\Scripts\python -m pytest
```

Os testes rodam `build_data.py` contra os CSVs reais e checam, para cada
recorte: schema, simetria entre recortes, séries não vazias e em ordem
cronológica, CAGED sem meses faltando, totais iguais à soma das classes,
mercado doméstico, simulador, CEMPRE, municípios e energia industrial.

## Cesta de produtos (comércio exterior)

Não existe correspondência oficial entre atividade (CNAE) e produto (NCM). A
cesta segue o algoritmo por produto do diagnóstico setorial da FIESP (COPAGREM):
componentes 862 a 916 e 1014 (celulose e papel) e 905, 908, 910, 917 a 925, 1577
e 1799 a 1805 (impressão e gravação). Cada NCM vai para a classe do seu PRODLIST
(4 primeiros dígitos); quando a mesma NCM serve a duas classes (papel 17.21 e
papel-cartão 17.22; embalagens 17.31 e 17.32), fica na classe principal. Por
isso 17.32 não tem cesta própria e 18.22 (acabamento gráfico, um serviço) não
tem NCM: nesses recortes o painel mostra uma nota no lugar dos gráficos de
comércio exterior. A lista completa está em `cesta_componentes.csv`.

## Aba Cadeia Produtiva

Diagrama de onde vêm os insumos e para quem vai o papel, com as Contas
Nacionais do IBGE (TRU nível 68, 2010–2021, e MIP 2015). Configurada em
`cadeia_config.json`: produto 17002 (papel, papelão, embalagens e artefatos de
papel) e atividade 1700. Os CSVs `Cadeia_*` saem de `extrair_cadeia.py`, que lê
as tabelas do IBGE em `../Setor Celulose Papel/1_Dados_Manuais_XLS/` (fora do
git). Ver `COMO_REPLICAR_CADEIA.md`.

## Funções vindas do painel de borracha (e campos de configuração)

Trazidas do painel de borracha e adaptadas a várias divisões/totais. Todas
são opcionais: sem o arquivo ou o campo, a função some ou usa um texto genérico.

**Inovação (PINTEC Semestral)**, em Estudos especiais. Arquivo
`PINTEC_Semestral_<Rotulo>.csv` (de `2_Scripts/obter_pintec_semestral.py`,
colunas `ano; tema; recorte; divisao; coluna; valor; cv`). Vai para
`shared.inovacao = {divisoes: {<divisão>: {...}}, anos}`. Cada recorte mostra a
divisão dele; o total que abrange mais de uma divisão mostra todas. Sem o
arquivo, a seção some. Configuração:
- `config_setor.R` (coleta): `pintec_linha` em cada item de `setor$divisoes`
  (trecho do nome da linha da divisão nas tabelas da PINTEC, sem diferenciar
  maiúsculas). Ex.: `"13" = list(..., pintec_linha = "produtos têxteis")`. Se a
  PINTEC publicar as duas divisões numa linha só, use o mesmo trecho nas duas: o
  painel junta os blocos iguais. Formato antigo (uma divisão): `pintec_linha` no
  nível do setor.
- `config_painel.json` (opcional): `divisoes.<d>.pintec_rotulo`, nome da divisão
  nos gráficos (sem ele, `divisoes.<d>.rotulo`); `setor.pintec_rotulo` no
  painel sem `divisoes`.

**Rotatividade e retenção** no "Compare sua empresa" (retrato do município).
Arquivo `RAIS_Municipio_Rotatividade_<Rotulo>.csv`, gerado por
`2_Scripts/obter_rais_municipio_ftp.R` na mesma leitura da remuneração (vínculos
do ano em `ano_vinculos`). Vai para `sectors[x].municipios.rotatividade` e
`municipios.itens[].rot / rot_ind`. Nenhum campo novo de configuração.

**Destinos e origens por município** (mesmo cartão). Arquivo
`Comex_Municipio_Paises_<Rotulo>.csv`, de `2_Scripts/processar_comex_municipio.py`
(últimos 3 anos; nomes de países da API do Comex Stat, guardados em
`1_Dados_Manuais_XLS/comexstat/tabelas/paises.json`). Opcional no
`config_painel.json`: `cnaes[].nota_comex_municipio` (ou no agregado), texto
mostrado quando o comércio por município (por SH4) não separa o segmento; sem
ele, o painel usa um texto genérico quando o segmento não tem dado por município.

**Simulador de cenários** (versão de borracha: 4 perguntas, cenários prontos,
projeção ano a ano com gráficos e decomposição). Liga/desliga em
`SIMULADOR_ATIVO` (`js/main.js`). Lê de `cadeia_config.json`, bloco
`cenario_demanda`:
- `clientes.cods`: atividades compradoras da TRU que formam o grupo de clientes
  (peso nas vendas do produto). Sem ele, a pergunta sobre clientes não muda o
  mercado (o texto do resultado avisa).
- `clientes.rotulo`: nome do grupo no texto ("a indústria de ...").
- `clientes.pergunta`, `familias.pergunta`: texto das perguntas (sem eles,
  "Demanda dos principais clientes" / "Consumo das famílias").
- `nota_pesos`: observação sobre os pesos (Contas Nacionais).
Também usa `cadeia_config.json` `nome_produto` e `atividade` (já existentes). As
opções do dólar saem da cotação mais recente (`Indicadores_Macro_e_Inflacao.csv`)
e as do Focus de `Focus_Expectativas.csv`, se houver.

**Textos do setor que antes estavam fixos no HTML/JS** (todos opcionais em
`config_painel.json`):
- `setor.descricao_meta`: `<meta name="description">`.
- `setor.logo = {"arquivo": "assets/logos/...", "alt": "..."}`: logo do sindicato
  no menu (sem ele, nada aparece).
- `diagnostico = {"chapeu", "titulo", "linha_fina", "pdf", "pdf_info", "nota"}`:
  aba Diagnóstico Setorial (`pdf` = caminho do PDF, `pdf_info` = "113 páginas,
  7,2 MB"). Sem o bloco, a aba mostra só um aviso.
- `nota_cesta_comex`: nota sobre a cesta de NCM na aba Referências (sem ela, um
  texto genérico).

## Fontes de dados

| Bloco | Base | Cobertura |
|---|---|---|
| Produção física | IBGE — PIM-PF, divisões 3.17 e 3.18 (índice) | mensal, desde 2002 (17) |
| Financeiro | IBGE — PIA-Empresa (divisões 17 e 18; por classe em 2007–2024) | anual |
| Emprego formal | RAIS (microdados públicos do PDET, FTP) | 2006–2025 (anual) |
| CAGED | CAGED + Novo CAGED (microdados públicos do PDET, FTP) | jan/2008 em diante (mensal) |
| Comércio exterior | MDIC — Comex Stat, por cesta de NCM | 2006 em diante (anual, ano corrente parcial) |
| Comércio exterior (contexto mundial) | UN Comtrade (proxy por HS) | 2015–2024 (anual) |
| Mercado doméstico | IBGE — PIA-Produto + Comex Stat | 2007–2024 (anual) |
| Energia Industrial | EPE (consumo) + MME/ANEEL (tarifa média faturada) | 2012 em diante (mensal) |
| BNDES | Desembolsos por UF/porte/instrumento | anual |
| Cadeia Produtiva | IBGE — TRU nível 68 + MIP 2015 | 2010–2021 (anual) |

## Publicação (GitHub Pages)

`.github/workflows/build.yml` roda os testes, regenera `data/` e publica o site
a cada push na branch `main`. Em **Settings → Pages**, a fonte ("Source") é
**GitHub Actions**. A pasta `data/` é gerada pelo CI e não fica no repositório.

CSS, JS e os JSON de dados são referenciados com `?v=dev`; o workflow troca isso
pelo commit a cada publicação, para o navegador não misturar arquivo novo com
arquivo velho guardado em cache.
