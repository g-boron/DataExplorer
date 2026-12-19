from uuid import uuid4, UUID
import logging
from pathlib import Path
from io import BytesIO
from datetime import datetime, timezone
import json
import os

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


async def get_all_datasets(data_dir: Path) -> list:
  metadata_dir = Path(data_dir / "metadata")
  metadata_files = os.listdir(metadata_dir)
  logger.info(f"Found {len(metadata_files)} datasets.")
  datasets = []

  for metadata_file in metadata_files:
    metadata_path = Path(metadata_dir / metadata_file)
    if not metadata_path.is_file():
      logger.warning(f"{metadata_path} is not a file, skipping.")
      continue
    logger.info(f"Reading {metadata_path}")
    try:
      with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)
        dataset_id = metadata["dataset_id"]
        original_file_name = metadata["original_file_name"]
        dataset_timestamp = datetime.fromisoformat(
          metadata["dataset_timestamp"]
        )
        dataset_item = {
          "dataset_id": dataset_id,
          "original_file_name": original_file_name,
          "dataset_timestamp": dataset_timestamp
        }
        datasets.append(dataset_item)
    except json.JSONDecodeError as e:
      logger.error(f"Error during reading json file: {e}")

  return datasets


async def get_dataset_metadata(
  dataset_id: str, data_dir: Path
) -> tuple[dict, int, str]:
  try:
    UUID(dataset_id, version=4)
  except ValueError:
    logger.error("Dataset ID has invalid format.")
    return {}, 400, "Field dataset_id has an invalid format!"

  metadata_path = Path(data_dir / "metadata")
  metadata_file = Path(metadata_path / f"{dataset_id}.json")
  if not metadata_file.is_file():
    logger.error("Cannot find given dataset in metadata files.")
    return {}, 404, "Could not find given dataset!"

  try:
    with open(metadata_file, "r", encoding="utf-8") as f:
      metadata = json.load(f)
      return metadata, 200, ""
  except json.JSONDecodeError as e:
    logger.error(f"Error during reading json file: {e}")
    return {}, 500, "Metadata file is broken!"
