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
    where TOPIC = 'banking.banking.customers'
),
deduplicated as (
    select * , ROW_NUMBER() over (partition by after:customer_id::NUMBER order by source_lsn desc , KAFKA_OFFSET desc) as rnk
    from events
    where after:customer_id  is not null 
)
select 
after:customer_id::NUMBER as CUSTOMER_ID,
after:first_name::STRING as FIRST_NAME,
after:last_name::STRING as LasT_NAME,
after:email::STRING as EMAIL,
after:phone::STRING as PHONE,
DATEADD(DAY,after:date_of_birth::NUMBER,'1970-01-01'::DATE) as DATE_OF_BIRTH,
after:status::STRING as STATUS,
TRY_TO_TIMESTAMP_TZ(after:created_at::STRING) as CREATED_AT,
TRY_TO_TIMESTAMP_TZ(after:updated_at::STRING) as UPDATED_AT,
SOURCE_LSN,
OP,
LOADED_AT
from deduplicated 
where rnk = 1 and op != 'd'



