from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, availability, bookings, notifications, venues

app = FastAPI(title="Sportey API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(venues.router)
app.include_router(bookings.router)
app.include_router(availability.router)
app.include_router(notifications.router)


@app.get("/health")
def health():
    return {"status": "ok"}
