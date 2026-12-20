# AgriLens backend

1. Put this folder at `D:\Agrilens 2`, open `.env`, and paste your Gemini and WeatherAPI keys.
2. Double-click `run.bat` (first run installs packages). API: http://localhost:5000  (docs: /docs)
3. Check the CSV: `python scripts/inspect_csv.py --plant Tomato --disease "Early Blight"`
4. Smoke test: `python scripts/smoke_test.py [leaf.jpg]`

Endpoints: GET /api/health, GET /api/weather, POST /api/guide, POST /api/analyze
