# <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #5c677d;"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg> AgriLens Backend Server

This directory contains the FastAPI backend services powering AgriLens. It is designed to handle natural language processing, user session authentication, voice-to-text processing, weather geocoding, news fetching, and highly-optimized LLM generation.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #e76f51;"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg> Module Breakdown

1. **[main.py](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Backend/main.py)**: The API router exposing endpoints, orchestrating key load-balancing (across up to 4 Gemini API keys), caching API responses, and calling external APIs (NewsAPI, Open-Meteo, Nominatim).
2. **[knowledge_cache.py](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Backend/knowledge_cache.py)**: The token optimization engine. Implements LRU caching, Obsidian-style crop vault injections, context pruners, and shorthand JSON conversions.
3. **[nlp_processor.py](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Backend/nlp_processor.py)**: Processes text inputs using `spaCy` (or regex fallback) to extract user intent (weather query, pest query, etc.) and recognize named entities (crops, diseases, locations, quantities).
4. **[voice_processor.py](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Backend/voice_processor.py)**: Handles multi-format audio uploads (WEBM, OGG, MP3, etc.), converts them to mono 16kHz WAV formats via `pydub`, and transcribes them using `SpeechRecognition` via the Google Web Speech API.
5. **[auth_db.py](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Backend/auth_db.py)**: Manage a local SQLite database (`users.db`) for user registration, encrypted credential validation, and session tokens.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #a12568;"><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96-.44 2.5 2.5 0 0 1 0-3.12 2.5 2.5 0 0 1 0-3.12 2.5 2.5 0 0 1 0-3.88A2.5 2.5 0 0 1 9.5 2zM14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96-.44 2.5 2.5 0 0 0 0-3.12 2.5 2.5 0 0 0 0-3.12 2.5 2.5 0 0 0 0-3.88A2.5 2.5 0 0 0 14.5 2z"/></svg> Obsidian-Inspired Caching & Context Compression Engine

To run LLM generation efficiently at scale, the backend implements multiple layers of token and request compression:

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
    User([User Request]) --> Router[FastAPI main.py]
    Router -->|1. Generate Cache Key| HashGen{"SHA-256 Hash of Request"}
    
    HashGen -->|2. Check Cache| LRUCache[("LRU Cache")]
    LRUCache -->|Cache Hit| ReturnCache["Return JSON Instantly - 0 Tokens"]
    ReturnCache --> Router
    
    LRUCache -->|Cache Miss| IntentCheck{"Extract Intent & Crop"}
    IntentCheck -->|Known Crop| InjectVault["Retrieve Crop Chunks from Vault"]
    IntentCheck -->|Unknown Crop| SchemaOnly["Use Base Compressed Prompt"]
    
    InjectVault --> PromptBuild["Build Prompt with Shorthand JSON Schema"]
    SchemaOnly --> PromptBuild
    
    PromptBuild --> Pruner["Apply Chat Context Pruner / Sliding Window"]
    Pruner --> LLMCall["Call Gemini API - Compressed Payload"]
    LLMCall --> SaveCache["Save Response in LRU Cache"]
    SaveCache --> ReturnResponse["Expand Shorthand Keys & Return Response"]
    ReturnResponse --> Router
