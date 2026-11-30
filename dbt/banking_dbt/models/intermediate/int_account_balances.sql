{{ config(materialized='view') }}

with ledger_summary as (

    select
        ACCOUNT_ID,
        CURRENCY,
        SUM(case when ENTRY_TYPE = 'DEBIT' then AMOUNT else 0 end) as TOTAL_DEBIT,
        SUM(case when ENTRY_TYPE = 'CREDIT' then AMOUNT else 0 end) as TOTAL_CREDIT,
        COUNT(*) as LEDGER_ENTRY_COUNT
    from {{ ref('stg_ledger_entries') }}

    group by ACCOUNT_ID,CURRENCY
)

select
a.ACCOUNT_ID,
a.CUSTOMER_ID,
a.ACCOUNT_NUMBER,
a.ACCOUNT_TYPE,
a.CURRENCY,
a.BALANCE as CURRENT_BALANCE,
a.STATUS as ACCOUNT_STATUS,

COALESCE(l.TOTAL_DEBIT, 0) as TOTAL_DEBIT,
COALESCE(l.TOTAL_CREDIT, 0) as TOTAL_CREDIT,

COALESCE(l.TOTAL_CREDIT, 0) - COALESCE(l.TOTAL_DEBIT, 0) as NET_LEDGER_MOVEMENT,

COALESCE(l.LEDGER_ENTRY_COUNT, 0) as LEDGER_ENTRY_COUNT

from {{ ref('stg_accounts') }} as a

left join ledger_summary as l on a.ACCOUNT_ID = l.ACCOUNT_ID and a.CURRENCY = l.CURRENCY