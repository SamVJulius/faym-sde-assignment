import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import User, Wallet, Sale, Withdrawal, PayoutTransaction
from app.repositories import UserRepository, WalletRepository, SaleRepository, WithdrawalRepository, LedgerRepository
from app.core.config import get_settings

MONEY = Decimal("0.01")
ADVANCE_RATE = Decimal("0.10")
TERMINAL_FAILURES = {"FAILED", "CANCELLED", "REJECTED"}


def money(value: Decimal) -> Decimal: return value.quantize(MONEY, rounding=ROUND_HALF_UP)


class Gateway:
    def initiate(self, withdrawal_id: uuid.UUID) -> tuple[str, str]:
        result = get_settings().mock_gateway_result.upper()
        if result not in {"SUCCESS", *TERMINAL_FAILURES}: result = "SUCCESS"
        return result, f"mock_{withdrawal_id.hex}"


class PayoutService:
    def __init__(self):
        self.users, self.wallets, self.sales = UserRepository(), WalletRepository(), SaleRepository()
        self.withdrawals, self.ledger, self.gateway = WithdrawalRepository(), LedgerRepository(), Gateway()

    def _entry(self, db, user_id, kind, amount, sale_id=None, withdrawal_id=None, note=None):
        self.ledger.add(db, PayoutTransaction(user_id=user_id, sale_id=sale_id, withdrawal_id=withdrawal_id, transaction_type=kind, amount=amount, note=note))

    def create_user(self, db: Session, external_id: str, name: str):
        if db.scalar(select(User).where(User.external_id == external_id)):
            raise HTTPException(409, "external_id already exists")
        user = User(external_id=external_id, name=name); db.add(user); db.flush()
        db.add(Wallet(user_id=user.id)); db.commit(); db.refresh(user); return user

    def create_sale(self, db: Session, **data):
        if not self.users.get(db, data["user_id"]): raise HTTPException(404, "User not found")
        sale = Sale(**data); db.add(sale); db.commit(); db.refresh(sale); return sale

    def _apply_pending_adjustments(self, db: Session, wallet: Wallet, user_id: uuid.UUID, available: Decimal) -> Decimal:
        adjustments = db.scalars(select(Sale).where(Sale.user_id == user_id, Sale.pending_adjustment > 0).order_by(Sale.created_at).with_for_update()).all()
        for sale in adjustments:
            applied = min(available, sale.pending_adjustment)
            if not applied: break
            sale.pending_adjustment = money(sale.pending_adjustment - applied)
            available = money(available - applied)
            self._entry(db, user_id, "ADJUSTMENT_RECOVERY", -applied, sale_id=sale.id, note="Recovered from later earnings")
        return available

    def _credit(self, db: Session, wallet: Wallet, user_id: uuid.UUID, amount: Decimal, kind: str, sale_id=None):
        self._entry(db, user_id, kind, amount, sale_id=sale_id)
        net = self._apply_pending_adjustments(db, wallet, user_id, amount)
        wallet.balance = money(wallet.balance + net)

    def run_advances(self, db: Session):
        ids = self.sales.eligible_ids(db); count = 0; total = Decimal("0.00")
        for sale_id in ids:
            sale = self.sales.get_locked(db, sale_id)
            if not sale or sale.status != "pending" or sale.advance_paid: continue
            wallet = self.wallets.locked(db, sale.user_id)
            amount = money(sale.earning * ADVANCE_RATE)
            sale.advance_paid, sale.advance_amount = True, amount
            self._credit(db, wallet, sale.user_id, amount, "ADVANCE", sale.id)
            count += 1; total += amount
        db.commit(); return count, money(total)

    def reconcile(self, db: Session, sale_id: uuid.UUID, status: str):
        sale = self.sales.get_locked(db, sale_id)
        if not sale: raise HTTPException(404, "Sale not found")
        if sale.status != "pending": raise HTTPException(409, "Sale has already been reconciled")
        wallet = self.wallets.locked(db, sale.user_id)
        sale.status, sale.reconciled_at = status, datetime.now(timezone.utc)
        if status == "approved":
            self._credit(db, wallet, sale.user_id, money(sale.earning - sale.advance_amount), "FINAL_PAYOUT", sale.id)
        else:
            adjustment = sale.advance_amount
            recovered = min(wallet.balance, adjustment)
            if recovered:
                wallet.balance = money(wallet.balance - recovered)
                self._entry(db, sale.user_id, "REJECTED_ADJUSTMENT", -recovered, sale.id)
            sale.pending_adjustment = money(adjustment - recovered)
        db.commit(); db.refresh(sale); return sale

    def withdraw(self, db: Session, user_id: uuid.UUID, amount: Decimal):
        if not self.users.get(db, user_id): raise HTTPException(404, "User not found")
        wallet = self.wallets.locked(db, user_id); now = datetime.now(timezone.utc)
        if wallet.last_withdrawal_at and now - wallet.last_withdrawal_at < timedelta(hours=24): raise HTTPException(409, "Only one withdrawal is allowed every 24 hours")
        amount = money(amount)
        if wallet.balance < amount: raise HTTPException(409, "Insufficient withdrawable balance")
        wallet.balance = money(wallet.balance - amount); wallet.last_withdrawal_at = now
        withdrawal = Withdrawal(user_id=user_id, amount=amount); db.add(withdrawal); db.flush()
        self._entry(db, user_id, "WITHDRAWAL_DEBIT", -amount, withdrawal_id=withdrawal.id)
        status, reference = self.gateway.initiate(withdrawal.id); withdrawal.status, withdrawal.gateway_reference = status, reference
        if status in TERMINAL_FAILURES: self._recover_locked(db, withdrawal, wallet)
        db.commit(); db.refresh(withdrawal); return withdrawal

    def _recover_locked(self, db: Session, withdrawal: Withdrawal, wallet: Wallet):
        if withdrawal.recovered_at: return False
        wallet.balance = money(wallet.balance + withdrawal.amount); withdrawal.recovered_at = datetime.now(timezone.utc)
        self._entry(db, withdrawal.user_id, "WITHDRAWAL_RECOVERY", withdrawal.amount, withdrawal_id=withdrawal.id)
        return True

    def recover(self, db: Session, withdrawal_id: uuid.UUID):
        withdrawal = self.withdrawals.get_locked(db, withdrawal_id)
        if not withdrawal: raise HTTPException(404, "Withdrawal not found")
        if withdrawal.status not in TERMINAL_FAILURES: raise HTTPException(409, "Only failed, cancelled, or rejected withdrawals can be recovered")
        wallet = self.wallets.locked(db, withdrawal.user_id); self._recover_locked(db, withdrawal, wallet)
        db.commit(); db.refresh(withdrawal); return withdrawal
