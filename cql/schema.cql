-- 1. Creation du Keyspace
CREATE KEYSPACE IF NOT EXISTS retail
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 1
};

-- 2. UDT : article d'une commande
CREATE TYPE IF NOT EXISTS retail.order_item (
    product text,
    category text,
    quantity int,
    unit_price decimal
);

-- 3. Table des magasins
CREATE TABLE IF NOT EXISTS retail.stores (
    store_id text PRIMARY KEY,
    name text,
    city text,
    region text
);

-- 4. Commandes par magasin et par jour
CREATE TABLE IF NOT EXISTS retail.orders_by_store_day (
    store_id text,
    order_date date,
    order_ts timestamp,
    order_id uuid,
    customer_id text,
    payment_method text,
    status text,
    items list<frozen<order_item>>,
    total_amount decimal,
    PRIMARY KEY (
        (store_id, order_date),
        order_ts,
        order_id
    )
) WITH CLUSTERING ORDER BY (
    order_ts DESC,
    order_id ASC
);

-- 5. Recherche d'une commande par ID
CREATE TABLE IF NOT EXISTS retail.orders_by_id (
    order_id uuid PRIMARY KEY,
    store_id text,
    order_date date,
    order_ts timestamp
);

-- 6. Compteurs journaliers par magasin
CREATE TABLE IF NOT EXISTS retail.sales_counters_by_store (
    store_id text,
    order_date date,
    orders_count counter,
    revenue_cents counter,
    PRIMARY KEY (
        (store_id),
        order_date
    )
) WITH CLUSTERING ORDER BY (
    order_date DESC
);
