"""Add subject-bound Google identities; preserve all legacy accounts/data."""
from alembic import op
import sqlalchemy as sa
revision='20261023_google_identity'
down_revision='20261022_password_accounts'
branch_labels=depends_on=None
def upgrade():
    op.create_table('google_identities',sa.Column('subject',sa.String(255),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),unique=True,nullable=False))
    op.create_table('google_challenges',sa.Column('state_hash',sa.String(64),primary_key=True),sa.Column('nonce_hash',sa.String(64),nullable=False),sa.Column('verifier',sa.String(128),nullable=False),sa.Column('redirect_uri',sa.String(512),nullable=False),sa.Column('link_user_id',sa.Integer(),sa.ForeignKey('users.id')),sa.Column('expires_at',sa.DateTime(timezone=True),nullable=False))
def downgrade():
    op.drop_table('google_challenges')
    op.drop_table('google_identities')
