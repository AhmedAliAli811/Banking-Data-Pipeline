
{{ config(materialized='view') }}

select
e.LEDGER_ENTRY_ID,
e.LEDGER_TRANSACTION_ID,
e.ACCOUNT_ID,
e.AMOUNT,
e.CURRENCY,
e.ENTRY_TYPE,
e.CREATED_AT as ENTRY_CREATED_AT,

a.ACCOUNT_NUMBER,
a.ACCOUNT_TYPE,
a.ACCOUNT_STATUS,

a.CUSTOMER_ID,
a.FIRST_NAME,
a.LAST_NAME,
a.EMAIL,

t.TRANSFER_ID,
t.TRANSACTION_TYPE,
t.STATUS as TRANSACTION_STATUS,
t.REVERSAL_OF,
t.POSTED_AT,
t.CREATED_AT as TRANSACTION_CREATED_AT

from {{ ref('stg_ledger_entries') }} e
left join {{ ref('int_accounts_enriched') }} a on e.ACCOUNT_ID = a.ACCOUNT_ID
left join {{ ref('stg_ledger_transactions') }} t on e.LEDGER_TRANSACTION_ID = t.LEDGER_TRANSACTION_ID
