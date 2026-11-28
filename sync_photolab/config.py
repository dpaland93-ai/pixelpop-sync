import os

from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
PHOTO_EMAIL = os.getenv("PHOTO_EMAIL")
PHOTO_PASSWORD = os.getenv("PHOTO_PASSWORD")

# Dashboard v1 (api.photolabtech.com) was shut down on 2026-11-25 and now
# answers every call with HTTP 410. These are the Dashboard V2 endpoints.
PHOTOLAB_AUTH_URL = "https://apiv2.photolabtech.com/api/v1/auth/login"
PHOTOLAB_BASE_URL = "https://apiv2.photolabtech.com/api/v1/transactions"
# V2 caps pageSize at 100 (larger values are silently clamped).
PAGE_SIZE = 100

# How far back to re-fetch every run, to catch status transitions
# (pending -> settlement) on transactions created before the watermark.
LOOKBACK_DAYS = 3

# Stop treating a run as "in progress" after this long, in case a previous
# run crashed without releasing its lock.
LOCK_TIMEOUT_MINUTES = 10

UPSERT_BATCH_SIZE = 500
