"""One trusted team per deployment. Only explicitly shared graphs reach SQLite."""

import base64
import json
import os
import secrets
import sqlite3
from contextlib import closing

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict

router = APIRouter(prefix="/team")


def accounts():
    if "MEO_USERS" not in os.environ:
        return {}
    users = json.loads(os.environ["MEO_USERS"])
    if (
        not isinstance(users, dict)
        or not users
        or any(
            not name.isascii()
            or ":" in name
            or not name.strip()
            or not isinstance(password, str)
            or len(password) < 16
            or not password.isascii()
            for name, password in users.items()
        )
    ):
        raise ValueError(
            "MEO_USERS requires named ASCII accounts with passwords of at least 16 characters."
        )
    return users


USERS = accounts()


async def authenticate(request: Request, call_next):
    user = "Local"
    if USERS:
        try:
            scheme, encoded = request.headers.get("authorization", "").split()
            user, password = (
                base64.b64decode(encoded, validate=True).decode("ascii").split(":", 1)
            )
            valid = (
                scheme.lower() == "basic"
                and user in USERS
                and secrets.compare_digest(USERS[user], password)
            )
        except ValueError:
            valid = False
        if not valid:
            return JSONResponse(
                {"detail": "Sign in required"},
                401,
                headers={"WWW-Authenticate": 'Basic realm="MeoStudio"'},
            )
    request.state.user = user
    response = await call_next(request)
    if USERS:
        response.headers["Cache-Control"] = "no-store"
    return response


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    type: str = Field(pattern="^[a-z0-9_-]{1,40}$")
    source: int | None = Field(None, alias="from", ge=0, le=15)
    text: str = Field("", max_length=2000)


class Share(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"\S")
    nodes: list[Step] = Field(min_length=1, max_length=16)
    revision: int = Field(ge=0, le=1000000)


class Comment(BaseModel):
    text: str = Field(min_length=1, max_length=1000, pattern=r"\S")


def connect():
    db = sqlite3.connect(os.getenv("MEO_DB", "team.db"))
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS flows(id INTEGER PRIMARY KEY,name TEXT,author TEXT,revision INTEGER,nodes TEXT);
    CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,flow INTEGER,author TEXT,body TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    return db


@router.get("")
def index(request: Request):
    with closing(connect()) as db:
        return {
            "user": request.state.user,
            "shared": bool(USERS),
            "flows": [
                dict(r)
                for r in db.execute(
                    "SELECT id,name,author,revision FROM flows ORDER BY id DESC"
                )
            ],
        }


@router.get("/{uid}")
def read(uid: int):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM flows WHERE id=?", (uid,)).fetchone()
        if not row:
            raise HTTPException(404, "Workflow not found.")
        return {
            **dict(row),
            "nodes": json.loads(row["nodes"]),
            "comments": [
                dict(r)
                for r in db.execute(
                    "SELECT author,body,created FROM notes WHERE flow=? ORDER BY id",
                    (uid,),
                )
            ],
        }


@router.post("/{uid}")
def publish(uid: int, job: Share, request: Request):
    for i, node in enumerate(job.nodes):
        if (i == 0 and (node.type != "brief" or node.source is not None)) or (
            i and (node.type == "brief" or node.source is None or node.source >= i)
        ):
            raise HTTPException(422, "Invalid workflow connections.")
    data = json.dumps(
        [n.model_dump(by_alias=True, exclude_none=True) for n in job.nodes]
    )
    args = (job.name, request.state.user, data)
    with closing(connect()) as db, db:
        if not uid and not job.revision:
            uid = db.execute(
                "INSERT INTO flows(name,author,nodes,revision) VALUES(?,?,?,1)", args
            ).lastrowid
        elif not db.execute(
            "UPDATE flows SET name=?,author=?,nodes=?,revision=revision+1 WHERE id=? AND revision=?",
            (*args, uid, job.revision),
        ).rowcount:
            raise HTTPException(
                409,
                "A teammate updated this workflow. Save a new copy or load their changes.",
            )
    return {"id": uid, "revision": job.revision + 1}


@router.post("/{uid}/comments")
def comment(uid: int, job: Comment, request: Request):
    with closing(connect()) as db, db:
        if not db.execute(
            "INSERT INTO notes(flow,author,body) SELECT id,?,? FROM flows WHERE id=?",
            (request.state.user, job.text, uid),
        ).rowcount:
            raise HTTPException(404, "Workflow not found.")
    return {"ok": True}
