import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager

from pydantic import Field

from .domain import Conversion, Failure, Request
from .scene import Scene
from .storage import ROOT, artifact, digest, read_input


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
            "SELECT idx,state,result,attempt,expires FROM items WHERE job=? ORDER BY idx LIMIT 50 OFFSET ?",
            (job_id, cursor),
        )
        items = [
            {
                "index": r[0],
                "state": r[1],
                "result": json.loads(r[2]) if r[2] else None,
                "attempt": r[3],
                "lease_until": r[4] if r[1] == "running" else None,
            }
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


LEASE_SECONDS = 60
ITEM_TIMEOUT = 900


def claim():
    """Serialize ownership changes and cap automatic crash recovery at one replay."""
    token = uuid.uuid4().hex
    with db() as c:
        now = time.time()
        c.execute(
            """UPDATE items SET state=CASE WHEN attempt>=2 THEN 'failed' ELSE 'queued' END,
               result=CASE WHEN attempt>=2 THEN ? ELSE NULL END,token=NULL,expires=NULL
               WHERE state='running' AND expires<?""",
            (json.dumps(Failure("ERR_TIMEOUT", "lease").result()), now),
        )
        row = c.execute(
            "SELECT rowid,* FROM items WHERE state='queued' ORDER BY rowid LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        c.execute(
            "UPDATE items SET state='running',token=?,expires=?,attempt=attempt+1 WHERE rowid=?",
            (token, now + LEASE_SECONDS, row["rowid"]),
        )
        return token, dict(row)


def renew(token):
    with db() as c:
        now = time.time()
        return (
            c.execute(
                "UPDATE items SET expires=? WHERE token=? AND state='running' AND expires>=?",
                (now + LEASE_SECONDS, token, now),
            ).rowcount
            == 1
        )


def complete(token, result):
    with db() as c:
        return (
            c.execute(
                "UPDATE items SET state=?,result=?,expires=NULL WHERE token=? AND state='running' AND expires>=?",
                (
                    "failed" if "error" in result else "succeeded",
                    json.dumps(result),
                    token,
                    time.time(),
                ),
            ).rowcount
            == 1
        )


def prior_output(row):
    with db() as c:
        prior = c.execute(
            """SELECT result FROM items WHERE job=? AND request=? AND hashes=? AND video=? AND state='succeeded' LIMIT 1""",
            (row["job"], row["request"], row["hashes"], row["video"]),
        ).fetchone()
    if prior:
        result = json.loads(prior[0])
        try:
            for uri in result["artifacts"].values():
                artifact(uri)
        except Failure:
            return None
        return result
    return None


def supervise(token, row, timeout):
    """Keep native decoders and FFmpeg outside the long-lived queue process."""
    payload = json.dumps({k: row[k] for k in ("request", "hashes", "video")})
    deadline = time.monotonic() + timeout
    with subprocess.Popen(
        [sys.executable, "-I", "-m", "bpforge.item"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        text=True,
    ) as child:
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise Failure("ERR_TIMEOUT", "worker")
                try:
                    output, _ = child.communicate(payload, timeout=min(2, remaining))
                    if child.returncode:
                        raise Failure("ERR_WORKER")
                    return json.loads(output)
                except subprocess.TimeoutExpired:
                    payload = None
                    if not renew(token):
                        raise Failure("ERR_CANCELLED")
        finally:
            if child.poll() is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


def work(timeout=ITEM_TIMEOUT):
    pair = claim()
    if not pair:
        return False
    token, row = pair
    try:
        result = prior_output(row) or supervise(token, row, timeout)
    except Failure as e:
        result = e.result()
    except (OSError, ValueError):
        result = Failure("ERR_IO").result()
    complete(token, result)
    return True
