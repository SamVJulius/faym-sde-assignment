import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Sale
from app.schemas import UserCreate, UserOut, SaleCreate, SaleOut, SaleStatusUpdate, WalletOut, WithdrawalCreate, WithdrawalOut, AdvanceRunOut
from app.services import PayoutService
from app.repositories import UserRepository, WalletRepository, SaleRepository, WithdrawalRepository

router = APIRouter(); service = PayoutService()

@router.post('/users', response_model=UserOut, status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db)): return service.create_user(db, **body.model_dump())
@router.get('/users', response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)): return UserRepository().list(db)
@router.get('/users/{user_id}', response_model=UserOut)
def get_user(user_id: uuid.UUID, db: Session = Depends(get_db)):
    user = UserRepository().get(db, user_id)
    if not user: raise HTTPException(404, 'User not found')
    return user
@router.post('/sales', response_model=SaleOut, status_code=201)
def create_sale(body: SaleCreate, db: Session = Depends(get_db)): return service.create_sale(db, **body.model_dump())
@router.get('/sales', response_model=list[SaleOut])
def list_sales(db: Session = Depends(get_db)): return SaleRepository().list(db)
@router.get('/sales/{sale_id}', response_model=SaleOut)
def get_sale(sale_id: uuid.UUID, db: Session = Depends(get_db)):
    sale = db.get(Sale, sale_id)
    if not sale: raise HTTPException(404, 'Sale not found')
    return sale
@router.patch('/sales/{sale_id}/status', response_model=SaleOut)
def reconcile_sale(sale_id: uuid.UUID, body: SaleStatusUpdate, db: Session = Depends(get_db)): return service.reconcile(db, sale_id, body.status)
@router.get('/wallet/{user_id}', response_model=WalletOut)
def get_wallet(user_id: uuid.UUID, db: Session = Depends(get_db)):
    wallet = WalletRepository().locked(db, user_id)
    if not wallet: raise HTTPException(404, 'Wallet not found')
    return wallet
@router.post('/advance-payout/run', response_model=AdvanceRunOut)
def run_advance(db: Session = Depends(get_db)):
    count, total = service.run_advances(db); return {'processed_sales': count, 'paid_amount': total}
@router.post('/withdraw', response_model=WithdrawalOut, status_code=201)
def withdraw(body: WithdrawalCreate, db: Session = Depends(get_db)): return service.withdraw(db, **body.model_dump())
@router.get('/withdrawals/{user_id}', response_model=list[WithdrawalOut])
def withdrawals(user_id: uuid.UUID, db: Session = Depends(get_db)): return WithdrawalRepository().list_for_user(db, user_id)
@router.post('/recover/{withdrawal_id}', response_model=WithdrawalOut)
def recover(withdrawal_id: uuid.UUID, db: Session = Depends(get_db)): return service.recover(db, withdrawal_id)
