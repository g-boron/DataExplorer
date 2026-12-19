from uuid import uuid4
import logging
from pathlib import Path
from io import BytesIO
from datetime import datetime, timezone
import json

from fastapi import UploadFile
import polars as pl

logger = logging.getLogger(__name__)


async def validate_file(
  file: UploadFile, max_upload_size_mb: int
) -> tuple[bool, str, int]:
  if file.filename is None:
    return False, "Filename is empty!", 400
  size = file.size
  filename = file.filename.lower()
  if not filename.endswith(".csv"):
    return False, "File is not a csv file!", 400
  mb_size = size / 1024 / 1024
  if mb_size > max_upload_size_mb:
    return False, f"File is greater than {max_upload_size_mb} MB!", 400
  raw_bytes = await file.read()
  lf = pl.scan_csv(BytesIO(raw_bytes))
  if lf.limit(1).collect().is_empty():
    return False, "File is empty!", 400
  await file.seek(0)
  return True, "", 200


async def generate_dataset_data(data_dir: Path) -> tuple[str, str, Path]:
  dataset_id = str(uuid4())
  dataset_format = "parquet"
  dataset_filename = f"{dataset_id}.{dataset_format}"
  save_path = Path(data_dir / dataset_filename)
  return dataset_id, dataset_format, save_path


async def save_file_and_metadata(
  file: UploadFile, save_path: Path
) -> tuple[int, int, list]:
  raw_bytes = await file.read()
  lf = pl.scan_csv(BytesIO(raw_bytes))
  lf.sink_parquet(save_path)
  columns = lf.collect_schema().names()
  columns_count = len(columns)
  rows_count = lf.select(pl.len()).collect().item()
  return columns_count, rows_count, columns


async def save_json_metadata(
  dataset_id: str, metadata: dict, data_dir: Path
) -> None:
  metadata_path = Path(data_dir / "metadata" / f"{dataset_id}.json")
  with open(metadata_path, "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=4, default=str)

  logger.info(f"Saved {dataset_id} metadata into {metadata_path}.")


async def receive_file(
  file: UploadFile, data_dir: Path, max_upload_size_mb: int
) -> tuple[dict, str, int]:
  is_file_correct, error_msg, status_code = await validate_file(
    file, max_upload_size_mb)
  if not is_file_correct:
    return {}, error_msg, status_code
  dataset_id, dataset_format, save_path = await generate_dataset_data(data_dir)
  columns_count, rows_count, columns = await save_file_and_metadata(
    file, save_path)
  data_to_return = {
    "dataset_id": dataset_id,
    "dataset_format": dataset_format,
    "dataset_timestamp": datetime.now(timezone.utc),
    "original_file_name": file.filename,
    "column_count": columns_count,
    "rows_count": rows_count,
    "columns": columns
  }
  await save_json_metadata(dataset_id, data_to_return, data_dir)

  return data_to_return, "", 200
