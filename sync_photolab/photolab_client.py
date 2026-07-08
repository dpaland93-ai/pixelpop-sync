import time
from datetime import datetime
from typing import List
from zoneinfo import ZoneInfo

import requests

from . import config

# Photolab's dashboard filters transactions by WIB (Asia/Jakarta) calendar days,
# so fromDate/toDate must be WIB dates. Using UTC dates dropped transactions that
# occurred after WIB-midnight until the UTC date caught up (~07:00 WIB).
WIB = ZoneInfo("Asia/Jakarta")


class AuthExpiredError(Exception):
    """Raised when Photolab rejects the bearer token (401/403)."""


class PhotolabClient:
    def __init__(self, token: str):
        self._headers = {"Authorization": f"Bearer {token}"}

    def fetch_transactions(self, from_date: datetime, to_date: datetime) -> List[dict]:
        all_rows: List[dict] = []
        page = 1

        while True:
            rows = self._fetch_page(from_date, to_date, page)
            print(f"Page {page}: {len(rows)} rows")

            if not rows:
                break

            all_rows.extend(rows)

            if len(rows) < config.PAGE_SIZE:
                break

            page += 1

        return all_rows

    def _fetch_page(self, from_date: datetime, to_date: datetime, page: int) -> List[dict]:
        params = {
            "fromDate": from_date.astimezone(WIB).strftime("%Y-%m-%d"),
            "toDate": to_date.astimezone(WIB).strftime("%Y-%m-%d"),
            "startTime": "00:00",
            "endTime": "23:59",
            "status": "",
            "kioskId": "",
            "pageSize": config.PAGE_SIZE,
            "pageNumber": page,
            "firstLoad": "false",
        }

        last_error = None
        for attempt in range(1, 4):
            try:
                response = requests.get(
                    config.PHOTOLAB_BASE_URL,
                    params=params,
                    headers=self._headers,
                    timeout=30,
                )

                if response.status_code in (401, 403):
                    raise AuthExpiredError(
                        f"Photolab rejected the token (HTTP {response.status_code})"
                    )

                response.raise_for_status()
                return response.json()["data"]["data"]

            except AuthExpiredError:
                raise
            except (requests.RequestException, KeyError, ValueError) as e:
                last_error = e
                if attempt < 3:
                    backoff = 2 ** attempt
                    print(f"Fetch page {page} failed ({e}), retrying in {backoff}s...")
                    time.sleep(backoff)

        raise RuntimeError(f"Failed to fetch page {page} after 3 attempts: {last_error}")
