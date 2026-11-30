{{config(materialized='view')}}
with events as (
    select 
    TOPIC,
    PARTITION_ID , 
    KAFKA_OFFSET ,
    EVENT:payload:after as after,
    EVENT:payload:op::STRING as op,
    EVENT:payload:source:lsn::NUMBER as source_lsn,
    EVENT:payload:ts_ms::NUMBER as event_timestamp_ms,
    LOADED_AT

    from {{source("banking_raw" , "raw_cdc_events")}}
    where TOPIC = 'banking.banking.transfers'
),
deduplicated as (
    select * , ROW_NUMBER() over (partition by after:transfer_id::NUMBER order by source_lsn desc , KAFKA_OFFSET desc) as rnk
    from events
    where after:transfer_id  is not null 
)
select 
after:transfer_id::NUMBER as TRANSFER_ID,
after:source_account_id::NUMBER as SOURCE_ACCOUNT_ID,
after:destination_account_id::NUMBER as DESTINATION_ACCOUNT_ID,
{{decode_debezium_decimal("after:amount::STRING")}} as AMOUNT,
after:currency::STRING as CURRENCY,
after:status::STRING as STATUS,
after:reference_number::STRING as REFERENCE_NUMBER,
after:idempotency_key::STRING as IDEMPOTENCY_KEY,
after:description::STRING as DESCRIPTION,
TRY_TO_TIMESTAMP_TZ(after:created_at::STRING) as CREATED_AT,
TRY_TO_TIMESTAMP_TZ(after:completed_at::STRING) as COMPLETED_AT,
SOURCE_LSN,
OP,
LOADED_AT
from deduplicated 
where rnk = 1 and op != 'd'