```

### 1. LRU Response Cache
Caches final JSON responses for identical requests (e.g. repeated scans of "Tomato with Early Blight" or queries for "Wheat profiles") using a thread-safe LRU in-memory cache with an configurable TTL.

### 2. Crop Knowledge Vault
Instead of asking Gemini to search its parameter weights and generate details about a crop from scratch (which uses extensive thinking tokens and output generation), the system retrieves a pre-compiled markdown summary of the crop (such as ideal soil, temperature, common diseases) from `CROP_KNOWLEDGE`. 

This injects a tight $\sim$100 token context instead of generating a $\sim$500 token background answer, reducing both latency and output costs.

### 3. Shorthand Schema Compression
To keep prompt size small, we send compressed JSON schemas in the prompt and expand them back on the server before sending them to the client.

* **Example Shorthand Schema sent to Gemini**:
  ```json
  {"cn":"","age":"S|J|M|H","dis":"name|Healthy","sev":"mild|mod|sev|none","desc":"","tx":[""],"pest":[{"n":"","t":"F|I|H","d":"ml/L","m":"","f":"","warn":"","toxic":false}],"tips":[""],"urg":"now|watch|ok"}
  ```
* **Expanded Fields returned to Client**:
  * `cn` $\rightarrow$ `crop_name`
  * `age` $\rightarrow$ `crop_age_estimate`
  * `dis` $\rightarrow$ `disease_detected`
  * `sev` $\rightarrow$ `disease_severity`
  * `tx` $\rightarrow$ `treatment_plan`
  * `pest` $\rightarrow$ `recommended_pesticides`

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #2a9d8f;"><path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9M7.7 16.3c-2.4-2.4-2.4-6.2 0-8.5M12 12h.01M16.3 7.7c2.4 2.4 2.4 6.2 0 8.5M19.1 4.9C23 8.8 23 15.2 19.1 19.1M12 12v9"/></svg> API Endpoints

| Endpoint | Method | Request Payload | Description |
| :--- | :---: | :--- | :--- |
| `/health` | `GET` | None | Returns backend status, API version, and cache statistics. |
| `/api/analyze-crop` | `POST` | `AnalyzeCropRequest` (Base64 Image, Mime, Lang) | Analyzes crop leaf photos for disease. Translates results to `lang`. |
| `/api/irrigation-plan` | `POST` | `IrrigationPlanRequest` (Crop Name, Weather Data, Lang) | Returns a 7-day soil/weather water plan. |
| `/api/crop-profile` | `POST` | `CropProfileRequest` (Crop Name, Lang) | Returns detailed companion planting and growth guidelines. |
| `/api/chat` | `POST` | `ChatRequest` (Messages history list, Lang) | Conversation endpoint with chat pruning and intent routing. |
| `/api/crop-advisory` | `POST` | `CropAdvisoryRequest` (Lat, Lon, Soil, Land size) | Recommends crops suitable for region, soil, and season. |
| `/api/voice-to-text` | `POST` | `Multipart/Form` (Audio File binary, Lang) | Transcribes spoken audio into text. |
| `/api/weather` | `GET` | Query params (Latitude, Longitude) | Retrieves weather forecast data and generates agricultural alerts. |
| `/api/weather/geocode` | `GET` | Query params (Latitude, Longitude) | Reverse geocodes coordinates to city/state names. |
| `/api/news` | `GET` | Query params (Language) | Fetches agricultural news articles. |
| `/api/auth/register` | `POST` | `RegisterRequest` (Name, Phone, Password, Location) | Creates a new user profile in SQLite. |
| `/api/auth/login` | `POST` | `LoginRequest` (Phone, Password) | Authenticates user credentials and issues session token. |
| `/api/auth/me` | `GET` | Header: `Authorization: Bearer <token>` | Validates session token and returns user profile. |

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #d62828;"><path d="M4.5 16.5c-1.5 1.25-2.5 3.5-2.5 3.5s2.25-1 3.5-2.5M12 2C7.5 4.5 6 8.5 6 12l-2.5 2.5 4 4 2.5-2.5c3.5 0 7.5-1.5 10-6C22 5.5 22 2 22 2s-3.5 0-8 2zM9 15l6-6M9 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2z"/></svg> Manual Backend Setup & Running

If you wish to run the backend server manually (without `run.py` launcher):

### 1. Environment Setup
Navigate to the `Backend` directory, create a virtual environment, and install dependencies:
```bash
cd Backend
python -m venv venv
venv\Scripts\activate      # On Windows
source venv/bin/activate    # On Linux/macOS
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a file named `.env` in the `Backend/` directory:
```env
# Gemini Keys
GEMINI_KEY_CROP_ADVISORY=your_key_here
GEMINI_KEY_CHATBOT=your_key_here
GEMINI_KEY_IMPROVEMENT=your_key_here
GEMINI_KEY_GENERAL=your_key_here

# News & Pixabay API key
GNEWS_API_KEY=your_key_here
PIXABAY_API_KEY_VALID=your_key_here
```

### 3. Run the Server
Launch the uvicorn development server:
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
The interactive API documentation will be available at [http://localhost:8000/docs](http://localhost:8000/docs).
