from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""
    alter table users add column display_name varchar(60) not null default '';
    create table resumes (
        id bigint generated always as identity primary key,
        owner_id bigint not null references users on delete cascade,
        name varchar(60) not null,
        unique(owner_id, name), unique(owner_id, id)
    );
    create table resume_versions (
        id bigint generated always as identity primary key,
        owner_id bigint not null,
        resume_id bigint not null,
        number integer not null check(number > 0),
        fingerprint bytea not null,
        created_at timestamptz not null default now(),
        foreign key(owner_id, resume_id) references resumes(owner_id,id) on delete cascade,
        unique(resume_id, number), unique(resume_id, fingerprint), unique(owner_id,id)
    );
    alter table analyses add column version_id bigint,
        add foreign key(owner_id,version_id) references resume_versions(owner_id,id)
        on delete set null (version_id);
    create index analyses_version on analyses(version_id);
    """)


def downgrade():
    op.execute("""
    alter table analyses drop column version_id;
    drop table resume_versions, resumes;
    alter table users drop column display_name;
    """)
