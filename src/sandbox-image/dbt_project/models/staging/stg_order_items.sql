with source as (
    select * from read_parquet('data/order_items.parquet')
)

select
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price
from source
