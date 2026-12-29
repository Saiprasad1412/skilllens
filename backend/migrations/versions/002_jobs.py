from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
    create table jobs (
        id bigint generated always as identity primary key,
        owner_id bigint not null references users on delete cascade,
        version integer not null default 1,
        created_at timestamptz not null default now()
    );
    create index jobs_owner on jobs(owner_id,id desc);
    create table job_versions (
        job_id bigint not null references jobs on delete cascade,
        version integer not null,
        title varchar(100) not null,
        job varchar(6000) not null,
        updated_at timestamptz not null default now(),
        primary key(job_id,version)
    );
    """)


def downgrade():
    op.execute("drop table job_versions,jobs")
