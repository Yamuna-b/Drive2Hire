"""Password credentials are separate from exportable profile data."""
from alembic import op
import sqlalchemy as sa
revision = "20261022_password_accounts"
down_revision = "20261016_user_state"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("password_credentials", sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id"),primary_key=True),sa.Column("password_hash",sa.String(512),nullable=False))

def downgrade():
    op.drop_table("password_credentials")
