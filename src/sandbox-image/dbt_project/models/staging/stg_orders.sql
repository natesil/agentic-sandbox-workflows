with source as (
    select * from read_parquet('data/orders.parquet')
)

select
    order_id,
    customer_id,
    cast(order_date as timestamp) as order_date,
    status,
    total_amount
from source
