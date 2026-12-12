from contextlib import asynccontextmanager
import os
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings

settings = Settings()
logger = logging.getLogger(__name__)
logging.basicConfig(
  level=settings.log_level
)

ORIGINS = settings.cors_origins.split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
  data_dir = settings.data_dir
  data_path_exists = os.path.isdir(data_dir)
  if data_path_exists:
    logger.info(f"Data dir {data_dir} exists.")
  else:
    os.mkdir(data_dir)
    logger.info(f"Data dir {data_dir} created.")

  yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
  CORSMiddleware,
  allow_origins=ORIGINS,
  allow_credentials=False,
  allow_methods=["GET", "POST"],
  allow_headers=["Content-Type"],
)


@app.get("/health")
async def health():
  return {"status": "ok"}
