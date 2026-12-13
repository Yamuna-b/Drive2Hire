"""Reviewed application packages and idempotent controlled-demo receipts."""
from alembic import op
import sqlalchemy as sa
revision='20261023_application_queue'
down_revision='20261023_learning'
branch_labels=depends_on=None
def upgrade():
    op.create_table('application_packages',sa.Column('id',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('packet',sa.JSON(),nullable=False),sa.Column('content_hash',sa.String(64),nullable=False),sa.Column('status',sa.String(32),nullable=False),sa.Column('approved_hash',sa.String(64)),sa.Column('approved_until',sa.DateTime(timezone=True)),sa.Column('confirmation',sa.JSON()))
    op.create_index('ix_application_packages_user_id','application_packages',['user_id'])
    op.create_table('demo_receipts',sa.Column('package_id',sa.String(64),sa.ForeignKey('application_packages.id'),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('confirmation_id',sa.String(64),nullable=False),sa.Column('content_hash',sa.String(64),nullable=False))
def downgrade():
    op.drop_table('demo_receipts');op.drop_table('application_packages')
