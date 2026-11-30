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
    where TOPIC = 'banking.banking.accounts'
),
deduplicated as (
    select * , ROW_NUMBER() over (partition by after:account_id order by source_lsn desc , KAFKA_OFFSET desc) as rnk
    from events
    where after:account_id is not null 
)
select 
after:account_id::NUMBER as ACCOUNT_ID,
after:customer_id::NUMBER as CUSTOMER_ID,
after:account_number::STRING as ACCOUNT_NUMBER,
after:account_type::STRING as ACCOUNT_TYPE,
after:currency::STRING as CURRENCY,
{{decode_debezium_decimal("after:balance::STRING")}} as BALANCE,
after:status::STRING as STATUS,
TRY_TO_TIMESTAMP_TZ(after:created_at::STRING) as CREATED_AT,
TRY_TO_TIMESTAMP_TZ(after:updated_at::STRING) as UPDATED_AT,
SOURCE_LSN,
EVENT_TIMESTAMP_MS,
OP,
LOADED_AT
from deduplicated 
where rnk = 1 and op != 'd'



