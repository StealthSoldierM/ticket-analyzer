"""FastAPI entrypoint for the Ticket Analyzer backend.

Run order on startup:
  1. Create the tickets table via SQLAlchemy create_all.
  2. Load the distilbert-sst-2 pipeline into memory once (not lazily).
  3. Expose /health, POST /tickets, GET /tickets.
"""
import logging
import os
from typing import List

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Ticket
from .schemas import TicketCreate, TicketOut
from .sentiment import analyze

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("ticket-analyzer")

app = FastAPI(title="Ticket Analyzer", version="1.0.0")

# CORS is opt-in: only enabled when ALLOW_ORIGINS is set. The default
# deployment uses the frontend Nginx reverse-proxy (/api), which avoids
# CORS entirely. Set ALLOW_ORIGINS=https://your-frontend.example to
# enable direct cross-origin calls instead.
allow_origins = os.environ.get("ALLOW_ORIGINS")
if allow_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in allow_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.on_event("startup")
def on_startup() -> None:
    """Create the schema and warm the model. Fails loud if weights missing."""
    log.info("Creating database schema if missing…")
    Base.metadata.create_all(bind=engine)

    log.info("Loading sentiment model into memory (one-time)…")
    from .sentiment import get_classifier  # imported here so the load logs are clear
    get_classifier()
    log.info("Model ready.")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    text_for_sentiment = f"{payload.title}. {payload.message}"
    sentiment, confidence = analyze(text_for_sentiment)

    ticket = Ticket(
        title=payload.title,
        message=payload.message,
        category=payload.category,
        sentiment=sentiment,
        confidence=confidence,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.get("/tickets", response_model=List[TicketOut])
def list_tickets(db: Session = Depends(get_db)):
    return db.query(Ticket).order_by(Ticket.created_at.desc()).all()