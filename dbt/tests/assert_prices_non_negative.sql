-- Singular test: query ini HARUS mengembalikan 0 baris.
-- Gagal kalau ada harga penutupan negatif (data tidak masuk akal).
select
    ticker,
    price_date,
    close
from {{ ref('stg_prices') }}
where close < 0
