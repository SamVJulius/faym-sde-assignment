"""initial payout schema

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('users', sa.Column('id', sa.Uuid(), primary_key=True), sa.Column('external_id', sa.String(100), nullable=False), sa.Column('name', sa.String(200), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index('ix_users_external_id', 'users', ['external_id'], unique=True)
    op.create_table('wallets', sa.Column('id', sa.Uuid(), primary_key=True), sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False), sa.Column('balance', sa.Numeric(12,2), nullable=False, server_default='0.00'), sa.Column('last_withdrawal_at', sa.DateTime(timezone=True)), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index('ix_wallets_user_id', 'wallets', ['user_id'], unique=True)
    op.create_table('sales', sa.Column('id', sa.Uuid(), primary_key=True), sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id'), nullable=False), sa.Column('brand', sa.String(100), nullable=False), sa.Column('status', sa.String(20), nullable=False), sa.Column('earning', sa.Numeric(12,2), nullable=False), sa.Column('advance_paid', sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column('advance_amount', sa.Numeric(12,2), nullable=False, server_default='0.00'), sa.Column('pending_adjustment', sa.Numeric(12,2), nullable=False, server_default='0.00'), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False), sa.Column('reconciled_at', sa.DateTime(timezone=True)))
    op.create_index('ix_sales_user_id', 'sales', ['user_id']); op.create_index('ix_sales_status_advance', 'sales', ['status','advance_paid'])
    op.create_table('withdrawals', sa.Column('id', sa.Uuid(), primary_key=True), sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id'), nullable=False), sa.Column('amount', sa.Numeric(12,2), nullable=False), sa.Column('status', sa.String(20), nullable=False), sa.Column('gateway_reference', sa.String(100)), sa.Column('recovered_at', sa.DateTime(timezone=True)), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index('ix_withdrawals_user_id', 'withdrawals', ['user_id']); op.create_index('uq_withdrawals_gateway_reference', 'withdrawals', ['gateway_reference'], unique=True)
    op.create_table('payout_transactions', sa.Column('id', sa.Uuid(), primary_key=True), sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id'), nullable=False), sa.Column('sale_id', sa.Uuid(), sa.ForeignKey('sales.id')), sa.Column('withdrawal_id', sa.Uuid(), sa.ForeignKey('withdrawals.id')), sa.Column('transaction_type', sa.String(40), nullable=False), sa.Column('amount', sa.Numeric(12,2), nullable=False), sa.Column('note', sa.Text()), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index('ix_payout_transactions_user_id', 'payout_transactions', ['user_id']); op.create_index('ix_payout_transactions_sale_id', 'payout_transactions', ['sale_id']); op.create_index('ix_payout_transactions_withdrawal_id', 'payout_transactions', ['withdrawal_id'])

def downgrade():
    op.drop_table('payout_transactions'); op.drop_table('withdrawals'); op.drop_table('sales'); op.drop_table('wallets'); op.drop_table('users')
