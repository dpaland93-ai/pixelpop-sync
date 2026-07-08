import os
import requests

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

# =========================
# CONFIG
# =========================

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
PHOTO_TOKEN = os.getenv("PHOTO_TOKEN")

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)

# =========================
# GET ALL TRANSACTIONS
# =========================

all_rows = []

page = 1

while True:

    url = (
        f"https://api.photolabtech.com/kiosk/transactions"
        f"?fromDate=2026-01-01"
        f"&toDate=2026-12-31"
        f"&startTime=00:00"
        f"&endTime=23:59"
        f"&status="
        f"&kioskId="
        f"&pageSize=1000"
        f"&pageNumber={page}"
        f"&firstLoad=false"
    )

    response = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {PHOTO_TOKEN}"
        }
    )

    data = response.json()

    rows = data["data"]["data"]

    print(f"Page {page}: {len(rows)} rows")

    if len(rows) == 0:
        break

    all_rows.extend(rows)

    if len(rows) < 1000:
        break

    page += 1

print(f"TOTAL ROWS: {len(all_rows)}")

# =========================
# PREPARE PAYLOAD
# =========================

payload = []

for row in all_rows:

    payload.append({
        "transaction_id": row.get("transactionId"),
        "picture_id": row.get("pictureId"),
        "biller_id": row.get("billerId"),
        "status": row.get("status"),
        "quantity": row.get("quantity"),
        "transaction_time": row.get("time"),
        "settlement_date": row.get("settlementDate"),
        "gross_price": row.get("grossPrice"),
        "kiosk_name": row.get("kioskName"),
        "voucher": row.get("voucher"),
        "print_count": row.get("printCount"),
        "supplier": row.get("supplier"),
        "transaction_type": row.get("transactionType")
    })

print(f"READY TO UPLOAD: {len(payload)}")

# =========================
# INSERT TO SUPABASE
# =========================

BATCH_SIZE = 500

for i in range(0, len(payload), BATCH_SIZE):

    batch = payload[i:i+BATCH_SIZE]

    print(
        f"Uploading Batch {i//BATCH_SIZE + 1} "
        f"({len(batch)} rows)"
    )

    supabase.table("transactions").insert(
        batch
    ).execute()

print("DONE 🚀")