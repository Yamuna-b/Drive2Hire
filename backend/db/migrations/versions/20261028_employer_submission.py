"""Durable employer submission duplicate guard."""
from alembic import op
import sqlalchemy as sa
revision='20261028_employer_submission'
down_revision='20261025_opportunity_index'
branch_labels=depends_on=None

def upgrade():
    op.create_table('employer_submissions',sa.Column('key',sa.String(64),primary_key=True),sa.Column('package_id',sa.String(64),sa.ForeignKey('application_packages.id'),nullable=False))

def downgrade():
    op.drop_table('employer_submissions')
