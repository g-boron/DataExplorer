from datetime import datetime

from pydantic import BaseModel


class Dataset(BaseModel):
  dataset_id: str
  dataset_format: str
  dataset_timestamp: datetime
  original_file_name: str
  column_count: int
  rows_count: int
  columns: list[str]
