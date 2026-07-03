# <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #f72585;"><path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 14.7255 3.09032 17.1962 4.85857 19C5.34442 19.4907 5.58734 19.736 5.61735 19.9806C5.64299 20.1895 5.56847 20.3958 5.41243 20.5401C5.23 20.7087 4.83853 20.7226 4.05559 20.7505C3.3986 20.7739 3.07011 20.7856 2.79374 20.9168C2.55047 21.0323 2.33967 21.2131 2.18376 21.4398C2.00645 21.6976 2 22 2 22" /><circle cx="7.5" cy="10.5" r="1.5" fill="currentColor"/><circle cx="11.5" cy="7.5" r="1.5" fill="currentColor"/><circle cx="16.5" cy="9.5" r="1.5" fill="currentColor"/><circle cx="15.5" cy="14.5" r="1.5" fill="currentColor"/></svg> AgriLens Frontend Application

This directory contains the React web client for AgriLens. It is styled with custom modern CSS variables, supporting real-time theme toggling (Light/Dark) and full translation contexts for multiple regional languages (English, Hindi, Kannada, Telugu, Tamil).

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #f77f00;"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/><path d="M2 10h20"/></svg> Source Code Structure (`src/`)

```
src/
├── components/          # Reusable UI widgets
│   ├── AskAgent.js      # Floating voice-assistant chat panel
│   ├── CropReport.js    # Detailed report cards with PDF export option
│   ├── EShopWindow.js   # Mock marketplace for seeds/fertilizers
│   ├── ImageUploader.js # Drag-and-drop crop leaf image upload handler
│   ├── Navbar.js        # Sidebar/bottom navigation bar with responsive layout
│   ├── SplashScreen.js  # Premium introductory animation on boot
│   └── WeatherCard.js   # Main dashboard weather metrics display
│
├── context/             # Global Application Contexts
│   ├── AuthContext.js   # Manages farmer profiles, history, and Backend authentication
│   ├── LanguageContext.js# Stores translations dictionary and active language state
│   └── ThemeContext.js  # Tracks light/dark modes and applies body class names
│
├── pages/               # Primary Page Components
│   ├── LandingPage.js   # Signup/Login form with background styling
│   ├── HomePage.js      # Farmer's dashboard (weather summary, agritech news)
│   ├── ScannerPage.js   # Leaf diagnosis screen calling the Gemini scanner
│   ├── WeatherPage.js   # 7-day forecast graphs (humidity, soil metrics, wind)
│   ├── Encyclopedia.js  # Searchable directory of crop profiles
│   └── CommunityPage.js # Forum board for farmers to share posts and tips
│
├── services/            # API Service Layer Wrappers
│   ├── geminiApi.js     # Backend API routes for LLM features
│   ├── weatherApi.js    # Interface to retrieve geocoding and weather alerts
│   └── newsApi.js       # Interface to fetch news articles
│
├── App.js               # Route guards (ProtectedRoute/PublicRoute) & layout setup
└── index.css            # Premium color palettes and glassmorphism styling
```

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #4cc9f0;"><path d="M6 3h12l4 6-10 13L2 9zM11 3 8 9M13 3l3 9M2 9h20M5 9 12 22M19 9 12 22"/></svg> Key Features & Visual Components

### 1. Leaf Disease Scanner (`ScannerPage.js`)
* Integrates with device cameras or standard file pickers.
* Allows farmers to upload leaf photos and displays dynamic loading skeletons during diagnostic generation.
* Uses the [CropReport](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Frontend/src/components/CropReport.js) component to showcase the crop name, age, identified disease, severity, organic alternatives, and general advice.
* Built-in PDF report download option using `jspdf` and `html2canvas` for printed or offline reference.

### 2. Multi-turn Voice Assistant (`AskAgent.js`)
* Floating icon visible on all protected pages.
* Supports keyboard typing as well as audio recording.
* Uses the Web Audio API to capture microphone inputs, sending them to the backend voice processor.
* Adapts its system instructions to respond directly in the active selected language.

