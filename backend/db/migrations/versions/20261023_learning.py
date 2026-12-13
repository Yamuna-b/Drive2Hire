"""Owner-scoped learning attempts keep answer keys off client state."""
from alembic import op
import sqlalchemy as sa
revision='20261023_learning'
down_revision='20261023_google_identity'
branch_labels=depends_on=None
def upgrade():
    op.create_table('learning_attempts',sa.Column('id',sa.String(64),primary_key=True),sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('skill',sa.String(100),nullable=False),sa.Column('content',sa.JSON(),nullable=False),sa.Column('result',sa.JSON()),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_learning_attempts_user_id','learning_attempts',['user_id'])
def downgrade():op.drop_table('learning_attempts')
