
import random
from datetime import datetime, timedelta

from database import get_db_connection
from customers import generate_customer
from accounts import generate_account
from transactions import generate_transfer, execute_transfer


CUSTOMERS_COUNT = 1000
ACCOUNTS_COUNT = 1500
TRANSFERS_COUNT = 10000


def seed_customers(conn):
    customer_ids = []

    with conn.cursor() as cur:
        for customer_id in range(CUSTOMERS_COUNT):
            customer = generate_customer(customer_id + 1)

            cur.execute(
                """
                insert into banking.customers (
                    first_name,
                    last_name,
                    email,
                    phone,
                    date_of_birth,
                    status
                )
                values (%s, %s, %s, %s, %s, %s)
                returning customer_id
                """,
                (
                    customer["first_name"],
                    customer["last_name"],
                    customer["email"],
                    customer["phone"],
                    customer["date_of_birth"],
                    customer["status"],
                ),
            )

            customer_ids.append(cur.fetchone()[0])

    conn.commit()
    return customer_ids


def seed_accounts(conn, customer_ids):
    account_owners = customer_ids.copy()

    while len(account_owners) < ACCOUNTS_COUNT:
        account_owners.append(random.choice(customer_ids))

    random.shuffle(account_owners)

    accounts = []

    with conn.cursor() as cur:
        for index, customer_id in enumerate(account_owners, start=1):
            account = generate_account(customer_id, f"{index:012d}")

            cur.execute(
                """
                insert into banking.accounts (
                    customer_id,
                    account_number,
                    account_type,
                    currency,
                    balance,
                    status
                )
                values (%s, %s, %s, %s, %s, %s)
                returning account_id, balance, currency, status
                """,
                (
                    account["customer_id"],
                    account["account_number"],
                    account["account_type"],
                    account["currency"],
                    account["balance"],
                    account["status"],
                ),
            )

            row = cur.fetchone()

            accounts.append({
                "account_id": row[0],
                "balance": row[1],
                "currency": row[2].strip(),
                "status": row[3],
            })

    conn.commit()
    return accounts


def seed_transfers(conn, accounts):
    start_date = datetime.now() - timedelta(days=180)

    accounts_by_id = {
        account["account_id"]: account
        for account in accounts
    }

    for i in range(TRANSFERS_COUNT):
        transfer = generate_transfer(accounts)

        created_at = start_date + timedelta(
            seconds=random.randint(0, 180 * 24 * 60 * 60)
        )

        result = execute_transfer(conn, transfer)

        if result["status"] == "COMPLETED":
            source = accounts_by_id[transfer["source_account_id"]]
            destination = accounts_by_id[transfer["destination_account_id"]]

            source["balance"] -= transfer["amount"]
            destination["balance"] += transfer["amount"]

        with conn.cursor() as cur:
            cur.execute(
                """
                update banking.transfers
                set created_at = %s
                where transfer_id = %s
                """,
                (created_at, result["transfer_id"]),
            )

        conn.commit()

        if (i + 1) % 1000 == 0:
            print(f"Generated {i + 1}/{TRANSFERS_COUNT} transfers")


def main():
    with get_db_connection() as conn:
        print("Generating customers...")
        customer_ids = seed_customers(conn)
        print(f"Created {len(customer_ids)} customers")

        print("Generating accounts...")
        accounts = seed_accounts(conn, customer_ids)
        print(f"Created {len(accounts)} accounts")

        print("Generating historical transfers...")
        seed_transfers(conn, accounts)

    print("Historical data generation completed!")


if __name__ == "__main__":
    main()
