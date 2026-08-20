from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, field_validator


class StockStatus(str, Enum):
    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    UNKNOWN = "unknown"


class MedicineRecord(BaseModel):
    """Unified record after per-pharmacy adapters + canonical match."""

    model_config = ConfigDict(use_enum_values=True)

    medicine_name: str | None = None
    generic_name: str | None = None
    brand: str | None = None
    pharmacy: str
    pack_size: str | None = None
    price: float | None = None
    mrp: float | None = None
    discount_percent: float | None = None
    stock_status: StockStatus = StockStatus.UNKNOWN
    manufacturer: str | None = None
    product_url: str | None = None
    scraped_at: datetime
    run_id: str
    medicine_id: int | None = None
    unmatched: bool = False

    @field_validator("price", "mrp", "discount_percent", mode="before")
    @classmethod
    def empty_num(cls, v):
        return None if v == "" else v
