"""Add persistent media and shared rate counters for cloud deployment."""
from alembic import op
import sqlalchemy as sa

revision = "4d7c93a21b60"
down_revision = "00a48e5aa3d3"
branch_labels = None
depends_on = None

TABLES = (
    "users", "projects", "project_images", "materials", "regions",
    "assignments", "measurements", "designs", "estimates",
    "estimate_items", "reports", "jobs", "activities",
)

def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.create_table("rate_limits",
            sa.Column("key", sa.String(64), primary_key=True),
            sa.Column("window_start", sa.BigInteger(), nullable=False),
            sa.Column("hits", sa.Integer(), nullable=False))
        op.execute('ALTER TABLE "rate_limits" ENABLE ROW LEVEL SECURITY')
        op.create_table("media_objects",
            sa.Column("name", sa.String(100), primary_key=True),
            sa.Column("content", sa.LargeBinary(), nullable=False))
        op.execute('ALTER TABLE "media_objects" ENABLE ROW LEVEL SECURITY')

def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.drop_table("media_objects")
        op.drop_table("rate_limits")
        for table in TABLES:
            op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
