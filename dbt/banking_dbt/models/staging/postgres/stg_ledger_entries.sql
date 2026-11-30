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
    where TOPIC = 'banking.banking.ledger_entries'
),
deduplicated as (
    select * , ROW_NUMBER() over (partition by after:ledger_entry_id::NUMBER order by source_lsn desc , KAFKA_OFFSET desc) as rnk
    from events
    where after:ledger_entry_id   is not null 
)
select 
after:ledger_entry_id::NUMBER as LEDGER_ENTRY_ID,
after:ledger_transaction_id::NUMBER as LEDGER_TRANSACTION_ID,
after:account_id::NUMBER as ACCOUNT_ID,
{{decode_debezium_decimal("after:amount::STRING")}} as AMOUNT,
after:currency::STRING as CURRENCY,
after:entry_type::STRING as ENTRY_TYPE,
TRY_TO_TIMESTAMP_TZ(after:created_at::STRING) as CREATED_AT,
SOURCE_LSN,
OP,
LOADED_AT
from deduplicated 
where rnk = 1 and op != 'd'
    


