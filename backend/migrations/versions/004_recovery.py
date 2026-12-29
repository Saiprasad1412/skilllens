from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    op.execute("""
        alter table users add column reset_digest char(64) unique,
        add column reset_until timestamptz
    """)


def downgrade():
    op.execute("alter table users drop column reset_digest, drop column reset_until")
