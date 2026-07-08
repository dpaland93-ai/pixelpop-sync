from datetime import datetime, timedelta, timezone

from . import auth, config, transform
from .auth import LoginError
from .photolab_client import AuthExpiredError, PhotolabClient
from .repo import SupabaseRepo


def run():
    repo = SupabaseRepo()

    if not repo.acquire_lock():
        print("Another run is still in progress, skipping this trigger.")
        return

    from_date = None
    to_date = None
    run_id = None

    try:
        watermark = repo.get_watermark()
        from_date = watermark - timedelta(days=config.LOOKBACK_DAYS)
        to_date = datetime.now(timezone.utc)

        run_id = repo.start_run(from_date, to_date)

        token = auth.login(config.PHOTO_EMAIL, config.PHOTO_PASSWORD)
        client = PhotolabClient(token)
        raw_rows = client.fetch_transactions(from_date, to_date)
        print(f"TOTAL ROWS FETCHED: {len(raw_rows)}")

        valid_rows = []
        dead_rows = []
        for raw in raw_rows:
            row = transform.raw_to_row(raw)
            if row is None:
                dead_rows.append(raw)
            else:
                valid_rows.append(row)

        if valid_rows:
            repo.upsert_transactions(valid_rows)

        repo.log_dead_letters(run_id, dead_rows)

        if valid_rows:
            new_watermark = max(
                datetime.fromisoformat(r["transaction_time"].replace("Z", "+00:00"))
                for r in valid_rows
            )
            repo.advance_watermark(new_watermark)

        repo.finish_run(
            run_id,
            status="success",
            rows_fetched=len(raw_rows),
            rows_upserted=len(valid_rows),
        )
        print(f"DONE. Upserted {len(valid_rows)} rows, {len(dead_rows)} sent to dead letter.")

    except (AuthExpiredError, LoginError) as e:
        print(f"AUTH EXPIRED: {e}")
        if run_id is not None:
            repo.finish_run(run_id, status="auth_expired", error_message=str(e))
        raise

    except Exception as e:
        print(f"SYNC FAILED: {e}")
        if run_id is not None:
            repo.finish_run(run_id, status="failed", error_message=str(e))
        raise

    finally:
        repo.release_lock()


if __name__ == "__main__":
    run()
