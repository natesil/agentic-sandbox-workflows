with source as (
    select * from read_parquet('data/products.parquet')
)

select
    product_id,
    product_name,
    category,
    price,
    cast(created_at as timestamp) as created_at
from source
