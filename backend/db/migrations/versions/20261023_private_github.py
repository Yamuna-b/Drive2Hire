"""Encrypted per-user optional GitHub App connections."""
from alembic import op
import sqlalchemy as sa
revision='20261023_private_github'
down_revision='20261023_application_queue'
branch_labels=depends_on=None
def upgrade():
    op.create_table('github_connections',sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True),sa.Column('encrypted_token',sa.String(8192),nullable=False),sa.Column('login',sa.String(100),nullable=False),sa.Column('selected',sa.JSON(),nullable=False))
    op.create_table('github_challenges',sa.Column('state_hash',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('redirect_uri',sa.String(512),nullable=False),sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False))
def downgrade():
    op.drop_table('github_challenges');op.drop_table('github_connections')
