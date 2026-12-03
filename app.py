# -*- coding: utf-8 -*-
"""Carteira Inteligente — simulador educacional de investimentos virtuais.
Interface Streamlit criada a partir do notebook fornecido pela usuária.
"""
from __future__ import annotations

import re
import time
import warnings
from io import BytesIO
from datetime import datetime

import numpy as np
import pandas as pd
import requests
import yfinance as yf
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

warnings.filterwarnings("ignore", category=FutureWarning)
pd.set_option("display.max_columns", 60)
pd.set_option("display.max_colwidth", 110)

st.set_page_config(
    page_title="Carteira Inteligente",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
:root { --navy:#0b1d35; --gold:#e6b94f; --muted:#6b7280; }
.block-container { max-width: 1420px; padding-top: 1.4rem; padding-bottom: 3rem; }
[data-testid="stAppViewContainer"] { background: linear-gradient(180deg, rgba(12,31,55,.035), transparent 260px); }
[data-testid="stSidebar"] { background: #0b1d35; }
[data-testid="stSidebar"] * { color: #f2f5f9 !important; }
[data-testid="stMetric"] { background: white; border: 1px solid #e5e7eb; padding: 14px; border-radius: 12px; }
.stButton>button[kind="primary"] { background: #17385e; border: 1px solid #d6aa42; color: white; font-weight: 700; min-height: 3rem; }
.stButton>button[kind="primary"]:hover { background: #214c7b; border-color: #e6b94f; color: white; }
div[data-testid="stExpander"] { border-radius: 12px; }
.small-note { font-size: .88rem; color: #6b7280; }
</style>
""", unsafe_allow_html=True)

CAPITAL_PADRAO = 30000.00
HOJE = pd.Timestamp.today().normalize()
DATA_FINAL = HOJE.strftime("%Y-%m-%d")
DATA_INICIAL = (HOJE - pd.DateOffset(years=7)).strftime("%Y-%m-%d")
SIMBOLO_IBOV = "^BVSP"


# ETAPA 3 — catálogo inicial de referência
# A lista pode ser ampliada futuramente. Não representa todos os ativos existentes na B3.
# Os tickers de ações, BDRs, FIIs e ETFs são convertidos para o formato .SA do Yahoo Finance.
ativos = [
    # AÇÕES — setores diversos
    ("PETR4", "Ação", "Energia / petróleo e gás", "Petrobras", "Companhia de petróleo, gás e energia; sensível a petróleo, câmbio, decisões corporativas e regulação.", "Alto"),
    ("PRIO3", "Ação", "Energia / petróleo e gás", "PRIO", "Companhia de exploração e produção de petróleo; sensível ao preço do petróleo, custos e execução operacional.", "Alto"),
    ("VALE3", "Ação", "Materiais / mineração", "Vale", "Mineração; exposta ao minério de ferro, metais, demanda global e ciclo de commodities.", "Alto"),
    ("GGBR4", "Ação", "Materiais / siderurgia", "Gerdau", "Siderurgia e aço; resultados variam com construção, indústria, custos e ciclo econômico.", "Alto"),
    ("SUZB3", "Ação", "Materiais / papel e celulose", "Suzano", "Papel e celulose; exposta a preços internacionais, câmbio, custos e demanda global.", "Alto"),
    ("KLBN11", "Ação", "Materiais / papel e celulose", "Klabin", "Companhia integrada de papel, embalagens e celulose; sensível a demanda, custos e câmbio.", "Médio/alto"),
    ("ITUB4", "Ação", "Financeiro / bancos", "Itaú Unibanco", "Banco; resultados dependem de crédito, inadimplência, juros e atividade econômica.", "Médio/alto"),
    ("BBDC4", "Ação", "Financeiro / bancos", "Bradesco", "Banco; exposição a crédito, inadimplência, concorrência e condições econômicas.", "Médio/alto"),
    ("BBAS3", "Ação", "Financeiro / bancos", "Banco do Brasil", "Banco com controle estatal; exposto a crédito, ciclo econômico e decisões de política pública.", "Médio/alto"),
    ("B3SA3", "Ação", "Financeiro / infraestrutura de mercado", "B3", "Infraestrutura de mercado financeiro; volumes, juros e atividade dos investidores influenciam receitas.", "Médio/alto"),
    ("BBSE3", "Ação", "Financeiro / seguros", "BB Seguridade", "Holding de seguros e previdência; sensível a sinistros, juros, distribuição e desempenho das controladas.", "Médio/alto"),
    ("ABEV3", "Ação", "Consumo / bebidas", "Ambev", "Bebidas; depende de consumo, preços, custos, concorrência e câmbio.", "Médio/alto"),
    ("ASAI3", "Ação", "Consumo / varejo alimentar", "Assaí", "Varejo alimentar; exposição a consumo, margens, endividamento e concorrência.", "Alto"),
    ("LREN3", "Ação", "Consumo / vestuário", "Lojas Renner", "Varejo de vestuário; sensível a renda, crédito, consumo, estoques e juros.", "Alto"),
    ("WEGE3", "Ação", "Indústria / bens de capital", "WEG", "Equipamentos elétricos e industriais; exposta a investimento, indústria e câmbio.", "Médio/alto"),
    ("EMBR3", "Ação", "Indústria / aeroespacial", "Embraer", "Aeroespacial; depende de entregas, contratos, câmbio e ciclo da aviação.", "Alto"),
    ("RENT3", "Ação", "Consumo / locação de veículos", "Localiza", "Locação de veículos; sensível a juros, preço de carros, depreciação e demanda.", "Alto"),
    ("VIVT3", "Ação", "Telecomunicações", "Telefônica Brasil", "Telecomunicações; receitas recorrentes, concorrência, investimentos e regulação.", "Médio"),
    ("TIMS3", "Ação", "Telecomunicações", "TIM", "Telecomunicações; sensível a concorrência, investimentos, regulação e geração de caixa.", "Médio"),
    ("EGIE3", "Ação", "Energia elétrica", "Engie Brasil", "Geração de energia; exposta a hidrologia, preços de energia, contratos e regulação.", "Médio"),
    ("TAEE11", "Ação", "Energia elétrica / transmissão", "Taesa", "Transmissão de energia; receitas reguladas, juros e execução dos projetos influenciam o resultado.", "Médio"),
    ("ELET3", "Ação", "Energia elétrica", "Axia Energia (ex-Eletrobras)", "Companhia de energia; exposta a regulação, operação, preços de energia e investimentos.", "Médio/alto"),
    ("EQTL3", "Ação", "Energia elétrica / distribuição", "Equatorial", "Distribuição e serviços de energia; riscos regulatórios, operacionais e de endividamento.", "Médio/alto"),
    ("RADL3", "Ação", "Saúde / varejo farmacêutico", "Raia Drogasil", "Varejo farmacêutico; depende de consumo, concorrência, margens e regulação.", "Médio/alto"),
    ("FLRY3", "Ação", "Saúde / medicina diagnóstica", "Fleury", "Serviços de saúde e diagnóstico; sensível a demanda, custos, aquisições e regulação.", "Médio/alto"),
    ("CYRE3", "Ação", "Imobiliário / construção", "Cyrela", "Construção e incorporação imobiliária; exposta a juros, crédito, custos e ciclo imobiliário.", "Alto"),
    ("MULT3", "Ação", "Imobiliário / shoppings", "Multiplan", "Companhia de shopping centers; depende de ocupação, vendas, aluguéis e consumo.", "Médio/alto"),
    # BDRs — empresas estrangeiras negociadas no Brasil
    ("COCA34", "BDR", "Consumo / bebidas", "Coca-Cola (BDR)", "BDR de companhia estrangeira de bebidas; o preço em reais também reflete câmbio e mercado externo.", "Alto"),
    ("AAPL34", "BDR", "Tecnologia", "Apple (BDR)", "BDR de empresa estrangeira de tecnologia; risco da companhia, mercado internacional e câmbio.", "Alto"),
    ("MSFT34", "BDR", "Tecnologia", "Microsoft (BDR)", "BDR de empresa estrangeira de tecnologia e serviços; sujeito a risco de mercado externo e câmbio.", "Alto"),
    ("NVDC34", "BDR", "Tecnologia / semicondutores", "NVIDIA (BDR)", "BDR de empresa de semicondutores; pode ter volatilidade elevada e risco cambial.", "Alto"),
    # FIIs DE TIJOLO
    ("HGLG11", "FII", "Imobiliário / logística (tijolo)", "Pátria Logística", "Fundo imobiliário com imóveis/logística; riscos de vacância, inquilinos, localização, juros e preço da cota.", "Médio/alto"),
    ("XPLG11", "FII", "Imobiliário / logística (tijolo)", "XP Log", "Fundo imobiliário logístico; depende de ocupação, qualidade dos imóveis e contratos.", "Médio/alto"),
    ("XPML11", "FII", "Imobiliário / shoppings (tijolo)", "XP Malls", "Fundo imobiliário de shopping centers; depende de vendas, ocupação, aluguel e consumo.", "Médio/alto"),
    ("VISC11", "FII", "Imobiliário / shoppings (tijolo)", "Vinci Shopping Centers", "Fundo imobiliário de shopping centers; exposto a vacância, vendas e ciclo econômico.", "Médio/alto"),
    ("BTLG11", "FII", "Imobiliário / logística (tijolo)", "BTG Logística", "Fundo imobiliário de imóveis logísticos; riscos de locação, concentração e valor dos imóveis.", "Médio/alto"),
    # FIIs DE PAPEL / RECEBÍVEIS
    ("MXRF11", "FII", "Imobiliário / recebíveis (papel)", "Maxi Renda", "Fundo com exposição a recebíveis imobiliários e outros ativos; há riscos de crédito, indexadores e gestão.", "Médio/alto"),
    ("KNCR11", "FII", "Imobiliário / recebíveis (papel)", "Kinea Rendimentos", "Fundo de recebíveis imobiliários; sensível a crédito, indexadores, inadimplência e juros.", "Médio/alto"),
    ("KNSC11", "FII", "Imobiliário / recebíveis (papel)", "Kinea Securities", "Fundo de recebíveis imobiliários; avaliar risco de crédito, garantias, indexadores e liquidez.", "Médio/alto"),
    ("CPTS11", "FII", "Imobiliário / recebíveis (papel)", "Capitânia Securities", "Fundo imobiliário de recebíveis e outros ativos; sensível a crédito, juros e gestão.", "Médio/alto"),
    # ETFs
    ("BOVA11", "ETF", "Renda variável / Ibovespa", "ETF Ibovespa", "ETF que busca acompanhar o Ibovespa; diversifica em ações, mas permanece exposto à bolsa brasileira.", "Alto"),
    ("IVVB11", "ETF", "Renda variável / S&P 500", "ETF S&P 500", "ETF ligado ao mercado acionário dos EUA; combina risco das ações internacionais e câmbio.", "Alto"),
    ("SMAL11", "ETF", "Renda variável / small caps", "ETF Small Caps", "ETF de empresas menores; pode ter volatilidade e liquidez diferentes das companhias grandes.", "Alto"),
    ("DIVO11", "ETF", "Renda variável / dividendos", "ETF de dividendos", "ETF de ações com estratégia ligada a dividendos; continua sujeito ao risco de bolsa.", "Alto"),
    ("GOLD11", "ETF", "Commodities / ouro", "ETF de ouro", "ETF que busca refletir o preço do ouro em reais; pode oscilar com ouro e câmbio.", "Alto"),
]

COLUNAS = ["ticker", "classe", "setor", "nome", "descricao", "risco_didatico"]
catalogo = pd.DataFrame(ativos, columns=COLUNAS)
catalogo["fonte_catalogo"] = "Catálogo de referência — revisar antes de ampliar"
catalogo["simbolo_yf"] = catalogo["ticker"].apply(lambda x: x + ".SA")
catalogo["tipo_titulo"] = None
catalogo["data_vencimento"] = pd.NaT

# Proxies didáticas: servem apenas para testar o efeito de uma taxa hipotética ligada ao CDI.
proxies = pd.DataFrame([
    {"ticker":"SIM_CDI_100", "classe":"Renda fixa simulada", "setor":"Renda fixa / CDI (hipótese)", "nome":"Cenário hipotético: 100% do CDI", "descricao":"Índice fictício que acompanha 100% da taxa CDI histórica. Não representa CDB, LCI, LCA ou oferta de banco; não inclui tributos, taxas, carência ou risco de emissor.", "risco_didatico":"Baixo na hipótese; não é produto real", "fonte_catalogo":"BCB — proxy matemática", "simbolo_yf":"", "tipo_titulo":None, "data_vencimento":pd.NaT},
    {"ticker":"SIM_CDI_90", "classe":"Renda fixa simulada", "setor":"Renda fixa / CDI (hipótese)", "nome":"Cenário hipotético: 90% do CDI", "descricao":"Índice fictício que acompanha 90% da taxa CDI histórica. Não representa oferta real; não modela tributação, emissor, FGC, carência ou liquidez.", "risco_didatico":"Baixo na hipótese; não é produto real", "fonte_catalogo":"BCB — proxy matemática", "simbolo_yf":"", "tipo_titulo":None, "data_vencimento":pd.NaT},
])
catalogo = pd.concat([catalogo, proxies], ignore_index=True)


URL_CKAN_TESOURO = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show"
ID_CONJUNTO_TESOURO = "taxas-dos-titulos-ofertados-pelo-tesouro-direto"

@st.cache_data(ttl=3600, show_spinner=False)
def baixar_base_tesouro():
    """Baixa a série diária oficial de preços e taxas do Tesouro Transparente."""
    resposta_meta = requests.get(URL_CKAN_TESOURO, params={"id": ID_CONJUNTO_TESOURO}, timeout=30)
    resposta_meta.raise_for_status()
    pacote = resposta_meta.json().get("result", {})
    recursos = pacote.get("resources", [])
    recurso_csv = next((r for r in recursos if str(r.get("format", "")).upper() == "CSV"), None)
    if not recurso_csv or not recurso_csv.get("url"):
        raise RuntimeError("O portal do Tesouro não informou o endereço do arquivo CSV.")
    resposta_csv = requests.get(recurso_csv["url"], timeout=120)
    resposta_csv.raise_for_status()
    bruto = pd.read_csv(
        BytesIO(resposta_csv.content), sep=";", decimal=",", thousands=".",
        encoding="utf-8-sig", low_memory=False
    )
    bruto.columns = [str(c).strip() for c in bruto.columns]
    necessarias = ["Tipo Titulo", "Data Vencimento", "Data Base", "PU Base Manha"]
    faltantes = [c for c in necessarias if c not in bruto.columns]
    if faltantes:
        raise RuntimeError("O CSV do Tesouro mudou de formato. Colunas ausentes: " + ", ".join(faltantes))
    bruto["Data Base"] = pd.to_datetime(bruto["Data Base"], dayfirst=True, errors="coerce")
    bruto["Data Vencimento"] = pd.to_datetime(bruto["Data Vencimento"], dayfirst=True, errors="coerce")
    bruto["PU Base Manha"] = pd.to_numeric(bruto["PU Base Manha"], errors="coerce")
    bruto = bruto.dropna(subset=necessarias).copy()
    bruto = bruto[bruto["PU Base Manha"] > 0]
    return bruto


def adicionar_titulos_tesouro(catalogo_base, df_tesouro):
    if df_tesouro is None or df_tesouro.empty:
        return catalogo_base
    tipos_simples = {"Tesouro Selic", "Tesouro Prefixado", "Tesouro IPCA+"}
    dados = df_tesouro[df_tesouro["Tipo Titulo"].isin(tipos_simples)].copy()
    if dados.empty:
        return catalogo_base
    ultima_data = dados["Data Base"].max()
    dados = dados[dados["Data Base"] == ultima_data]
    prefixos = {"Tesouro Selic":"SELIC", "Tesouro Prefixado":"PREFIXADO", "Tesouro IPCA+":"IPCA"}
    novos = []
    for _, linha in dados.drop_duplicates(["Tipo Titulo", "Data Vencimento"]).iterrows():
        venc = pd.Timestamp(linha["Data Vencimento"])
        tipo = str(linha["Tipo Titulo"])
        novos.append({
            "ticker": f"TD_{prefixos[tipo]}_{venc.strftime('%Y%m%d')}",
            "classe":"Tesouro Direto",
            "setor":f"Título público / {tipo.replace('Tesouro ', '')}",
            "nome":f"{tipo} {venc.year}",
            "descricao":"Título público federal. A série usa o PU Base Manhã oficial (marcação a mercado). O preço pode oscilar antes do vencimento; impostos, custódia, cupons e reinvestimentos não estão integralmente modelados.",
            "risco_didatico":"Varia conforme indexador e prazo",
            "fonte_catalogo":"Tesouro Transparente — arquivo diário oficial",
            "simbolo_yf":"", "tipo_titulo":tipo, "data_vencimento":venc
        })
    if novos:
        catalogo_base = pd.concat([catalogo_base, pd.DataFrame(novos)], ignore_index=True)
        catalogo_base = catalogo_base.drop_duplicates("ticker", keep="first")
    return catalogo_base.reset_index(drop=True)



# Tenta carregar os títulos públicos. Se a fonte estiver indisponível, o restante do app continua funcionando.
df_tesouro = pd.DataFrame()
AVISO_TESOURO = ""
try:
    with st.spinner("Consultando o catálogo oficial do Tesouro Direto..."):
        df_tesouro = baixar_base_tesouro()
    catalogo = adicionar_titulos_tesouro(catalogo, df_tesouro)
except Exception as erro:
    AVISO_TESOURO = str(erro)

ordem_classe = {"Ação":1, "BDR":2, "FII":3, "ETF":4, "Tesouro Direto":5, "Renda fixa simulada":6}
catalogo["ordem"] = catalogo["classe"].map(ordem_classe).fillna(99)
catalogo = catalogo.sort_values(["ordem", "setor", "ticker"]).drop(columns="ordem").reset_index(drop=True)


# ETAPA 5 — funções que consultam o Yahoo Finance, Banco Central e Tesouro Transparente

_CACHE_PRECOS = {}
_CACHE_CDI = None


def normalizar_indice_data(serie):
    serie = pd.Series(serie).copy()
    serie.index = pd.to_datetime(serie.index)
    if getattr(serie.index, "tz", None) is not None:
        serie.index = serie.index.tz_localize(None)
    serie = serie[~serie.index.duplicated(keep="last")].sort_index()
    serie = pd.to_numeric(serie, errors="coerce").dropna()
    return serie


def baixar_cdi_bcb(inicio=DATA_INICIAL, fim=DATA_FINAL):
    """Série 12 do SGS/BCB. O valor diário publicado é percentual; converte para decimal."""
    url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"
    ini = pd.Timestamp(inicio).normalize()
    fim_ts = pd.Timestamp(fim).normalize()
    partes = []
    cursor = ini
    # Consulta em blocos de 8 anos para respeitar limites de janela da API.
    while cursor <= fim_ts:
        fim_bloco = min(cursor + pd.DateOffset(years=8) - pd.Timedelta(days=1), fim_ts)
        parametros = {
            "formato":"json",
            "dataInicial":cursor.strftime("%d/%m/%Y"),
            "dataFinal":fim_bloco.strftime("%d/%m/%Y")
        }
        resposta = requests.get(url, params=parametros, timeout=35)
        resposta.raise_for_status()
        dados = resposta.json()
        if isinstance(dados, list) and dados:
            bloco = pd.DataFrame(dados)
            bloco["data"] = pd.to_datetime(bloco["data"], dayfirst=True, errors="coerce")
            bloco["valor"] = pd.to_numeric(bloco["valor"], errors="coerce")
            bloco = bloco.dropna(subset=["data", "valor"]).set_index("data").sort_index()
            partes.append(bloco["valor"])
        cursor = fim_bloco + pd.Timedelta(days=1)
    if not partes:
        raise RuntimeError("O Banco Central não retornou observações do CDI no período solicitado.")
    cdi_percentual = pd.concat(partes).sort_index()
    cdi_percentual = cdi_percentual[~cdi_percentual.index.duplicated(keep="last")]
    cdi_decimal = cdi_percentual / 100.0
    cdi_decimal.name = "CDI"
    return cdi_decimal


def baixar_serie_yahoo(ticker, inicio=DATA_INICIAL, fim=DATA_FINAL):
    """Baixa preços ajustados para dividendos e eventos corporativos, quando a fonte oferece."""
    simbolo = ticker if ticker.startswith("^") or ticker.endswith(".SA") else ticker + ".SA"
    cache_key = (simbolo, str(inicio), str(fim))
    if cache_key in _CACHE_PRECOS:
        return _CACHE_PRECOS[cache_key].copy()

    fim_exclusivo = (pd.Timestamp(fim) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    historico = yf.Ticker(simbolo).history(
        start=str(inicio), end=fim_exclusivo, interval="1d", auto_adjust=True,
        actions=False, timeout=30
    )
    if historico is None or historico.empty or "Close" not in historico.columns:
        raise RuntimeError(f"Yahoo Finance não encontrou histórico diário para {ticker} ({simbolo}).")
    serie = normalizar_indice_data(historico["Close"])
    serie = serie[serie > 0]
    if len(serie) < 30:
        raise RuntimeError(f"Histórico insuficiente para {ticker}: apenas {len(serie)} pregões disponíveis.")
    serie.name = ticker
    _CACHE_PRECOS[cache_key] = serie.copy()
    return serie


def baixar_serie_tesouro(codigo_titulo, inicio=DATA_INICIAL, fim=DATA_FINAL):
    """Retorna preço PU Base Manhã do título selecionado, a partir do CSV oficial."""
    if df_tesouro.empty:
        raise RuntimeError("A base oficial do Tesouro não está disponível nesta sessão.")
    info = catalogo.loc[catalogo["ticker"] == codigo_titulo]
    if info.empty:
        raise RuntimeError(f"O título {codigo_titulo} não está no catálogo atual.")
    tipo = info.iloc[0]["tipo_titulo"]
    venc = pd.Timestamp(info.iloc[0]["data_vencimento"])
    df = df_tesouro[
        (df_tesouro["Tipo Titulo"] == tipo) &
        (df_tesouro["Data Vencimento"].dt.date == venc.date())
    ].copy()
    df = df[(df["Data Base"] >= pd.Timestamp(inicio)) & (df["Data Base"] <= pd.Timestamp(fim))]
    df = df.dropna(subset=["PU Base Manha"]).sort_values("Data Base")
    serie = df.drop_duplicates("Data Base", keep="last").set_index("Data Base")["PU Base Manha"]
    serie = normalizar_indice_data(serie)
    serie = serie[serie > 0]
    if len(serie) < 30:
        raise RuntimeError(f"O título {info.iloc[0]['nome']} tem apenas {len(serie)} preços históricos úteis no período.")
    serie.name = codigo_titulo
    return serie


def baixar_historico_ativo(ticker, inicio=DATA_INICIAL, fim=DATA_FINAL, cdi=None):
    info = catalogo.loc[catalogo["ticker"] == ticker]
    if info.empty:
        raise RuntimeError(f"Ativo não encontrado no catálogo: {ticker}")
    linha = info.iloc[0]
    classe = linha["classe"]

    if ticker.startswith("TD_"):
        return baixar_serie_tesouro(ticker, inicio, fim), "Tesouro Transparente — PU Base Manhã"
    if ticker == "SIM_CDI_100" or ticker == "SIM_CDI_90":
        if cdi is None or cdi.empty:
            raise RuntimeError("A série CDI do Banco Central é necessária para essa simulação hipotética.")
        fator = 1.0 if ticker == "SIM_CDI_100" else 0.90
        indice = 100.0 * (1.0 + cdi * fator).cumprod()
        indice.name = ticker
        return indice, f"Banco Central — CDI diário x {fator:.0%} (hipótese didática)"

    serie = baixar_serie_yahoo(ticker, inicio, fim)
    return serie, "Yahoo Finance / yfinance — fechamento ajustado"

print("Conectores configurados. Nenhuma chave de API foi solicitada.")

# ETAPA 6 — alocação, métricas e simulação histórica

def interpretar_alocacao(ativos_escolhidos, texto_pesos):
    ativos_escolhidos = list(dict.fromkeys(ativos_escolhidos))
    if not ativos_escolhidos:
        raise ValueError("Selecione pelo menos um investimento no catálogo.")
    if not str(texto_pesos).strip():
        return pd.Series(1.0 / len(ativos_escolhidos), index=ativos_escolhidos, name="peso")

    pesos = {}
    for linha in str(texto_pesos).replace(";", "\n").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        if "=" not in linha:
            raise ValueError("Use o formato TICKER=percentual, um investimento por linha. Exemplo: PETR4=25")
        ticker, valor = linha.split("=", 1)
        ticker = ticker.strip().upper()
        try:
            valor = float(valor.strip().replace("%", "").replace(",", "."))
        except Exception:
            raise ValueError(f"Percentual inválido na linha: {linha}")
        if ticker not in ativos_escolhidos:
            raise ValueError(f"O ativo {ticker} não está entre os selecionados.")
        if ticker in pesos:
            raise ValueError(f"O ativo {ticker} apareceu mais de uma vez nos percentuais.")
        pesos[ticker] = valor / 100.0

    faltam = [a for a in ativos_escolhidos if a not in pesos]
    if faltam:
        raise ValueError("Informe o percentual dos ativos selecionados que faltam: " + ", ".join(faltam))
    resultado = pd.Series(pesos, dtype=float).reindex(ativos_escolhidos)
    if (resultado < 0).any() or (resultado > 1).any():
        raise ValueError("Cada percentual precisa ficar entre 0% e 100%.")
    if not np.isclose(resultado.sum(), 1.0, atol=0.001):
        raise ValueError(f"A soma precisa ser 100%. A soma informada foi {resultado.sum():.2%}.")
    return resultado / resultado.sum()


def calcular_metricas(retornos):
    r = pd.Series(retornos).dropna().astype(float)
    if len(r) < 2:
        return {"Observações":len(r), "Retorno acumulado":np.nan, "Retorno anualizado":np.nan,
                "Volatilidade anualizada":np.nan, "Sharpe simplificado (RF=0)":np.nan, "Drawdown máximo":np.nan}
    curva = (1 + r).cumprod()
    total = curva.iloc[-1] - 1
    anual = curva.iloc[-1] ** (252 / len(r)) - 1 if curva.iloc[-1] > 0 else np.nan
    vol = r.std(ddof=1) * np.sqrt(252)
    sharpe = (r.mean() / r.std(ddof=1) * np.sqrt(252)) if r.std(ddof=1) > 0 else np.nan
    drawdown = (curva / curva.cummax() - 1).min()
    return {"Observações":len(r), "Retorno acumulado":total, "Retorno anualizado":anual,
            "Volatilidade anualizada":vol, "Sharpe simplificado (RF=0)":sharpe, "Drawdown máximo":drawdown}


def calcular_retorno_carteira(retornos_ativos, pesos_alvo, rebalanceamento="Mensal"):
    r = retornos_ativos[list(pesos_alvo.index)].dropna(how="any").copy()
    valores = pesos_alvo.astype(float).copy()
    resultados = []
    mes_anterior = None
    for data, linha in r.iterrows():
        mes_atual = (data.year, data.month)
        if str(rebalanceamento).lower().startswith("mens") and mes_anterior is not None and mes_atual != mes_anterior:
            valores = valores.sum() * pesos_alvo
        total_antes = valores.sum()
        valores = valores * (1 + linha.astype(float))
        total_depois = valores.sum()
        resultados.append((data, total_depois / total_antes - 1 if total_antes else 0.0))
        mes_anterior = mes_atual
    return pd.Series(dict(resultados), name="Carteira escolhida").sort_index()


def obter_janela(retornos, anos):
    tamanho = int(252 * anos)
    if len(retornos) < tamanho:
        return None
    return retornos.iloc[-tamanho:]


def rodar_monte_carlo(retornos, capital, anos=(1,3,5), cenarios=500, seed=21):
    r = pd.Series(retornos).dropna().to_numpy(dtype=float)
    if len(r) < 60:
        return pd.DataFrame(), "Não foi feito o cenário estatístico: histórico comum inferior a 60 pregões."
    rng = np.random.default_rng(seed)
    saida = []
    for ano in anos:
        dias = 252 * ano
        amostras = rng.choice(r, size=(cenarios, dias), replace=True)
        finais = capital * np.prod(1 + amostras, axis=1)
        saida.append({"Horizonte":f"{ano} ano(s)", "Cenário inferior (P5)":np.percentile(finais,5),
                      "Mediana dos cenários":np.percentile(finais,50), "Cenário superior (P95)":np.percentile(finais,95),
                      "Frequência abaixo do capital inicial":np.mean(finais < capital)})
    nota = "Cenários hipotéticos por reamostragem de retornos passados; não são previsão nem promessa de rentabilidade."
    return pd.DataFrame(saida), nota

print("Cálculos básicos prontos.")

# ETAPA 7 — sazonalidade, diagnóstico e alternativas para revisar

def analisar_sazonalidade(precos, ticker):
    mensal = precos.resample(pd.offsets.MonthEnd()).last().pct_change(fill_method=None).dropna()
    if mensal.empty:
        return pd.DataFrame()
    tabela = mensal.to_frame("retorno").assign(mes=lambda x:x.index.month).groupby("mes")["retorno"].agg(
        media="mean", mediana="median", frequencia_positiva=lambda x:(x>0).mean(), observacoes="count")
    tabela.insert(0, "Ativo", ticker)
    return tabela.reset_index()


def classificar_ativo(m):
    r1, r3 = m.get("Retorno 1 ano", np.nan), m.get("Retorno 3 anos", np.nan)
    vol, dd = m.get("Volatilidade anualizada", np.nan), m.get("Drawdown máximo", np.nan)
    if pd.isna(r1):
        return "Dados insuficientes", "O histórico não cobre aproximadamente um ano; não há base suficiente para uma triagem de 1 ano."
    alertas = []
    if r1 < 0: alertas.append("retorno acumulado de 1 ano negativo")
    if pd.notna(r3) and r3 < 0: alertas.append("retorno acumulado de 3 anos negativo")
    if pd.notna(vol) and vol > .30: alertas.append("volatilidade anualizada acima de 30%")
    if pd.notna(dd) and dd < -.30: alertas.append("drawdown histórico pior que -30%")
    risco_alto = (pd.notna(vol) and vol > .45) or (pd.notna(dd) and dd < -.40)
    if len(alertas) >= 2 or risco_alto:
        return "Atenção — revisar", "Indicadores observados: " + "; ".join(alertas or ["risco histórico elevado"]) + "."
    if r1 >= 0 and (pd.isna(r3) or r3 >= 0) and (pd.isna(vol) or vol <= .30) and (pd.isna(dd) or dd >= -.30):
        return "Histórico relativamente favorável", "Retorno histórico de 1 ano não negativo e indicadores disponíveis dentro dos limites didáticos. Isso não significa que o preço continuará subindo."
    return "Sinais mistos — avaliar", "Os indicadores não formam um conjunto claramente favorável nem acionam alertas fortes. Compare outros períodos, risco e diversificação."


def construir_diagnostico(ativos_escolhidos, pesos, capital, retornos):
    linhas = []
    for ticker in ativos_escolhidos:
        info = catalogo.loc[catalogo["ticker"] == ticker].iloc[0]
        r = retornos[ticker]
        m = calcular_metricas(r)
        j1, j3, j5 = (obter_janela(r, a) for a in (1,3,5))
        m["Retorno 1 ano"] = calcular_metricas(j1)["Retorno acumulado"] if j1 is not None else np.nan
        m["Retorno 3 anos"] = calcular_metricas(j3)["Retorno acumulado"] if j3 is not None else np.nan
        m["Retorno 5 anos"] = calcular_metricas(j5)["Retorno acumulado"] if j5 is not None else np.nan
        sinal, motivo = classificar_ativo(m)
        linhas.append({
            "Ticker":ticker, "Investimento":info["nome"], "Classe":info["classe"], "Setor":info["setor"],
            "Participação":pesos[ticker], "Valor virtual":capital*pesos[ticker], "Risco didático":info["risco_didatico"],
            "Leitura histórica":sinal, "Justificativa":motivo, "Retorno 1 ano":m["Retorno 1 ano"],
            "Retorno 3 anos":m["Retorno 3 anos"], "Retorno 5 anos":m["Retorno 5 anos"],
            "Volatilidade anualizada":m["Volatilidade anualizada"], "Drawdown máximo":m["Drawdown máximo"],
            "Descrição":info["descricao"]
        })
    return pd.DataFrame(linhas)


def gerar_alertas(diagnostico):
    alertas = []
    if (diagnostico["Participação"] > .35).any():
        ativos = diagnostico.loc[diagnostico["Participação"] > .35, "Ticker"].tolist()
        alertas.append("Concentração: mais de 35% está em " + ", ".join(ativos) + ". Compare uma distribuição menos concentrada.")
    setor = diagnostico.groupby("Setor")["Participação"].sum().sort_values(ascending=False)
    if len(setor) and setor.iloc[0] > .50:
        alertas.append(f"Concentração setorial: {setor.index[0]} representa {setor.iloc[0]:.1%} da carteira.")
    classes = diagnostico.groupby("Classe")["Participação"].sum()
    if len(classes) == 1:
        alertas.append("A carteira está concentrada em uma única classe. Considere comparar uma composição com outras classes de ativos.")
    for _, linha in diagnostico.iterrows():
        if linha["Leitura histórica"] == "Atenção — revisar":
            alertas.append(f"{linha['Ticker']}: {linha['Justificativa']}")
        if linha["Leitura histórica"] == "Dados insuficientes":
            alertas.append(f"{linha['Ticker']}: não há histórico suficiente para uma triagem confiável.")
    if not alertas:
        alertas.append("Nenhum alerta foi acionado pelos limites didáticos. Isso não significa ausência de risco.")
    return alertas


def alternativas_para_estudo(ticker, limite=5):
    info = catalogo.loc[catalogo["ticker"] == ticker]
    if info.empty:
        return pd.DataFrame()
    classe = info.iloc[0]["classe"]
    return catalogo[(catalogo["classe"] == classe) & (catalogo["ticker"] != ticker)][
        ["ticker", "nome", "setor", "risco_didatico"]].head(limite)

print("Diagnóstico explicável carregado.")

# ETAPA 8 — motor principal: coleta dados e simula a carteira escolhida

def executar_simulacao(ativos_escolhidos, capital, texto_pesos, rebalanceamento="Mensal"):
    ativos_escolhidos = list(dict.fromkeys([str(x).strip().upper() for x in ativos_escolhidos if str(x).strip()]))
    if not ativos_escolhidos:
        raise ValueError("Selecione pelo menos um investimento no catálogo.")
    capital = float(capital)
    if not np.isfinite(capital) or capital <= 0:
        raise ValueError("Informe um capital virtual maior que zero.")
    desconhecidos = [x for x in ativos_escolhidos if x not in set(catalogo["ticker"])]
    if desconhecidos:
        raise ValueError("Estes ativos não estão no catálogo: " + ", ".join(desconhecidos))
    pesos = interpretar_alocacao(ativos_escolhidos, texto_pesos)

    print("1/4 — Consultando CDI no Banco Central...")
    cdi = None
    try:
        cdi = baixar_cdi_bcb(DATA_INICIAL, DATA_FINAL)
    except Exception as erro:
        precisa_cdi = any(a.startswith("SIM_CDI_") for a in ativos_escolhidos)
        if precisa_cdi:
            raise RuntimeError("A série CDI é necessária para o ativo hipotético selecionado, mas o Banco Central não respondeu. Tente novamente ou retire esse ativo. Detalhe: " + str(erro)[:250])
        print("Aviso: CDI indisponível; a comparação com CDI será omitida. Detalhe:", str(erro)[:180])

    historicos, fontes, falhas = {}, {}, []
    print("2/4 — Coletando os investimentos escolhidos...")
    for i, ativo in enumerate(ativos_escolhidos, start=1):
        try:
            serie, fonte = baixar_historico_ativo(ativo, DATA_INICIAL, DATA_FINAL, cdi)
            historicos[ativo] = serie
            fontes[ativo] = fonte
            print(f"   {i}/{len(ativos_escolhidos)} — {ativo}: {len(serie)} observações")
        except Exception as erro:
            falhas.append(f"{ativo}: {str(erro)}")
        time.sleep(0.15)
    if falhas:
        texto = "\n".join("• " + x for x in falhas)
        raise RuntimeError("Não consegui obter dados para todos os ativos selecionados. Para manter a composição correta, a simulação foi interrompida. Desmarque os itens abaixo ou tente novamente:\n" + texto)

    precos = pd.concat(historicos, axis=1).sort_index().apply(pd.to_numeric, errors="coerce")
    # Só usa dias em que todos os ativos selecionados têm observação. Não preenche preços ausentes.
    precos = precos.dropna(how="any")
    retornos = precos.pct_change(fill_method=None).dropna(how="any")
    if len(retornos) < 60:
        raise RuntimeError(f"Há somente {len(retornos)} dias em comum entre os ativos. Escolha ativos com histórico mais completo.")

    print("3/4 — Calculando a carteira, os indicadores e os benchmarks...")
    retorno_carteira = calcular_retorno_carteira(retornos, pesos, rebalanceamento)
    patrimonio = capital * (1 + retorno_carteira).cumprod()
    comparacao = pd.DataFrame({"Carteira escolhida":retorno_carteira})

    try:
        ibov = baixar_serie_yahoo(SIMBOLO_IBOV, DATA_INICIAL, DATA_FINAL)
        retorno_ibov = ibov.pct_change(fill_method=None).reindex(retorno_carteira.index)
        comparacao["Ibovespa"] = retorno_ibov
        fontes["Ibovespa"] = "Yahoo Finance — ^BVSP"
    except Exception as erro:
        print("Aviso: Ibovespa não disponível nesta execução:", str(erro)[:180])
    if cdi is not None:
        comparacao["CDI"] = cdi.reindex(retorno_carteira.index)
        fontes["CDI"] = "Banco Central — SGS série 12"
    comparacao = comparacao.dropna(how="any")
    metricas_comparacao = pd.DataFrame({nome:calcular_metricas(comparacao[nome]) for nome in comparacao.columns}).T if not comparacao.empty else pd.DataFrame()

    metricas_individuais = {col:calcular_metricas(retornos[col]) for col in retornos.columns}
    linhas_horizonte = []
    for anos in (1,3,5):
        janela = obter_janela(retorno_carteira, anos)
        if janela is None:
            linhas_horizonte.append({"Horizonte":f"{anos} ano(s)", "Situação":"Histórico insuficiente", "Pregões disponíveis":len(retorno_carteira)})
        else:
            linhas_horizonte.append({"Horizonte":f"{anos} ano(s)", "Situação":"Calculado", **calcular_metricas(janela)})
    tabela_horizontes = pd.DataFrame(linhas_horizonte)

    diagnostico = construir_diagnostico(ativos_escolhidos, pesos, capital, retornos)
    alertas = gerar_alertas(diagnostico)
    mensal = []
    for ativo in ativos_escolhidos:
        tabela_mes = analisar_sazonalidade(precos[ativo], ativo)
        if not tabela_mes.empty:
            mensal.append(tabela_mes)
    sazonalidade = pd.concat(mensal, ignore_index=True) if mensal else pd.DataFrame()

    monte_carlo, nota_mc = rodar_monte_carlo(retorno_carteira, capital)
    correlacao = retornos.corr()
    pesos_classe = diagnostico.groupby("Classe")["Participação"].sum().sort_values(ascending=False)
    pesos_setor = diagnostico.groupby("Setor")["Participação"].sum().sort_values(ascending=False)

    print("4/4 — Simulação concluída.")
    return {
        "capital":capital, "pesos":pesos, "precos":precos, "retornos_ativos":retornos,
        "retorno_carteira":retorno_carteira, "patrimonio":patrimonio, "comparacao":comparacao,
        "horizontes":tabela_horizontes, "metricas_comparacao":metricas_comparacao, "diagnostico":diagnostico, "alertas":alertas,
        "sazonalidade":sazonalidade, "monte_carlo":monte_carlo, "nota_monte_carlo":nota_mc,
        "correlacao":correlacao, "pesos_classe":pesos_classe, "pesos_setor":pesos_setor,
        "fontes":fontes, "rebalanceamento":rebalanceamento
    }

print("Motor da simulação pronto. Ele só consulta o mercado depois que você clicar no painel.")

# ─────────────────────────────────────────────────────────────────────────────
# Interface visual
# ─────────────────────────────────────────────────────────────────────────────
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BANNER = BASE_DIR / "assets" / "carteira_banner.png"
if BANNER.exists():
    st.image(str(BANNER), use_container_width=True)
else:
    st.markdown("# 📈 Carteira Inteligente")

st.markdown("""
<div style="padding: 4px 2px 18px 2px;">
  <h1 style="color:#102b4b;margin-bottom:4px;">Sua carteira. Suas escolhas. Uma simulação completa.</h1>
  <p style="font-size:1.04rem;max-width:1000px;">
  A Carteira Inteligente é um simulador educacional: você começa com dinheiro fictício,
  escolhe os investimentos e define quanto deseja distribuir em cada um. O sistema consulta
  dados históricos disponíveis, calcula indicadores, mostra gráficos e explica pontos de atenção
  para diferentes horizontes de tempo. Nenhuma operação real é realizada.
  </p>
</div>
""", unsafe_allow_html=True)

with st.expander("Como usar o simulador", expanded=False):
    st.markdown("""
    1. Defina o valor da carteira virtual (o padrão é **R$ 30.000,00**).
    2. Filtre o catálogo por classe e setor e selecione os ativos que deseja estudar.
    3. Escolha divisão igualitária ou informe o percentual de cada ativo (a soma deve ser 100%).
    4. Clique em **Simular minha carteira**.
    5. Veja a curva histórica, a distribuição por classe/setor/ativo, o diagnóstico e os alertas.

    **Importante:** recomendações são triagens estatísticas baseadas no passado, não previsões nem ordens de compra e venda.
    """)

if AVISO_TESOURO:
    st.warning("Não foi possível carregar o catálogo do Tesouro nesta sessão. Os demais ativos continuam disponíveis. Detalhe técnico: " + AVISO_TESOURO[:300])

# Sidebar: parâmetros básicos
st.sidebar.markdown("# ⚙️ Configurações")
capital = st.sidebar.number_input(
    "Capital virtual (R$)", min_value=100.0, max_value=10_000_000.0,
    value=float(CAPITAL_PADRAO), step=500.0, help="É dinheiro fictício. Nenhum depósito ou pagamento é realizado."
)
anos_historico = st.sidebar.slider(
    "Período histórico para análise (anos)", min_value=1, max_value=15, value=7,
    help="O simulador tentará consultar até esse número de anos, conforme a disponibilidade das fontes."
)
rebalanceamento_label = st.sidebar.selectbox(
    "Regra de rebalanceamento", ["Rebalancear mensalmente", "Não rebalancear"], index=0
)
rebalanceamento = "Mensal" if rebalanceamento_label == "Rebalancear mensalmente" else "Nunca"

# Catálogo / filtros
st.markdown("## 1. Escolha seus investimentos")
classes_disponiveis = sorted(catalogo["classe"].dropna().unique().tolist())
colf1, colf2 = st.columns([1, 1])
with colf1:
    classes_filtro = st.multiselect("Filtrar por classe", classes_disponiveis, default=classes_disponiveis)
with colf2:
    termo = st.text_input("Buscar por código, empresa ou setor", placeholder="Ex.: PETR4, bancos, logística...")

catalogo_exibicao = catalogo[catalogo["classe"].isin(classes_filtro)].copy()
if termo.strip():
    mascara = catalogo_exibicao[["ticker", "nome", "setor", "descricao"]].fillna("").astype(str).agg(" ".join, axis=1).str.casefold().str.contains(re.escape(termo.strip().casefold()), regex=True)
    catalogo_exibicao = catalogo_exibicao[mascara]

colA, colB = st.columns([1.15, 1])
with colA:
    st.caption(f"{len(catalogo_exibicao)} opções no catálogo exibido. A lista é inicial e não representa todos os ativos do mercado.")
    st.dataframe(
        catalogo_exibicao[["ticker", "classe", "nome", "setor", "risco_didatico"]].rename(columns={
            "ticker":"Código", "classe":"Classe", "nome":"Nome", "setor":"Setor / estratégia", "risco_didatico":"Risco didático"
        }),
        use_container_width=True, hide_index=True, height=360
    )
with colB:
    opcoes = catalogo_exibicao["ticker"].tolist()
    escolhidos = st.multiselect(
        "Selecione os investimentos", options=opcoes,
        format_func=lambda ticker: f"{ticker} — {catalogo.loc[catalogo['ticker'] == ticker, 'nome'].iloc[0]}",
        help="Você pode selecionar vários ativos. O simulador só consulta os escolhidos quando clicar no botão."
    )
    if escolhidos:
        detalhes = catalogo[catalogo["ticker"].isin(escolhidos)][["ticker", "nome", "classe", "setor", "risco_didatico", "descricao", "fonte_catalogo"]]
        with st.expander("Ver descrição e características dos selecionados", expanded=True):
            for _, linha in detalhes.iterrows():
                st.markdown(f"**{linha['ticker']} — {linha['nome']}**  \n{linha['classe']} · {linha['setor']} · Risco didático: {linha['risco_didatico']}")
                st.write(linha["descricao"])
                st.caption(f"Catálogo: {linha['fonte_catalogo']}")

st.markdown("## 2. Distribua o capital virtual")
if not escolhidos:
    st.info("Selecione pelo menos um investimento para configurar a distribuição.")
    divisao_igual = True
    pesos_personalizados = {}
else:
    divisao_igual = st.radio(
        "Como deseja dividir o capital?", ["Dividir igualmente", "Definir percentual de cada ativo"],
        horizontal=True, index=0
    ) == "Dividir igualmente"
    pesos_personalizados = {}
    if divisao_igual:
        pct = 100 / len(escolhidos)
        st.info("Cada investimento receberá aproximadamente " + f"{pct:.2f}%" + " do capital virtual.")
    else:
        st.caption("Informe os percentuais. A soma de todos precisa ser exatamente 100%.")
        cols = st.columns(min(3, max(1, len(escolhidos))))
        for idx, ticker in enumerate(escolhidos):
            with cols[idx % len(cols)]:
                pesos_personalizados[ticker] = st.number_input(
                    f"{ticker} (%)", min_value=0.0, max_value=100.0,
                    value=round(100 / len(escolhidos), 2), step=1.0, key=f"peso_{ticker}"
                )
        soma_pesos = sum(pesos_personalizados.values())
        if not np.isclose(soma_pesos, 100.0, atol=0.05):
            st.warning(f"A distribuição está em {soma_pesos:.2f}%. Ajuste para totalizar 100% antes de simular.")

texto_pesos = ""
if escolhidos and not divisao_igual:
    texto_pesos = "\n".join(f"{ticker}={valor}" for ticker, valor in pesos_personalizados.items())

st.markdown("## 3. Execute a simulação")
st.caption(f"Capital virtual: R$ {capital:,.2f}. Período histórico solicitado: até {anos_historico} anos. O resultado depende da disponibilidade de dados para cada ativo.")

pode_simular = bool(escolhidos) and (divisao_igual or np.isclose(sum(pesos_personalizados.values()), 100.0, atol=0.05))
if st.button("📊  SIMULAR MINHA CARTEIRA", type="primary", use_container_width=True, disabled=not pode_simular):
    DATA_FINAL = pd.Timestamp.today().normalize().strftime("%Y-%m-%d")
    DATA_INICIAL = (pd.Timestamp.today().normalize() - pd.DateOffset(years=int(anos_historico))).strftime("%Y-%m-%d")
    with st.spinner("Consultando as fontes públicas e calculando sua carteira. Isso pode levar alguns minutos..."):
        try:
            resultado = executar_simulacao(escolhidos, capital, texto_pesos, rebalanceamento)
            st.session_state["resultado_carteira"] = resultado
            st.session_state["ativos_resultado"] = list(escolhidos)
            st.session_state["data_inicio_resultado"] = DATA_INICIAL
            st.session_state["data_fim_resultado"] = DATA_FINAL
            st.success("Simulação concluída!")
        except Exception as erro:
            st.error("Não foi possível concluir a simulação.")
            st.exception(erro)
            st.info("Dica: confira se todos os ativos têm histórico disponível e se a fonte está respondendo. Você pode retirar um ativo sem histórico e tentar novamente.")

# ─────────────────────────────────────────────────────────────────────────────
# Resultados armazenados na sessão
# ─────────────────────────────────────────────────────────────────────────────
res = st.session_state.get("resultado_carteira")
if res is not None:
    st.divider()
    st.markdown("# Resultado da sua carteira")
    st.caption("Janela consultada: " + st.session_state.get("data_inicio_resultado", "") + " a " + st.session_state.get("data_fim_resultado", ""))
    final = float(res["patrimonio"].iloc[-1]) if not res["patrimonio"].empty else float(res["capital"])
    retorno_total = final / float(res["capital"]) - 1
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Capital inicial", f"R$ {res['capital']:,.2f}")
    m2.metric("Patrimônio final simulado", f"R$ {final:,.2f}", f"{retorno_total:.2%}")
    m3.metric("Ativos selecionados", str(len(res["pesos"])))
    m4.metric("Pregões simulados", f"{len(res['retorno_carteira']):,}")

    st.markdown("## Evolução histórica do patrimônio")
    curva_fig = go.Figure()
    patrimonio = res["patrimonio"].copy()
    if not patrimonio.empty:
        x0 = patrimonio.index[0] - pd.Timedelta(days=1)
        curva_fig.add_trace(go.Scatter(x=[x0] + list(patrimonio.index), y=[res["capital"]] + list(patrimonio.values), mode="lines", name="Sua carteira", line=dict(width=3, color="#17385e")))
    if not res["comparacao"].empty:
        for nome in res["comparacao"].columns:
            serie = res["comparacao"][nome].dropna()
            if len(serie) > 1:
                curva = res["capital"] * (1 + serie).cumprod()
                x0 = curva.index[0] - pd.Timedelta(days=1)
                curva_fig.add_trace(go.Scatter(x=[x0] + list(curva.index), y=[res["capital"]] + list(curva.values), mode="lines", name=nome))
    curva_fig.update_layout(height=430, margin=dict(l=10,r=10,t=35,b=10), yaxis_title="Patrimônio virtual (R$)", xaxis_title="Data", hovermode="x unified", legend_title="Série")
    st.plotly_chart(curva_fig, use_container_width=True)

    st.markdown("## Como o dinheiro foi distribuído")
    g1, g2, g3 = st.columns(3)
    with g1:
        fig = px.pie(values=res["pesos_classe"].values, names=res["pesos_classe"].index, hole=.55, title="Por classe")
        st.plotly_chart(fig, use_container_width=True)
    with g2:
        fig = px.pie(values=res["pesos_setor"].values, names=res["pesos_setor"].index, hole=.55, title="Por setor / estratégia")
        st.plotly_chart(fig, use_container_width=True)
    with g3:
        fig = px.pie(values=res["pesos"].values, names=res["pesos"].index, hole=.55, title="Por ativo")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("## Valores destinados a cada investimento")
    tabela_dist = res["diagnostico"][["Ticker", "Investimento", "Classe", "Setor", "Participação", "Valor virtual", "Risco didático"]].copy()
    st.dataframe(
        tabela_dist.style.format({"Participação":"{:.1%}", "Valor virtual":"R$ {:,.2f}"}),
        use_container_width=True, hide_index=True
    )
    valores = (res["pesos"] * res["capital"]).sort_values(ascending=True)
    barra = px.bar(x=valores.values, y=valores.index, orientation="h", labels={"x":"Valor virtual (R$)", "y":"Ativo"}, title="Distribuição do capital por ativo")
    st.plotly_chart(barra, use_container_width=True)

    st.markdown("## Diagnóstico dos investimentos escolhidos")
    st.caption("A classificação é uma triagem baseada em dados históricos. Não é previsão, garantia de lucro ou recomendação personalizada de compra/venda.")
    diag_cols = ["Ticker", "Investimento", "Classe", "Setor", "Leitura histórica", "Justificativa", "Retorno 1 ano", "Retorno 3 anos", "Retorno 5 anos", "Volatilidade anualizada", "Drawdown máximo"]
    diag = res["diagnostico"][diag_cols].copy()
    st.dataframe(diag, use_container_width=True, hide_index=True)

    with st.expander("Entenda cada recomendação", expanded=True):
        for _, linha in res["diagnostico"].iterrows():
            st.markdown(f"**{linha['Ticker']} — {linha['Investimento']}: {linha['Leitura histórica']}**")
            st.write(linha["Justificativa"])

    st.markdown("## Curto, médio e longo prazo")
    st.caption("Referência aproximada: curto prazo = 1 ano; médio prazo = 3 anos; longo prazo = 5 anos. Sem histórico comum suficiente, o sistema não completa os dados artificialmente.")
    st.dataframe(res["horizontes"], use_container_width=True, hide_index=True)

    st.markdown("## Comparação com referências de mercado")
    if not res["metricas_comparacao"].empty:
        st.dataframe(res["metricas_comparacao"], use_container_width=True)
    else:
        st.info("Não foi possível alinhar benchmarks com o período selecionado nesta simulação.")

    st.markdown("## Alertas para revisar a composição")
    for alerta in res["alertas"]:
        st.warning(alerta)

    st.markdown("## Sazonalidade — exemplo: dezembro / Natal")
    if res["sazonalidade"].empty:
        st.info("Não há observações mensais suficientes para análise sazonal.")
    else:
        nomes_meses = {1:"Janeiro",2:"Fevereiro",3:"Março",4:"Abril",5:"Maio",6:"Junho",7:"Julho",8:"Agosto",9:"Setembro",10:"Outubro",11:"Novembro",12:"Dezembro"}
        saz = res["sazonalidade"].copy()
        saz["Mês"] = saz["mes"].map(nomes_meses)
        st.dataframe(saz.rename(columns={"Ativo":"Ativo", "media":"Retorno médio", "mediana":"Mediana", "frequencia_positiva":"Frequência positiva", "observacoes":"Observações"}), use_container_width=True, hide_index=True)
        st.caption("A estatística de dezembro descreve o histórico observado; não demonstra que o Natal causou alta e não prevê o próximo período.")

    st.markdown("## Cenários hipotéticos")
    st.caption(res["nota_monte_carlo"])
    if not res["monte_carlo"].empty:
        st.dataframe(res["monte_carlo"], use_container_width=True, hide_index=True)

    with st.expander("Fontes, correlação e limitações"):
        st.write("**Fontes consultadas nesta simulação:**")
        for nome, fonte in res["fontes"].items():
            st.write(f"- {nome}: {fonte}")
        st.write("**Correlação histórica entre os ativos:**")
        st.dataframe(res["correlacao"], use_container_width=True)
        st.markdown("""
        - Yahoo Finance/yfinance é uma fonte de consulta não oficial; dados podem faltar, atrasar ou sofrer alterações.
        - O CDI vem da série diária 12 do Banco Central. A proxy de 90% ou 100% do CDI é hipotética e não representa CDB, LCI ou LCA.
        - O Tesouro usa preços unitários oficiais de marcação a mercado. O cálculo não modela integralmente impostos, custódia, cupons e reinvestimento.
        - Custos, spreads, tributação, liquidez e eventos específicos podem não estar integralmente refletidos.
        - Rentabilidade passada não garante rentabilidade futura. O simulador não envia ordens e não movimenta dinheiro real.
        """)

    # Downloads
    st.markdown("## Baixar os resultados")
    csv_diag = res["diagnostico"].to_csv(index=False).encode("utf-8-sig")
    csv_curve = res["patrimonio"].to_frame("patrimonio_virtual_R$").to_csv(index=True).encode("utf-8-sig")
    csv_horiz = res["horizontes"].to_csv(index=False).encode("utf-8-sig")
    dl1, dl2, dl3 = st.columns(3)
    with dl1:
        st.download_button("Baixar diagnóstico (CSV)", csv_diag, "carteira_diagnostico.csv", "text/csv", use_container_width=True)
    with dl2:
        st.download_button("Baixar evolução (CSV)", csv_curve, "carteira_evolucao.csv", "text/csv", use_container_width=True)
    with dl3:
        st.download_button("Baixar horizontes (CSV)", csv_horiz, "carteira_horizontes.csv", "text/csv", use_container_width=True)

st.divider()
st.caption("Carteira Inteligente · Simulação educacional · Nenhuma operação financeira real é realizada. Os resultados dependem da qualidade e disponibilidade das fontes consultadas.")
