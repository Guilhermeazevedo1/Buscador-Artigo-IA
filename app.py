import streamlit as st
import requests
import os
from dotenv import load_dotenv
import google.generativeai as genai
from datetime import datetime, timedelta

# ── Configuração inicial ──────────────────────────────────────────────────────
load_dotenv()
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# ── Queries acadêmicas sobre Test Smells ─────────────────────────────────────
# Separadas por tema para cobrir diferentes ângulos de pesquisa.
# Focadas em plataformas acadêmicas: ACM, IEEE, arXiv, Springer, etc.

QUERIES_EN = [
    'test smells detection software testing research paper',
    'test smells refactoring automated tools empirical study',
    'test smells machine learning classification detection',
    'test code quality flaky tests assertion roulette lazy test',
    'test smells impact maintainability software quality study',
    'test smells taxonomy survey systematic review',
]

# Domínios acadêmicos preferidos (Tavily vai priorizar a web, mas esses tendem a aparecer)
ACADEMIC_DOMAINS = [
    "dl.acm.org",
    "ieeexplore.ieee.org",
    "arxiv.org",
    "springer.com",
    "sciencedirect.com",
    "researchgate.net",
    "semanticscholar.org",
]

# ── Busca via Tavily ──────────────────────────────────────────────────────────

def tavily_search(query: str, num_results: int = 10, meses: int = 12) -> list[dict]:
    """
    Busca artigos acadêmicos usando o Tavily.
    - Exclui redes sociais e sites sem valor acadêmico.
    - Filtra pelo período de meses definido pelo usuário.
    - Tenta priorizar fontes acadêmicas via query enrichment.
    """
    if not TAVILY_API_KEY:
        st.error("TAVILY_API_KEY não configurada no .env")
        return []

    url = "https://api.tavily.com/search"
    headers = {
        "Authorization": f"Bearer {TAVILY_API_KEY}",
        "Content-Type": "application/json",
    }

    # Enriquece a query com termos acadêmicos para aumentar chance de retornar artigos
    query_academica = f'{query} research paper academic publication'

    # Mapeia meses para o time_range do Tavily
    # Tavily aceita: "day", "week", "month", "year"
    # Para períodos maiores (>12 meses), usamos "year" e filtramos manualmente pela data
    if meses <= 1:
        time_range = "month"
    elif meses <= 12:
        time_range = "year"
    else:
        time_range = "year"  # Tavily não suporta mais que 1 ano; filtramos por data depois

    payload = {
        "query": query_academica,
        "search_depth": "advanced",       # advanced para melhor cobertura acadêmica
        "include_answer": False,
        "include_raw_content": False,
        "max_results": num_results,
        "include_images": False,
        "language": "en",
        "time_range": time_range,
        "exclude_domains": [
            "instagram.com",
            "facebook.com",
            "twitter.com",
            "x.com",
            "tiktok.com",
            "pinterest.com",
            "youtube.com",
            "reddit.com",
            "quora.com",
            "medium.com",
            "stackoverflow.com",
        ],
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        resp.raise_for_status()
        results = resp.json().get('results', [])

        artigos = []
        data_limite = datetime.now() - timedelta(days=meses * 30)

        for r in results:
            if not r.get('url'):
                continue

            # Filtragem manual por data para períodos > 12 meses
            data_str = r.get('date') or r.get('published_date') or ''
            if meses > 12 and data_str:
                try:
                    # Tenta parsear a data e filtrar
                    data_artigo = datetime.fromisoformat(data_str[:10])
                    if data_artigo < data_limite:
                        continue
                except Exception:
                    pass  # Se não conseguir parsear, mantém o artigo

            artigos.append({
                'title':   r.get('title', ''),
                'link':    r.get('url', ''),
                'source':  r.get('source', ''),
                'snippet': r.get('content', ''),
                'date':    data_str,
                'score':   r.get('score', 0),
            })

        return artigos

    except Exception as e:
        st.warning(f"Erro ao buscar no Tavily: {e}")
        return []


def buscar_todos(queries: list[str], num_results: int = 5, meses: int = 12) -> list[dict]:
    """
    Executa múltiplas queries e retorna resultados deduplicados por URL,
    ordenados por score de relevância do Tavily.
    """
    vistos: set[str] = set()
    consolidado: list[dict] = []

    for q in queries:
        for artigo in tavily_search(q, num_results=num_results, meses=meses):
            if artigo['link'] not in vistos:
                vistos.add(artigo['link'])
                consolidado.append(artigo)

    # Ordena por score de relevância (maior primeiro)
    consolidado.sort(key=lambda x: x.get('score', 0), reverse=True)

    return consolidado


# ── Resumo com Gemini ─────────────────────────────────────────────────────────

def resumir_artigo(snippet: str, title: str = '') -> str:
    """
    Resume o abstract/snippet do artigo em inglês, focando na contribuição
    acadêmica relevante para pesquisa sobre test smells.
    """
    if not GEMINI_API_KEY or not snippet:
        return snippet

    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = (
            "You are a research assistant helping a master's student studying test smells in software testing.\n"
            "Read the following text from an academic paper and write a 2-sentence summary in English that covers:\n"
            "1) What the paper proposes or investigates\n"
            "2) The main finding or contribution\n\n"
            f"Paper title: {title}\n\n"
            f"Text: {snippet}\n\n"
            "Write only the 2-sentence summary, nothing else."
        )
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return snippet


# ── Interface Streamlit ───────────────────────────────────────────────────────

st.set_page_config(
    page_title="Test Smells — Research Finder",
    page_icon="🔬",
    layout="wide"
)

st.title("🔬 Test Smells — Academic Research Finder")
st.write("Search for academic papers on test smells from ACM, IEEE, arXiv, Springer and more.")

# ── Controles ─────────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)

with col1:
    num_por_query = st.slider(
        "Results per query",
        min_value=3,
        max_value=10,
        value=5,
        help="Number of results fetched per thematic query. More = slower + more Gemini calls."
    )

with col2:
    opcoes_meses = {f"{m} month{'s' if m > 1 else ''}": m for m in [1, 3, 6, 12, 18, 24]}
    periodo_label = st.selectbox(
        "Time period",
        options=list(opcoes_meses.keys()),
        index=3,   # default: 12 months
        help="Filter papers published within this period."
    )
    meses_selecionados = opcoes_meses[periodo_label]

with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    mostrar_score = st.checkbox("Show relevance score", value=False)

# ── Busca ─────────────────────────────────────────────────────────────────────
if st.button("🔍 Search papers"):

    hoje = datetime.now()
    data_inicio = hoje - timedelta(days=meses_selecionados * 30)
    st.caption(
        f"🗓️ Searching papers from {data_inicio.strftime('%b %d, %Y')} "
        f"to {hoje.strftime('%b %d, %Y')} ({periodo_label})"
    )

    with st.spinner("Searching academic sources... this may take a few seconds."):
        resultados = buscar_todos(
            QUERIES_EN,
            num_results=num_por_query,
            meses=meses_selecionados
        )

    if not resultados:
        st.info("No papers found. Try increasing the time period or number of results per query.")
    else:
        st.success(f"✅ {len(resultados)} papers found (deduplicated).")
        st.divider()

        for artigo in resultados:
            with st.container():
                # Título
                st.subheader(artigo['title'])

                # Metadados
                meta = f"**Source:** {artigo['source']}"
                if artigo.get('date'):
                    meta += f" &nbsp;|&nbsp; **Published:** {artigo['date']}"
                if mostrar_score and artigo.get('score'):
                    meta += f" &nbsp;|&nbsp; **Relevance score:** {artigo['score']:.2f}"
                st.markdown(meta, unsafe_allow_html=True)

                # Resumo via Gemini
                resumo = resumir_artigo(artigo['snippet'], title=artigo['title'])
                st.info(f"📄 {resumo}")

                # Link
                st.markdown(f"[🔗 Read paper]({artigo['link']})")
                st.divider()