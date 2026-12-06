-- GOLD: fakta harga harian + metrik analitik (moving average & return).
with base as (
    select * from {{ ref('stg_prices') }}
)

select
    price_key,
    ticker,
    price_date,
    open,
    high,
    low,
    close,
    volume,

    -- perubahan harga vs hari sebelumnya
    close - lag(close) over (partition by ticker order by price_date)
        as change_abs,

    -- return harian (proporsi), aman dari pembagian nol
    close / nullif(lag(close) over (partition by ticker order by price_date), 0) - 1
        as daily_return,

    -- moving average 7 & 30 hari perdagangan
    avg(close) over (
        partition by ticker order by price_date
        rows between 6 preceding and current row
    ) as ma_7,

    avg(close) over (
        partition by ticker order by price_date
        rows between 29 preceding and current row
    ) as ma_30

from base
