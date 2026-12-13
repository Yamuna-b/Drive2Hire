"""Shared public opportunity index."""
from alembic import op
import sqlalchemy as sa
revision='20261025_opportunity_index'
down_revision='20261023_private_github'
branch_labels=depends_on=None
def upgrade():
    op.create_table('opportunity_sources',sa.Column('id',sa.String(160),primary_key=True),sa.Column('provider',sa.String(20),nullable=False),sa.Column('board',sa.String(100),nullable=False),sa.Column('next_due',sa.DateTime(timezone=True),nullable=False),sa.Column('last_success',sa.DateTime(timezone=True)),sa.Column('failures',sa.Integer(),nullable=False))
    op.create_table('indexed_opportunities',sa.Column('key',sa.String(220),primary_key=True),sa.Column('source_id',sa.String(160),nullable=False,index=True),sa.Column('facts',sa.JSON(),nullable=False),sa.Column('revision',sa.String(64),nullable=False),sa.Column('first_seen',sa.DateTime(timezone=True),nullable=False),sa.Column('last_checked',sa.DateTime(timezone=True),nullable=False),sa.Column('active',sa.Boolean(),nullable=False))
def downgrade():
    op.drop_table('indexed_opportunities');op.drop_table('opportunity_sources')
