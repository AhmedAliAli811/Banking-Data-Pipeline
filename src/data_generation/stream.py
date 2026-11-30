import time

from database import get_db_connection
from transactions import generate_transfer, execute_transfer


INTERVAL_SECONDS = 1


def load_accounts(conn):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT account_id, balance, currency, status
            FROM banking.accounts
            """
        )

        rows = cur.fetchall()

    return [
        {
            "account_id": row[0],
            "balance": row[1],
            "currency": row[2].strip(),
            "status": row[3],
        }
        for row in rows
    ]

def main():
    with get_db_connection() as conn:
        accounts = load_accounts(conn)
        conn.commit()
        print(f"Loaded {len(accounts)} accounts.")
        print(f"Streaming transfers every {INTERVAL_SECONDS} seconds...")
        print("Press Ctrl+C to stop.")

        try:
            while True:
                transfer = generate_transfer(accounts)
                result = execute_transfer(conn, transfer)

                if result["status"] == "COMPLETED":
                    source = next(
                        a for a in accounts
                        if a["account_id"] == transfer["source_account_id"]
                    )
                    destination = next(
                        a for a in accounts
                        if a["account_id"] == transfer["destination_account_id"]
                    )

                    source["balance"] -= transfer["amount"]
                    destination["balance"] += transfer["amount"]

                print(
                    f"Transfer ID: {result['transfer_id']} | "
                    f"Status: {result['status']} | "
                    f"Amount: {transfer['amount']} {transfer['currency']}"
                )
                conn.commit()
                time.sleep(INTERVAL_SECONDS)

        except KeyboardInterrupt:
            print("\nStreaming stopped.")
if __name__ == "__main__":
    main()