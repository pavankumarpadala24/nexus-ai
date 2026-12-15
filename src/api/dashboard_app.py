"""Local browser UI sharing the authenticated Phase 13 API."""
from pathlib import Path
from fastapi.responses import FileResponse
from src.api.auth_app import app
from src.api.dashboard_routes import router

FRONTEND = Path(__file__).resolve().parents[2] / 'frontend'
HEADERS = {
    'Cache-Control': 'no-store',
    'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'no-referrer',
}
app.include_router(router)

@app.get('/', include_in_schema=False)
def dashboard():
    return FileResponse(FRONTEND / 'index.html', headers=HEADERS)

@app.get('/ui/dashboard.css', include_in_schema=False)
def css():
    return FileResponse(FRONTEND / 'dashboard.css', media_type='text/css', headers=HEADERS)

@app.get('/ui/dashboard.js', include_in_schema=False)
def javascript():
    return FileResponse(FRONTEND / 'dashboard.js', media_type='application/javascript', headers=HEADERS)
