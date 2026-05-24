# Financial Agent

Langgraph based financial agentic workflow, that answers question related to stocks, financial terminologies and cryptocurrency with custom UI using `HTML`, `CSS` and `Javascript`.

Flask is used for frontend templating and routing, FASTAPI is used for `chat` and `delete` endpoint. It provides a streaming response to frontend.

Each agents / subgraphs are equipped with various tools for analysis on various aspects such as live prices, historical data, market data, and news. 

### Features

- Custom UI built with HTML, CSS and JS
- Sidebar with conversation histories for accessing and deleting chats and a new chat button.
- Real-time financial data and news fetching for analysis.
- Per session message limit (100).
- Streaming response.
- LLM: Gemma 4 (31b) is utilized via `langchain_ollama`.
- Stock and crypto analysis
- Markdown processing

UI
---
<div align="center">
  <img src="UI.png" alt="graph">
  <p><b>workflow</b></p>
</div> 

Repo structure
---

```text
my-portfolio-project/
├── backend/
│   ├── agents.py          
│   ├── api.py   
|   ├── app.py
|   ├── tools.py      
│   └── fingent.db  # sqlite DB for checkpoint
|       
├── frontend/
│   ├── static/
│   │   ├── index.css      
│   │   └── index.js       
│   └── templates/
│       └── chat.html      
│
├── README.md
└── requirements.txt
```

Agent architecture
---

### 1. Stock analyst
- Focuses on quantitative equity analysis, market trends, etc.
- It uses `yfinance` API for real-time asset pricing, comprehensive historical tracking, ETF metadata, company ticker lookups, and financial news.

```python
# Tools
subgraph1_tools = [
    get_stock_price,
    get_multiple_stocks_price,
    get_history,
    get_etf_data,
    ticker_lookup_with_name,
    get_finance_news,
]
```

### 2. Personal finance
- Answer questions related to wealth management, SIP, EMI calculation, multi currency conversion, etc.
- Specifically tailored to users with limited financial literacy.

```python
# tools
subgraph2_tools = [
    convert_currency,
    calculate_loan_emi,
    calculate_sip_future_value,
    get_finance_news
]
```

### 3. Crypto agent
- This agent answers queries related to cryptocurrency or web3.
- Interfaces with public API (Binance and coincodex) to fetch live price, historical data, coin information, etc.

```python
# tools
subgraph3_tools = [
    live_crypto_price,
    get_crypto_properties,
    crypto_price_history,
    global_crypto_stats,
    get_finance_news
]
```

<div align="center">
  <img src="workflow_graph.png" alt="graph">
  <p><b>workflow</b></p>
</div> 

Quickstart
---

- Install packages
```bash
pip install -r requirements.txt
```

- Add environment variable
```text
TAVILY_API_KEY="<YOUR_API_KEY>"
```

- Run the flask app
```bash
flask run  # for development only
```

- Run the API
```bash
uvicorn api:app  
```
