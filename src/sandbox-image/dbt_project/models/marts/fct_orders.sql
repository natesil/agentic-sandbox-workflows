with orders as (
    select * from {{ ref('stg_orders') }}
),

order_items as (
    select * from {{ ref('stg_order_items') }}
),

products as (
    select * from {{ ref('stg_products') }}
),

order_items_enriched as (
    select
        oi.order_id,
        oi.order_item_id,
        oi.product_id,
        p.product_name,
        p.category,
        oi.quantity,
        oi.unit_price,
        oi.quantity * oi.unit_price as line_total
    from order_items oi
    left join products p on oi.product_id = p.product_id
),

order_totals as (
    select
        order_id,
        count(*) as item_count,
        sum(quantity) as total_quantity,
        sum(line_total) as computed_total
    from order_items_enriched
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    o.order_date,
    o.status,
    ot.item_count,
    ot.total_quantity,
    ot.computed_total as total_amount
from orders o
left join order_totals ot on o.order_id = ot.order_id
