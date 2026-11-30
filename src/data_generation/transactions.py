import random 
from decimal import Decimal

def generate_transfer(accounts):
    src , dest = random.sample(accounts , 2)

    amount = Decimal(str(random.uniform(1 , 70000))).quantize(Decimal("0.0001"))

    return {
        "source_account_id":src["account_id"],
        "destination_account_id":dest["account_id"],
        "amount":amount,
        "currency":src["currency"]
    }


def execute_transfer(conn , transfer):
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                select account_id , balance , currency , status
                from banking.accounts
                where account_id in (%s,%s)
                for update
                """
                , (
                    transfer["source_account_id"],
                    transfer["destination_account_id"]
                )
            )
            accounts = {}
            for row in cur.fetchall():
                accounts[row[0]] = {
                    "balance":row[1],
                    "currency": row[2].strip(),
                    "status": row[3],
                }

            src_account = accounts[transfer["source_account_id"]]
            dest_account = accounts[transfer["destination_account_id"]]

            successful = (
             src_account["status"] == "ACTIVE" and dest_account["status"] == "ACTIVE"
             and src_account["balance"] >= transfer["amount"]
             and src_account["currency"] == dest_account["currency"]
            )

            cur.execute(
                """
                insert into banking.transfers (
                    source_account_id,
                    destination_account_id,
                    amount,
                    currency,
                    status,
                    completed_at,
                    idempotency_key
                )
                values (%s,%s,%s,%s,%s,CURRENT_TIMESTAMP , gen_random_uuid())
                returning transfer_id
                """
                , (
                    transfer["source_account_id"],
                    transfer["destination_account_id"],
                    transfer["amount"],
                    transfer["currency"],
                    "COMPLETED" if successful else "FAILED"
                )
            )
            transfer_id = cur.fetchone()[0]

            if not successful:
                return {
                    "transfer_id": transfer_id,
                    "status": "FAILED",
                }


            cur.execute(
                """
                insert into banking.ledger_transactions (
                    transfer_id,
                    transaction_type,
                    status,
                    posted_at
                )
                values (%s,%s,%s  , CURRENT_TIMESTAMP)
                returning ledger_transaction_id
                """,
                (transfer_id,"TRANSFER" , "POSTED"),
            )
            ledger_id = cur.fetchone()[0]

            # Insert debit and credit entries
            cur.executemany(
                """
                insert into banking.ledger_entries (
                    ledger_transaction_id,
                    account_id,
                    entry_type,
                    amount,
                    currency
                )
                values (%s, %s, %s, %s, %s)
                """,
                [
                    (
                        ledger_id,
                        transfer["source_account_id"],
                        "DEBIT",
                        transfer["amount"],
                        transfer["currency"],
                    ),
                    (
                        ledger_id,
                        transfer["destination_account_id"],
                        "CREDIT",
                        transfer["amount"],
                        transfer["currency"],
                    ),
                ],
            )

            # Update balances
            cur.execute(
                """
                update banking.accounts
                set balance = case
                    when account_id = %s then balance - %s
                    when account_id = %s then balance + %s
                end,
                updated_at = CURRENT_TIMESTAMP
                where account_id IN (%s, %s)
                """,
                (
                    transfer["source_account_id"],
                    transfer["amount"],
                    transfer["destination_account_id"],
                    transfer["amount"],
                    transfer["source_account_id"],
                    transfer["destination_account_id"],
                ),
            )

            return {
                "transfer_id": transfer_id,
                "ledger_transaction_id": ledger_id,
                "status": "COMPLETED",
            }