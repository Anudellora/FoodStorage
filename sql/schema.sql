-- FoodStorage: одна сущность продукта связана со многими партиями.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    search_name TEXT NOT NULL UNIQUE,
    unit TEXT NOT NULL CHECK (length(trim(unit)) > 0),
    minimum_quantity REAL NOT NULL CHECK (minimum_quantity >= 0)
);

CREATE TABLE IF NOT EXISTS stocks (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    product_id INTEGER NOT NULL,
    quantity REAL NOT NULL CHECK (quantity > 0),
    expiry_date TEXT NOT NULL CHECK (
        expiry_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
        AND date(expiry_date, '+0 days') IS NOT NULL
        AND date(expiry_date, '+0 days') = expiry_date
    ),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS stocks_product_idx ON stocks(product_id);
CREATE INDEX IF NOT EXISTS stocks_expiry_idx ON stocks(expiry_date);
