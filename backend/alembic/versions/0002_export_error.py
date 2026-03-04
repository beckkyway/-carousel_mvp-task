"""add error column to exports

Revision ID: 0002_export_error
Revises: 0001_init
Create Date: 2026-03-04
"""

from alembic import op
import sqlalchemy as sa


revision = '0002_export_error'
down_revision = '0001_init'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('exports', sa.Column('error', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('exports', 'error')

