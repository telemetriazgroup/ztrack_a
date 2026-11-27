"""
Worker de jobs apiok — proceso separado del HTTP :9051.

    python -m apiok.worker

Reclama jobs pending/claimed y ejecuta runners sin bloquear uvicorn.
"""
from __future__ import annotations

import asyncio
import os
import signal

from apiok.jobs import (
    append_event,
    claim_next_job,
    execute_claimed_job,
    mark_stale_jobs,
)

_shutdown = False


def _handle(signum, frame):
    global _shutdown
    _shutdown = True


async def run_worker_loop() -> None:
    global _shutdown
    poll = float(os.getenv("APIOK_WORKER_POLL_SECONDS", "1.0"))
    print(f"[apiok_worker] iniciado poll={poll}s", flush=True)
    idle_cycles = 0
    while not _shutdown:
        try:
            if idle_cycles % 30 == 0:
                n = await mark_stale_jobs()
                if n:
                    print(f"[apiok_worker] stalled_marked={n}", flush=True)
            doc = await claim_next_job()
            if not doc:
                idle_cycles += 1
                await asyncio.sleep(poll)
                continue
            idle_cycles = 0
            job_id = doc.get("job_id")
            tipo = doc.get("tipo")
            print(f"[apiok_worker] running {tipo} job_id={job_id}", flush=True)
            await append_event(job_id, "info", "Worker reclamó el job")
            result = await execute_claimed_job(doc)
            print(
                f"[apiok_worker] finished {tipo} status={result.get('status')} job_id={job_id}",
                flush=True,
            )
        except asyncio.CancelledError:
            break
        except Exception as exc:
            print(f"[apiok_worker] error: {type(exc).__name__}: {exc}", flush=True)
            await asyncio.sleep(2.0)
    print("[apiok_worker] shutdown", flush=True)


def main() -> None:
    signal.signal(signal.SIGTERM, _handle)
    signal.signal(signal.SIGINT, _handle)
    # Forzar load de dotenv / mongo via apiok.database al importar jobs
    asyncio.run(run_worker_loop())


if __name__ == "__main__":
    main()
