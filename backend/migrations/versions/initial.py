from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    create table users (
        id bigint generated always as identity primary key,
        email varchar(254) unique not null,
        password_hash text not null,
        created_at timestamptz not null default now()
    );
    create table sessions (
        digest text primary key,
        owner_id bigint not null references users on delete cascade,
        expires timestamptz not null default now()+interval '8 hours'
    );
    create index sessions_owner on sessions(owner_id);
    create table analyses (
        id bigint generated always as identity primary key,
        owner_id bigint not null references users on delete cascade,
        label varchar(100) not null,
        job text not null,
        findings jsonb not null,
        created_at timestamptz not null default now()
    );
    create index analyses_owner on analyses(owner_id,id desc);
    """)


def downgrade():
    op.execute("drop table analyses,sessions,users")
