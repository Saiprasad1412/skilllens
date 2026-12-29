from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text

from .accounts import current, db

router = APIRouter(prefix="/api/v1/jobs")


class Job(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    job: str = Field(min_length=1, max_length=6000)

    @field_validator("title", "job")
    @classmethod
    def readable(cls, value):
        if not value.strip() or "\x00" in value:
            raise ValueError("Invalid text")
        return value


class Edit(Job):
    version: int = Field(ge=1, le=2147483647)


def append(c, item, version, data):
    c.execute(
        text("""insert into job_versions(job_id,version,title,job)
                values(:id,:version,:title,:job)"""),
        {"id": item, "version": version, "title": data.title.strip(), "job": data.job},
    )
    return {"id": item, "version": version}


@router.post("")
def create(data: Job, request: Request):
    with db() as c:
        item = c.scalar(text("insert into jobs(owner_id) values(:u) returning id"),
                        {"u": current(c, request).id})
        return append(c, item, 1, data)


@router.post("/{item}")
def edit(item: int, data: Edit, request: Request):
    with db() as c:
        params = {"u": current(c, request).id, "i": item}
        version = c.scalar(text("""select version from jobs
            where owner_id=:u and id=:i for update"""), params)
        if version is None:
            raise HTTPException(404, "Job not found.")
        if version != data.version:
            raise HTTPException(409, "Job changed. Reload before editing.")
        c.execute(text("update jobs set version=version+1 where owner_id=:u and id=:i"), params)
        return append(c, item, version + 1, data)


@router.get("")
def listing(request: Request, before: int = 2**63 - 1):
    with db() as c:
        return c.execute(text("""select id,title,j.version,created_at,updated_at
            from jobs j join job_versions v on v.job_id=j.id and v.version=j.version
            where owner_id=:u and id<:before order by id desc limit 30"""),
            {"u": current(c, request).id, "before": before}).mappings().all()


@router.get("/{item}")
def read(item: int, request: Request, version: int | None = None):
    with db() as c:
        row = c.execute(text("""select id,title,job,v.version,created_at,updated_at
            from jobs j join job_versions v on v.job_id=j.id
            where owner_id=:u and id=:i and v.version=coalesce(:version,j.version)"""),
            {"u": current(c, request).id, "i": item, "version": version}).mappings().first()
        if not row:
            raise HTTPException(404, "Job not found.")
        return row


@router.delete("/{item}")
def delete(item: int, request: Request):
    with db() as c:
        if not c.execute(text("delete from jobs where owner_id=:u and id=:i"),
                         {"u": current(c, request).id, "i": item}).rowcount:
            raise HTTPException(404, "Job not found.")
    return {"deleted": True}
