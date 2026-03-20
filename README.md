# Test Smells — Academic Research Finder

Este projeto é um buscador de artigos acadêmicos sobre test smells em testes de software. Ele utiliza Streamlit para a interface web e integra APIs como Tavily e Gemini para buscar, filtrar e resumir artigos de fontes acadêmicas (ACM, IEEE, arXiv, Springer, etc.).

## Funcionalidades
- Busca automática de artigos relevantes sobre test smells
- Filtros por período de publicação
- Deduplicação de resultados
- Resumo automático dos artigos usando IA
- Interface simples e intuitiva via Streamlit

## Como usar
1. Instale as dependências em um ambiente virtual (recomendado):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```
2. Crie um arquivo `.env` com suas chaves de API (`GEMINI_API_KEY` e `TAVILY_API_KEY`).
3. Execute o app:
   ```bash
   streamlit run app.py
   ```

## Sobre Test Smells
Test smells são padrões indesejados em testes de software que podem indicar problemas de manutenção, legibilidade ou confiabilidade. Este buscador facilita a pesquisa acadêmica sobre o tema, reunindo artigos de diversas fontes confiáveis.

---

Desenvolvido para fins acadêmicos.
