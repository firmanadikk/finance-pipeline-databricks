-- GOLD: dimensi instrumen (satu baris per ticker).
with tickers as (
    select distinct ticker from {{ ref('stg_prices') }}
)

select
    ticker,
    case ticker
        when 'AAPL'    then 'Apple Inc.'
        when 'MSFT'    then 'Microsoft Corp.'
        when 'GOOGL'   then 'Alphabet Inc.'
        when 'BBCA.JK' then 'Bank Central Asia'
        when 'BTC-USD' then 'Bitcoin'
        when 'ETH-USD' then 'Ethereum'
        else ticker
    end as name,
    case
        when ticker like '%-USD' then 'crypto'
        when ticker like '%.JK'  then 'stock_id'
        else 'stock_us'
    end as asset_type
from tickers
