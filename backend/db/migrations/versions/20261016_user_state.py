"""Account-scoped state for saved jobs and assessment progress."""
from alembic import op
import sqlalchemy as sa
revision = "20261016_user_state"
down_revision = "e0c623c3a405"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("user_state", sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
                    sa.Column("data", sa.JSON(), nullable=False), sa.Column("version", sa.Integer(), nullable=False))
def downgrade():
    op.drop_table("user_state")
