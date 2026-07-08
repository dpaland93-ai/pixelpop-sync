from typing import Optional


def raw_to_row(raw: dict) -> Optional[dict]:
    """Map a raw Photolab transaction into a transactions table row.

    Returns None if the row is missing fields we can't operate without.
    `pictureId` is the only field that's reliably present and unique even
    for voucher transactions (transactionId = "-"), so it's required.
    """
    picture_id = raw.get("pictureId")
    transaction_time = raw.get("time")

    if not picture_id or not transaction_time:
        return None

    return {
        "picture_id": picture_id,
        "transaction_id": raw.get("transactionId"),
        "biller_id": raw.get("billerId"),
        "status": raw.get("status"),
        "quantity": raw.get("quantity"),
        "transaction_time": transaction_time,
        "settlement_date": raw.get("settlementDate"),
        "gross_price": raw.get("grossPrice"),
        "kiosk_name": raw.get("kioskName"),
        "voucher": raw.get("voucher"),
        "print_count": raw.get("printCount"),
        "supplier": raw.get("supplier"),
        "transaction_type": raw.get("transactionType"),
        "raw_payload": raw,
    }
