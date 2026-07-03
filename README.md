# <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #3b7a57;"><path d="M2 22c1.25-1.67 2.5-3.33 3.75-5M19 2c-.37 3.5-1.74 6.82-3.9 9.6L12 15l-3-3 3.4-3.1C15.2 6.74 18.5 5.37 22 2zM12 15v7M16.25 10.75c-1.3-.9-2.7-1.5-4.25-1.75M8.5 12.5c-.9-1.3-1.5-2.7-1.75-4.25M6.25 15.75c-1-.7-2-1.2-3.25-1.4" /></svg> AgriLens — AI-Powered Farming Assistant

AgriLens is an intelligent, low-latency, and accessible agricultural companion designed to empower farmers with real-time crop disease diagnosis, localized weather alerts, and smart farming advisories. 

By leveraging cutting-edge LLMs and optimized token-saving caching layers, AgriLens provides high-utility insights at a fraction of the traditional API costs and latency.

<div align="center">

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![Node.js](https://img.shields.io/badge/Node.js-339933?style=for-the-badge&logo=nodedotjs&logoColor=white)](https://nodejs.org)
[![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org)
[![Gemini](https://img.shields.io/badge/Gemini%20AI-8E75C2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev)

</div>

---

## 📖 Project Description

AgriLens is a next-generation Progressive Web Application (PWA) built specifically for smallholder farmers who lack direct access to crop scientists and precision agricultural tools. The application integrates advanced artificial intelligence directly into the agricultural workflow:

* **Instant Diagnostic Scanning**: Uses visual models to process photos of infected crop leaves, returning specific pathogens, severity levels, and actionable organic and chemical remediation strategies.
* **Intelligent Soil and Weather Alerting**: Analyzes ambient forecasts alongside micro-climate parameters (like soil moisture and soil temperature at 0-7cm depth) to generate localized warnings for frost, heat stress, drought, and rain.
* **Indic Language Voice Portal**: Features a hands-free floating voice assistant supporting English, Hindi, Kannada, Telugu, and Tamil. The assistant processes verbal queries and reads out responses in the farmer's native tongue.
* **Obsidian Caching & Token Optimizer**: Employs a custom FastAPI context compression middleware that intercepts LLM calls, routes requests through pre-built markdown knowledge bases, compresses JSON prompt schemas, and caches results to reduce operational costs by up to 60%.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #e07a5f;"><path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"/><circle cx="12" cy="10" r="3"/></svg> Problem Statement & Challenges

Modern agriculture faces several compounding hurdles, particularly in developing regions:
1. **Inefficient Disease Diagnostics**: Farmers struggle to identify crop diseases early. By the time symptoms are clear, a significant portion of the yield is often lost.
2. **Consultation & Advice Barriers**: Agricultural scientists are sparse, and personalized agronomy advice is expensive.
3. **Language & Literacy Hurdles**: A large portion of rural farmers cannot write complex textual prompts in English. Traditional applications lack support for intuitive voice queries in native languages.
4. **LLM Cost & Latency at Scale**: Running deep-reasoning AI assistants for millions of farmers is cost-prohibitive. Repeatedly sending large system prompts, raw weather arrays, and entire crop histories balloon token usage, causing slow response times and high API bills.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #f9c74f;"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .5 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5M9 18h6M10 22h4" /></svg> The AgriLens Solution

AgriLens addresses these problems with a unified, voice-enabled, low-latency platform:

* **Visual Crop Diagnostics (Scanner)**: Farmers upload or snap an image of a sick crop. The system identifies the crop, detects diseases, estimates crop age, and provides immediate organic and chemical treatments.
* **Multilingual Voice Interface (AskAgent)**: Floating voice agent that accepts audio inputs in Indian languages (Hindi, Kannada, Telugu, Tamil, English) and returns natural spoken and written responses.
* **Precision Soil & Weather Alerts**: Pulls 7-day forecasts and calculates daily averages of hourly soil temperature and moisture. Triggers critical alert warnings for frost, heat stress, drought, and heavy precipitation.
* **Obsidian-Inspired Caching & Context Compression**: 
  * **Crop Knowledge Vault**: Injects compact markdown summaries (like an Obsidian vault) of crop traits, avoiding massive background-knowledge generation by the LLM.
  * **Prompt Compression**: Uses shorthand schemas (e.g. `cn` instead of `crop_name`) that are expanded dynamically on the server, cutting prompt size by 40-60%.
  * **Response Cache**: LRU cache keyed by SHA-256 hashes of queries. Repeat lookups cost 0 tokens and return instantly.
  * **Context Pruning**: Chat sessions use a sliding window plus automated topic summaries to prevent memory bloat.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #4361ee;"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg> System Architecture

The following diagram illustrates the data flow and how the Frontend, Backend, External APIs, and Caching layers interact:

```mermaid
%%{init: {
  'theme': 'dark',
  'themeVariables': {
    'background': '#0b0f19',
    'primaryColor': '#1e293b',
    'primaryTextColor': '#f8fafc',
    'primaryBorderColor': '#334155',
    'lineColor': '#10b981',
    'secondaryColor': '#0f172a',
    'tertiaryColor': '#1e293b',
    'mainBkg': '#1e293b',
    'nodeBorder': '#334155',
    'clusterBkg': '#0f172a',
    'clusterBorder': '#1e293b'
  }
}}%%
graph TD
    %% Frontend Components
    subgraph Frontend ["React Application - Port 3000"]
        UI["User Interface / Pages"]
        AA["AskAgent Voice Component"]
        Auth["Auth / Theme / Lang Contexts"]
    end

    %% Backend Server
    subgraph Backend ["FastAPI Server - Port 8000"]
        Main["main.py - Router"]
        NLP["nlp_processor.py - spaCy / Regex"]
        Voice["voice_processor.py - SpeechRecognition"]
        AuthDB["auth_db.py - SQLite Database"]
        
        subgraph CompressionEngine ["Obsidian-Inspired Engine"]
            Cache["Response Cache - SHA-256 LRU"]
            Vault["Crop Knowledge Vault"]
            Prune["Context Pruner & Shorthand Schemas"]
        end
    end

    %% External APIs
    subgraph External ["External APIs & Services"]
        Gemini["Google Gemini API"]
        Weather["Open-Meteo API"]
        News["NewsAPI / Pixabay"]
    end

    %% Connections
    UI -->|API Requests| Main
    AA -->|Voice Audio Upload| Main
    Auth -->|Credentials / Token| Main
    
    Main --> NLP
    Main --> Voice
    Main --> AuthDB
    
    %% Cache intercept flow
    Main -->|Check Cache| Cache
    Cache -->|Cache Miss| Vault
    Vault -->|Build Compressed Prompt| Prune
    Prune -->|Send Optimized Request| Gemini
    Gemini -->|Return JSON / Text| Cache
    Cache -->|Return Response| Main
    
    Main -->|Fetch Weather| Weather
    Main -->|Fetch News| News
    
    style Frontend fill:#111c24,stroke:#3b7a57,stroke-width:2px
    style Backend fill:#1f1e1a,stroke:#e07a5f,stroke-width:2px
    style External fill:#16191c,stroke:#4a5568,stroke-width:2px
```

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #f77f00;"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/><path d="M2 10h20"/></svg> Repository Directory Layout

```
.
├── Backend/                 # FastAPI Application
│   ├── auth_db.py           # SQLite user manager
│   ├── knowledge_cache.py   # Obsidian-style cache & prompt compression engine
│   ├── main.py              # FastAPI endpoint routing
│   ├── nlp_processor.py     # spaCy & regex-based intent/entity parser
│   ├── requirements.txt     # Python backend dependencies
│   ├── users.db             # Database file (created on launch)
│   └── voice_processor.py   # Speech-to-Text and WAV converter
│
├── Frontend/                # React (Create React App) Web Application
│   ├── public/              # Static HTML, manifest, images
│   ├── src/                 # React source code
│   │   ├── components/      # Reusable components (AskAgent, WeatherCard, etc.)
│   │   ├── context/         # React Contexts (Auth, Theme, Language)
│   │   ├── pages/           # Screen views (HomePage, ScannerPage, WeatherPage)
│   │   ├── services/        # API calls wrapper (geminiApi, weatherApi, newsApi)
│   │   ├── index.css        # Core styling sheet
│   │   └── App.js           # App router and layouts
│   ├── .env                 # Frontend environment configurations
│   └── package.json         # Node.js configurations and dependencies
│
├── run.py                   # Root multi-server launcher script
└── README.md                # Repository main documentation
```

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #d62828;"><path d="M4.5 16.5c-1.5 1.25-2.5 3.5-2.5 3.5s2.25-1 3.5-2.5M12 2C7.5 4.5 6 8.5 6 12l-2.5 2.5 4 4 2.5-2.5c3.5 0 7.5-1.5 10-6C22 5.5 22 2 22 2s-3.5 0-8 2zM9 15l6-6M9 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2z"/></svg> Quick Start Guide

### Prerequisites
* **Python**: v3.10 or higher
* **Node.js**: v18 or higher (with `npm` package manager)

### 1. Configure API Keys
AgriLens uses Gemini for its crop advisory. Rename or edit the `.env` files in both directories.

* **Backend Environment Variables**:
  Create a file at `Backend/.env` containing your keys (see [Backend/README.md](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Backend/README.md) for details):
  ```env
  GEMINI_KEY_CROP_ADVISORY=YOUR_GEMINI_KEY
  GEMINI_KEY_CHATBOT=YOUR_GEMINI_KEY
  GEMINI_KEY_IMPROVEMENT=YOUR_GEMINI_KEY
  GEMINI_KEY_GENERAL=YOUR_GEMINI_KEY
  GNEWS_API_KEY=YOUR_GNEWS_KEY
  PIXABAY_API_KEY_VALID=YOUR_PIXABAY_KEY
  ```

* **Frontend Environment Variables**:
  Confirm the values in [Frontend/.env](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Frontend/.env):
  ```env
  REACT_APP_API_BASE_URL=http://localhost:8000
  GENERATE_SOURCEMAP=false
  PORT=3000
  ```

### 2. Run the Application
Open a terminal in the root directory and run the launcher script:
```bash
python run.py
```
This script will automatically:
1. Install Python dependencies from `Backend/requirements.txt`.
2. Install Node packages in `Frontend/node_modules` (on first run).
3. Open two new terminal windows running the **FastAPI Server** (port 8000) and the **React App** (port 3000).

Once started, open [http://localhost:3000](http://localhost:3000) in your browser.
