
{{ config(materialized='table') }}

with date_spine as (

    select
        DATEADD(
            DAY,
            SEQ4(),
            '1900-01-01'::DATE
        ) as DATE_DAY

    from TABLE(GENERATOR(ROWCOUNT => 47829))

)

select
    TO_NUMBER(TO_CHAR(DATE_DAY, 'YYYYMMDD')) as DATE_KEY,
    DATE_DAY,

    DAY(DATE_DAY) as DAY_NUMBER,
    DAYNAME(DATE_DAY) as DAY_NAME,

    DAYOFWEEK(DATE_DAY) as DAY_OF_WEEK,
    WEEKOFYEAR(DATE_DAY) as WEEK_OF_YEAR,

    MONTH(DATE_DAY) as MONTH_NUMBER,
    MONTHNAME(DATE_DAY) as MONTH_NAME,

    QUARTER(DATE_DAY) as QUARTER_NUMBER,
    YEAR(DATE_DAY) as YEAR_NUMBER,

    case when DAYOFWEEK(DATE_DAY) in (6, 7) then TRUE else FALSE end as IS_WEEKEND

from date_spine
