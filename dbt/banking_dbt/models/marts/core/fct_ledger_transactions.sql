{{ config(materialized='table') }}

with transaction_currency as (
select LEDGER_TRANSACTION_ID, CURRENCY
from {{ ref('stg_ledger_entries') }}
group by LEDGER_TRANSACTION_ID,CURRENCY
),
final as (
select
    t.LEDGER_TRANSACTION_ID,
    t.TRANSFER_ID,
    t.TRANSACTION_TYPE,
    t.TRANSACTION_STATUS,

    TO_NUMBER( TO_CHAR(t.POSTED_AT::DATE, 'YYYYMMDD')) as TRANSACTION_DATE_KEY,

    c.CURRENCY,

    t.TOTAL_DEBIT,
    t.TOTAL_CREDIT,
    t.ENTRY_COUNT,

    case when t.TOTAL_DEBIT = t.TOTAL_CREDIT then TRUE else FALSE end as IS_BALANCED
from {{ ref('int_ledger_transactions_enriched') }} t

left join transaction_currency c on t.LEDGER_TRANSACTION_ID = c.LEDGER_TRANSACTION_ID
)

select * from final