from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database.db import create_db_and_tables
from .routers import analytics, contract, projects, summary, time, working_hours


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(time.router)
app.include_router(summary.router)
app.include_router(analytics.router)
app.include_router(contract.router)
app.include_router(working_hours.router)


@app.get("/")
async def root():
    return {"message": "Hello World"}
