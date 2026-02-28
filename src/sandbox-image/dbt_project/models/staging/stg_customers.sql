with source as (
    select * from read_parquet('data/customers.parquet')
)

select
    customer_id,
    first_name,
    last_name,
    email,
    cast(created_at as timestamp) as created_at,
    country
from source
