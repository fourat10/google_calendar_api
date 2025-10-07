from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(title="Google Calendar API Integration")

# Include routes
app.include_router(router)
