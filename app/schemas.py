import uuid
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    external_id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)


class UserOut(UserCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


class SaleCreate(BaseModel):
    user_id: uuid.UUID
    brand: str = Field(min_length=1, max_length=100)
    earning: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class SaleStatusUpdate(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")


class SaleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID; user_id: uuid.UUID; brand: str; status: str; earning: Decimal
    advance_paid: bool; advance_amount: Decimal; pending_adjustment: Decimal; created_at: datetime


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: uuid.UUID; balance: Decimal; last_withdrawal_at: datetime | None


class WithdrawalCreate(BaseModel):
    user_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class WithdrawalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID; user_id: uuid.UUID; amount: Decimal; status: str; gateway_reference: str | None; recovered_at: datetime | None; created_at: datetime


class AdvanceRunOut(BaseModel):
    processed_sales: int
    paid_amount: Decimal
