"""One-click synthetic benchmark loader endpoint."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, status
from src.backend.api.deps import ContainerDep, DbDep, rate_limit
from src.backend.db import repositories
from src.backend.db.connection import transaction
from src.backend.pipeline.ingest import ingest_interview
from src.backend.security.tokens import generate_run_token, hash_run_token
from src.backend.security.validation import ApiDomainError

router = APIRouter(tags=["demo"])


@router.post(
    "/demo/benchmark",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("create"))],
)
def start_benchmark_demo(
    container: ContainerDep,
    conn: DbDep,
) -> dict[str, str]:
    """Create and start a run preloaded with the 12 synthetic benchmark interviews."""
    if not container.demo_enabled:
        raise ApiDomainError(
            "DEMO_DISABLED",
            "Benchmark demo mode is currently disabled.",
            status_code=403,
        )

    hyp_path = container.fixtures_dir / "hypotheses.json"
    bench_dir = container.fixtures_dir / "benchmark"
    hyps_data = json.loads(hyp_path.read_text(encoding="utf-8"))["hypotheses"]

    run_id = str(uuid.uuid4())
    raw_token = generate_run_token()
    token_hash = hash_run_token(raw_token)

    with transaction(conn):
        repositories.create_run(
            conn,
            run_id=run_id,
            token_hash=token_hash,
            hypotheses=[(str(uuid.uuid4()), str(h["text"])) for h in hyps_data],
            consent_at=repositories.utc_now_iso(),
            ttl_hours=container.settings.run_ttl_hours,
            is_demo=True,
        )
        for idx in range(1, 13):
            pid = f"P{idx:02d}"
            raw_bytes = (bench_dir / f"{pid}.txt").read_bytes()
            ing = ingest_interview(
                participant_id=pid,
                source_type="text",
                raw_bytes=raw_bytes,
                original_name=f"{pid}.txt",
            )
            iid = str(uuid.uuid4())
            repositories.add_interview(
                conn,
                interview_id=iid,
                run_id=run_id,
                participant_id=ing.participant_id,
                source_type=ing.source_type,
                original_name=ing.original_name,
                scrubbed_text=ing.scrubbed_text,
                word_count=ing.word_count,
                status=ing.status,
            )
            repositories.add_turns(
                conn,
                iid,
                [
                    {
                        "id": str(uuid.uuid4()),
                        "idx": turn.idx,
                        "speaker": turn.speaker,
                        "text": turn.text,
                        "start_char": turn.start_char,
                        "end_char": turn.end_char,
                    }
                    for turn in ing.turns
                ],
            )

    container.worker.submit(run_id)
    return {"run_id": run_id, "token": raw_token}
