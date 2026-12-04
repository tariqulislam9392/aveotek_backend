from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings

from app.db.database import Base, engine

from app.api.auth import router as auth_router
from app.api.products import router as products_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield



app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)
@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Aevotek Auth API is running",
        "docs": "/docs",
    }

app.include_router(auth_router)
app.include_router(products_router)



