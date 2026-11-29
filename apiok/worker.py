"""
Worker de jobs apiok — proceso separado del HTTP :9051.

    python -m apiok.worker

Variables:
  APIOK_WORKER_NAME          identidad en heartbeat / claimed_by (default apiok_worker)
  APIOK_WORKER_DOMAINS       CSV de dominios permitidos (vacío = todos)
  APIOK_WORKER_CONCURRENCY   jobs en paralelo en este proceso (default 1)
  APIOK_WORKER_POLL_SECONDS  espera cuando no hay jobs (default 1.0)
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
    _parse_domain_list,
)
from apiok.ops import ensure_indexes, touch_heartbeat

_shutdown = False


def _handle(signum, frame):
    global _shutdown
    _shutdown = True


async def run_worker_loop() -> None:
    global _shutdown
    name = (os.getenv("APIOK_WORKER_NAME") or "apiok_worker").strip() or "apiok_worker"
    domains = _parse_domain_list(os.getenv("APIOK_WORKER_DOMAINS"))
    concurrency = max(1, int(os.getenv("APIOK_WORKER_CONCURRENCY", "1") or 1))
    poll = float(os.getenv("APIOK_WORKER_POLL_SECONDS", "1.0"))
    print(
        f"[{name}] iniciado poll={poll}s concurrency={concurrency} "
        f"domains={domains or ['*']}",
        flush=True,
    )
    try:
        await ensure_indexes()
    except Exception as exc:
        print(f"[{name}] ensure_indexes: {exc}", flush=True)

    sem = asyncio.Semaphore(concurrency)
    running: set[asyncio.Task] = set()
    idle_cycles = 0

    async def _run_one(doc: dict) -> None:
        job_id = doc.get("job_id")
        tipo = doc.get("tipo")
        domain = doc.get("domain")
        print(f"[{name}] running {tipo} domain={domain} job_id={job_id}", flush=True)
        try:
            await append_event(job_id, "info", f"Worker {name} reclamó el job")
            result = await execute_claimed_job(doc)
            print(
                f"[{name}] finished {tipo} status={result.get('status')} job_id={job_id}",
                flush=True,
            )
        except Exception as exc:
            print(f"[{name}] job error {job_id}: {type(exc).__name__}: {exc}", flush=True)
        finally:
            sem.release()

    while not _shutdown:
        try:
            active = len(running)
            await touch_heartbeat(
                name,
                status="ok",
                detail=(
                    f"domains={','.join(domains) if domains else '*'} "
                    f"slots={active}/{concurrency}"
                ),
            )
            if idle_cycles % 30 == 0:
                n = await mark_stale_jobs()
                if n:
                    print(f"[{name}] stalled_marked={n}", flush=True)

            claimed_any = False
            while not _shutdown and active < concurrency:
                await sem.acquire()
                doc = await claim_next_job(domains=domains or None, worker_name=name)
                if not doc:
                    sem.release()
                    break
                claimed_any = True
                task = asyncio.create_task(_run_one(doc), name=f"{name}-{doc.get('job_id')}")
                running.add(task)
                task.add_done_callback(running.discard)
                active = len(running)

            if not claimed_any and not running:
                idle_cycles += 1
                await asyncio.sleep(poll)
            else:
                idle_cycles = 0
                if running:
                    await asyncio.wait(
                        running, timeout=poll, return_when=asyncio.FIRST_COMPLETED
                    )
                else:
                    await asyncio.sleep(poll)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            print(f"[{name}] error: {type(exc).__name__}: {exc}", flush=True)
            await asyncio.sleep(2.0)

    if running:
        await asyncio.gather(*list(running), return_exceptions=True)
    print(f"[{name}] shutdown", flush=True)


def main() -> None:
    signal.signal(signal.SIGTERM, _handle)
    signal.signal(signal.SIGINT, _handle)
    asyncio.run(run_worker_loop())


if __name__ == "__main__":
    main()
