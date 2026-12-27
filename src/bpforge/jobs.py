import json
import sqlite3
import time
import uuid
from contextlib import contextmanager

from pydantic import Field

from .domain import Conversion, Failure, Request
from .imaging import convert
from .scene import Scene, compose
from .storage import ROOT, digest, read_input


class Batch(Request):
    items: list[Conversion | Scene] = Field(min_length=1, max_length=100)
    idempotency_key: str | None = Field(None, min_length=1, max_length=128)
    video: bool = False


@contextmanager
def db():
    if ROOT.is_symlink():
        raise Failure("ERR_ACCESS")
    ROOT.mkdir(mode=0o700, exist_ok=True)
    path = ROOT / "queue.sqlite"
    if path.is_symlink():
        raise Failure("ERR_ACCESS")
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,key TEXT UNIQUE,signature TEXT,cancel INTEGER DEFAULT 0)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS items(job TEXT,idx INTEGER,state TEXT,request TEXT,video INTEGER,hashes TEXT,token TEXT,expires REAL,attempt INTEGER DEFAULT 0,result TEXT,PRIMARY KEY(job,idx))"
        )
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    finally:
        conn.close()


def fingerprints(item):
    hashes = {}
    if isinstance(item, Conversion):
        for field in ("input_uri", "subject", "architecture", "openings"):
            uri = getattr(item, field)
            if uri:
                try:
                    hashes[uri] = digest(read_input(uri))
                except Failure as e:
                    hashes[uri] = e.code
    return hashes


def submit(batch):
    rows = [
        (
            item.model_dump_json(exclude_unset=True),
            json.dumps(fingerprints(item), sort_keys=True),
        )
        for item in batch.items
    ]
    signature = digest(json.dumps([rows, batch.video]).encode())
    job = uuid.uuid4().hex
    with db() as c:
        prior = c.execute(
            "SELECT * FROM jobs WHERE key=?", (batch.idempotency_key,)
        ).fetchone()
        if prior:
            if signature != prior["signature"]:
                raise Failure("ERR_CONFLICT")
            return {"job_id": prior["id"]}
        if (
            c.execute(
                "SELECT count(*) FROM items WHERE state IN ('running','queued')"
            ).fetchone()[0]
            + len(rows)
            > 200
        ):
            raise Failure("ERR_QUEUE_FULL")
        c.execute(
            "INSERT INTO jobs(id,key,signature) VALUES(?,?,?)",
            (job, batch.idempotency_key, signature),
        )
        c.executemany(
            "INSERT INTO items(job,idx,state,request,video,hashes) VALUES(?,?,'queued',?,?,?)",
            [(job, i, r, batch.video, h) for i, (r, h) in enumerate(rows)],
        )
    return {"job_id": job}


def status(job_id, cancel=False, cursor=0):
    with db() as c:
        if not c.execute("SELECT 1 FROM jobs WHERE id=?", (job_id,)).fetchone():
            raise Failure("ERR_ACCESS")
        if cancel:
            c.execute(
                "UPDATE items SET state='cancelled' WHERE job=? AND state IN ('queued','running')",
                (job_id,),
            )
        counts = dict(
            c.execute(
                "SELECT state,count(*) FROM items WHERE job=? GROUP BY state", (job_id,)
            )
        )
        rows = c.execute(
            "SELECT idx,state,result FROM items WHERE job=? ORDER BY idx LIMIT 50 OFFSET ?",
            (job_id, cursor),
        )
        items = [
            {"index": r[0], "state": r[1], "result": json.loads(r[2]) if r[2] else None}
            for r in rows
        ]
    state = next((s for s in ("running", "queued", "cancelled") if s in counts), None)
    if not state:
        state = "partial" if len(counts) > 1 else next(iter(counts))
    return {
        "job_id": job_id,
        "state": state,
        "counts": counts,
        "items": items,
        "next_cursor": cursor + 50 if cursor + 50 < sum(counts.values()) else None,
    }


def work():
    token = uuid.uuid4().hex
    with db() as c:
        c.execute(
            "UPDATE items SET state=CASE WHEN attempt>=2 THEN 'failed' ELSE 'queued' END WHERE state='running' AND expires<?",
            (time.time(),),
        )
        row = c.execute(
            "SELECT rowid,* FROM items WHERE state='queued' ORDER BY rowid LIMIT 1"
        ).fetchone()
        if not row:
            return False
        c.execute(
            "UPDATE items SET state='running',token=?,expires=?,attempt=attempt+1 WHERE rowid=?",
            (token, time.time() + 900, row["rowid"]),
        )

    def stopped():
        with db() as c:
            return not c.execute(
                "SELECT 1 FROM items WHERE token=? AND state='running'", (token,)
            ).fetchone()

    def checked(uri):
        data = read_input(uri)
        if digest(data) != json.loads(row["hashes"])[uri]:
            raise Failure("ERR_CONFLICT")
        return data

    try:
        data = json.loads(row["request"])
        if "input_uri" in data:
            result = convert(Conversion(**data), reader=checked)
        else:
            result = compose(Scene(**data), bool(row["video"]), cancel=stopped)
    except Failure as e:
        result = e.result()
    except (OSError, ValueError):
        result = Failure("ERR_IO").result()
    with db() as c:
        c.execute(
            "UPDATE items SET state=?,result=? WHERE token=? AND state='running'",
            ("failed" if "error" in result else "succeeded", json.dumps(result), token),
        )
    return True
