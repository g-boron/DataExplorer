from typing import Annotated

from fastapi import UploadFile, HTTPException, APIRouter, Depends

from app.core.config import get_settings, Settings
from app.schemas.dataset import Dataset
from app.services.storage import receive_file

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
