{{ config(materialized='table') }}

select
    t.TRANSFER_ID,
    TO_NUMBER(TO_CHAR(t.CREATED_AT::DATE, 'YYYYMMDD')) as TRANSFER_DATE_KEY,
    t.SOURCE_ACCOUNT_ID,
    t.DESTINATION_ACCOUNT_ID,
    t.SOURCE_CUSTOMER_ID,
    t.DESTINATION_CUSTOMER_ID,
    t.AMOUNT,
    t.CURRENCY,
    t.TRANSFER_STATUS,
    t.REFERENCE_NUMBER,
    t.CREATED_AT,
    t.COMPLETED_AT

from {{ ref('int_transfers_enriched') }} as t