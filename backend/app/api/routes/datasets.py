from typing import Annotated

from fastapi import UploadFile, HTTPException, APIRouter, Depends

from app.core.config import get_settings, Settings
from app.schemas.dataset import Dataset, DatasetList
from app.services.storage import (
  receive_file, get_all_datasets, get_dataset_metadata
)

dataset_router = APIRouter(tags=["Datasets"])


@dataset_router.post("/datasets/upload/", response_model=Dataset)
async def upload_dataset(
  file: UploadFile, settings: Annotated[Settings, Depends(get_settings)]
) -> Dataset:
  response, error_msg, status_code = await receive_file(
    file, settings.data_dir, settings.max_upload_size_mb
  )
  if status_code != 200:
    raise HTTPException(status_code=status_code, detail=error_msg)

  return response


@dataset_router.get("/datasets/list/", response_model=DatasetList)
async def get_datasets(
  settings: Annotated[Settings, Depends(get_settings)]
) -> DatasetList:
  datasets = await get_all_datasets(settings.data_dir)

  return {
    "count": len(datasets),
    "datasets": sorted(
      datasets, key=lambda x: x["dataset_timestamp"], reverse=True
    )
  }


@dataset_router.get("/datasets/{dataset_id}", response_model=Dataset)
async def get_dataset(
  dataset_id: str, settings: Annotated[Settings, Depends(get_settings)]
) -> Dataset:
  dataset_metadata, status_code, error_msg = await get_dataset_metadata(
    dataset_id, settings.data_dir
  )

  if status_code == 200:
    return dataset_metadata

  raise HTTPException(status_code=status_code, detail=error_msg)