### 3. Precision Soil & Weather Metrics (`WeatherPage.js`)
* Pulls data from Open-Meteo via the FastAPI proxy.
* Visualizes 7-day graphs of temperature vs precipitation, and soil moisture vs soil temperature using pure responsive SVG elements and clean CSS styling.
* Displays warnings (e.g. frost alert or drought risk) calculated dynamically on the client.

### 4. Interactive Community & E-Shop (`CommunityPage.js`, `EShopWindow.js`)
* **Community**: Active discussion forum where farmers can write posts, assign hashtags (e.g., `#tomato`, `#pest`), view profiles, and reply to posts.
* **E-Shop**: Mock portal showing nearby seeds, fertilizers, and tools. Allows farmers to look up products suggested by crop diagnostics reports.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #560bad;"><path d="M5 12.5a8 8 0 0 1 14 0M1.5 9a13 13 0 0 1 21 0M8.5 16a5 5 0 0 1 7 0M12 19a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0z"/></svg> Authentication & Offline Synchronization

```mermaid
%%{init: {
  'theme': 'dark',
  'themeVariables': {
    'background': '#0b0f19',
    'primaryColor': '#1e293b',
    'primaryTextColor': '#f8fafc',
    'lineColor': '#10b981',
    'actorBkg': '#1e293b',
    'actorBorder': '#334155',
    'actorTextColor': '#f8fafc',
    'noteBkgColor': '#1e293b',
    'noteTextColor': '#f8fafc',
    'noteBorderColor': '#334155'
  }
}}%%
sequenceDiagram
    autonumber
    actor Farmer as Farmer (React App)
    participant AuthContext as AuthContext (Local)
    participant LocalStorage as LocalStorage (Browser)
    participant Server as FastAPI Server & SQLite
    
    Farmer->>AuthContext: Login (Phone, Password)
    AuthContext->>Server: POST /api/auth/login
    Server-->>AuthContext: Return Profile & token
    AuthContext->>LocalStorage: Save 'agrilens_auth_token'
    AuthContext->>Farmer: Load Protected Dashboard
    
    Note over Farmer, LocalStorage: App registers Offline Listeners
    Farmer->>Farmer: Internet drops (Offline)
    Farmer->>AuthContext: Perform Crop Scan
    AuthContext->>LocalStorage: Save scan locally in history
    AuthContext->>Farmer: Display "OfflineBanner" (Read-only cached history)
    
    Farmer->>Farmer: Internet restored (Online)
    AuthContext->>Server: POST /api/auth/update (Sync profiles/scan history)
    Server-->>AuthContext: Profiles updated
```

1. **Auth Session Management**: When a user logs in, their profile is managed globally by [AuthContext.js](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Frontend/src/context/AuthContext.js) and session tokens are stored in `localStorage`. Profile changes, crop selections, and disease scan histories are synced to the SQLite backend database automatically.
2. **Offline Banner**: The application listens to window `online`/`offline` events. When offline, an `OfflineBanner` slides down to alert the user. The app switches to read-only mode using cached data stored in `localStorage`, maintaining accessibility even in rural areas with poor internet connection.

---

## <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px; color: #d62828;"><path d="M4.5 16.5c-1.5 1.25-2.5 3.5-2.5 3.5s2.25-1 3.5-2.5M12 2C7.5 4.5 6 8.5 6 12l-2.5 2.5 4 4 2.5-2.5c3.5 0 7.5-1.5 10-6C22 5.5 22 2 22 2s-3.5 0-8 2zM9 15l6-6M9 9a1 1 0 1 0 0-2 1 1 0 0 0 0 2z"/></svg> Setup & Running Manually

To run the React development server manually:

### 1. Install Dependencies
Make sure you have Node.js installed. Navigate to the `Frontend` directory and install the packages:
```bash
cd Frontend
npm install
```

### 2. Configure Environment Variables
Confirm the variables in [Frontend/.env](file:///d:/GDG_Bengaluru/GDG_Bengaluru/Frontend/.env) (this file will override any system port settings to prevent conflicts):
```env
REACT_APP_API_BASE_URL=http://localhost:8000
GENERATE_SOURCEMAP=false
PORT=3000
```

### 3. Start the Development Server
Launch the React app:
```bash
npm start
```
Your browser will open automatically to [http://localhost:3000](http://localhost:3000).
