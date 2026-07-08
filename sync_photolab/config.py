import os

from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
PHOTO_EMAIL = os.getenv("PHOTO_EMAIL")
PHOTO_PASSWORD = os.getenv("PHOTO_PASSWORD")

PHOTOLAB_AUTH_URL = "https://api.photolabtech.com/auth"
PHOTOLAB_BASE_URL = "https://api.photolabtech.com/kiosk/transactions"
PAGE_SIZE = 1000

# How far back to re-fetch every run, to catch status transitions
# (pending -> settlement) on transactions created before the watermark.
LOOKBACK_DAYS = 3

# Stop treating a run as "in progress" after this long, in case a previous
# run crashed without releasing its lock.
LOCK_TIMEOUT_MINUTES = 10

UPSERT_BATCH_SIZE = 500
