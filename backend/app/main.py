from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings
from app.api.routes.datasets import dataset_router

settings = Settings()
logger = logging.getLogger(__name__)
logging.basicConfig(
  level=settings.log_level
)

ORIGINS = settings.cors_origins.split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
  data_dir = settings.data_dir
  metadata_dir = Path(data_dir / "metadata")
  data_dir.mkdir(exist_ok=True)
  metadata_dir.mkdir(exist_ok=True, parents=True)
  logger.info(f"Data dir {data_dir} and metadata dir {metadata_dir} checked.")

  yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
  CORSMiddleware,
  allow_origins=ORIGINS,
  allow_credentials=False,
  allow_methods=["GET", "POST"],
  allow_headers=["Content-Type"],
)
app.include_router(dataset_router)


@app.get("/health", tags=["Health"])
async def health():
  return {"status": "ok"}
