from fastapi import FastAPI
app = FastAPI(title="IT helpdesk triage")
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}