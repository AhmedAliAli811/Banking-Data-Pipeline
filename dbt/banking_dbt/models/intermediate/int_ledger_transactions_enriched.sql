
{{ config(materialized='view') }}

with entries_summary as (

    select
        LEDGER_TRANSACTION_ID,
        COUNT(*) as ENTRY_COUNT,
        COUNT(DISTINCT ACCOUNT_ID) as AFFECTED_ACCOUNTS,
        SUM(AMOUNT) as TOTAL_ENTRY_AMOUNT,
        SUM(case when ENTRY_TYPE = 'DEBIT' then AMOUNT else 0 end) as TOTAL_DEBIT,
        SUM( case when ENTRY_TYPE = 'CREDIT' then AMOUNT else 0 end) as TOTAL_CREDIT
    from {{ ref('stg_ledger_entries') }}
    group by LEDGER_TRANSACTION_ID
)

select
t.LEDGER_TRANSACTION_ID,
t.TRANSFER_ID,
t.TRANSACTION_TYPE,
t.STATUS as TRANSACTION_STATUS,
t.REVERSAL_OF,
t.POSTED_AT,
t.CREATED_AT,

COALESCE(e.ENTRY_COUNT, 0) as ENTRY_COUNT,
COALESCE(e.AFFECTED_ACCOUNTS, 0) as AFFECTED_ACCOUNTS,
e.TOTAL_ENTRY_AMOUNT,
e.TOTAL_DEBIT,
e.TOTAL_CREDIT,
COALESCE(e.TOTAL_DEBIT, 0) - COALESCE(e.TOTAL_CREDIT, 0) AS DEBIT_CREDIT_DIFFERENCE
from {{ ref('stg_ledger_transactions') }} as t
left join entries_summary as e on t.LEDGER_TRANSACTION_ID = e.LEDGER_TRANSACTION_ID
