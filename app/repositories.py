import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import User, Wallet, Sale, Withdrawal, PayoutTransaction


class UserRepository:
    def get(self, db: Session, user_id: uuid.UUID): return db.get(User, user_id)
    def list(self, db: Session): return db.scalars(select(User).order_by(User.created_at.desc())).all()
    def add(self, db: Session, user: User): db.add(user)


class WalletRepository:
    def locked(self, db: Session, user_id: uuid.UUID):
        return db.scalar(select(Wallet).where(Wallet.user_id == user_id).with_for_update())


class SaleRepository:
    def get_locked(self, db: Session, sale_id: uuid.UUID):
        return db.scalar(select(Sale).where(Sale.id == sale_id).with_for_update())
    def list(self, db: Session): return db.scalars(select(Sale).order_by(Sale.created_at.desc())).all()
    def eligible_ids(self, db: Session):
        return db.scalars(select(Sale.id).where(Sale.status == "pending", Sale.advance_paid.is_(False)).with_for_update(skip_locked=True)).all()


class WithdrawalRepository:
    def get_locked(self, db: Session, withdrawal_id: uuid.UUID):
        return db.scalar(select(Withdrawal).where(Withdrawal.id == withdrawal_id).with_for_update())
    def list_for_user(self, db: Session, user_id: uuid.UUID): return db.scalars(select(Withdrawal).where(Withdrawal.user_id == user_id).order_by(Withdrawal.created_at.desc())).all()


class LedgerRepository:
    def add(self, db: Session, entry: PayoutTransaction): db.add(entry)
