from datetime import datetime, timedelta, timezone
from typing import List, Optional

from supabase import create_client

from . import config


class SupabaseRepo:
    def __init__(self):
        self.client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)

    # -- watermark / locking -------------------------------------------------

    def get_watermark(self) -> datetime:
        res = self.client.table("sync_state").select("watermark").eq("id", 1).single().execute()
        return datetime.fromisoformat(res.data["watermark"].replace("Z", "+00:00"))

    def acquire_lock(self) -> bool:
        res = self.client.table("sync_state").select("locked_at").eq("id", 1).single().execute()
        locked_at = res.data.get("locked_at")

        if locked_at:
            locked_dt = datetime.fromisoformat(locked_at.replace("Z", "+00:00"))
            age = datetime.now(timezone.utc) - locked_dt
            if age < timedelta(minutes=config.LOCK_TIMEOUT_MINUTES):
                return False  # another run is genuinely in progress

        self.client.table("sync_state").update(
            {"locked_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", 1).execute()
        return True

    def release_lock(self):
        self.client.table("sync_state").update({"locked_at": None}).eq("id", 1).execute()

    def advance_watermark(self, new_watermark: datetime):
        self.client.table("sync_state").update(
            {
                "watermark": new_watermark.isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", 1).execute()

    # -- transactions ---------------------------------------------------------

    def upsert_transactions(self, rows: List[dict]):
        for i in range(0, len(rows), config.UPSERT_BATCH_SIZE):
            batch = rows[i : i + config.UPSERT_BATCH_SIZE]
            print(f"Upserting batch {i // config.UPSERT_BATCH_SIZE + 1} ({len(batch)} rows)")
            self.client.table("transactions").upsert(batch, on_conflict="picture_id").execute()

    # -- run logging ------------------------------------------------------------

    def start_run(self, from_date: datetime, to_date: datetime) -> int:
        res = (
            self.client.table("sync_runs")
            .insert(
                {
                    "from_date": from_date.isoformat(),
                    "to_date": to_date.isoformat(),
                    "status": "running",
                }
            )
            .execute()
        )
        return res.data[0]["run_id"]

    def finish_run(
        self,
        run_id: int,
        status: str,
        rows_fetched: Optional[int] = None,
        rows_upserted: Optional[int] = None,
        error_message: Optional[str] = None,
    ):
        self.client.table("sync_runs").update(
            {
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "status": status,
                "rows_fetched": rows_fetched,
                "rows_upserted": rows_upserted,
                "error_message": error_message,
            }
        ).eq("run_id", run_id).execute()

    def log_dead_letters(self, run_id: int, dead_rows: List[dict]):
        if not dead_rows:
            return
        records = [
            {"run_id": run_id, "raw_payload": raw, "error": "missing pictureId or time"}
            for raw in dead_rows
        ]
        self.client.table("sync_dead_letter").insert(records).execute()
