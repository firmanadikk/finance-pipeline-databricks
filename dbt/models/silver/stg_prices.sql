-- SILVER: bersihkan tipe data, buang baris tanpa harga, dedup per (ticker, date).
with src as (
    select * from {{ source('bronze', 'prices_raw') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by ticker, date
            order by ingested_at desc
        ) as rn
    from src
    where close is not null
)

select
    cast(ticker as string)                     as ticker,
    cast(date as date)                         as price_date,
    concat(ticker, '|', cast(date as string))  as price_key,
    cast(open as double)                        as open,
    cast(high as double)                        as high,
    cast(low as double)                         as low,
    cast(close as double)                       as close,
    cast(volume as bigint)                      as volume,
    ingested_at
from ranked
where rn = 1          -- ambil versi terbaru tiap (ticker, date)
  and close >= 0
