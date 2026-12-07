CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    sku VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(150) NOT NULL,
    category VARCHAR(80),
    price NUMERIC(10, 2) NOT NULL,
    stock_quantity INT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_category ON products (category);

-- Populate 50,000 synthetic catalog records
INSERT INTO products (sku, name, category, price, stock_quantity)
SELECT 
    'SKU-' || LPAD(i::text, 6, '0'),
    'Product Item ' || i,
    CASE (i % 5)
        WHEN 0 THEN 'Electronics'
        WHEN 1 THEN 'Clothing'
        WHEN 2 THEN 'Home & Kitchen'
        WHEN 3 THEN 'Books'
        ELSE 'Sports'
    END,
    ROUND((RANDOM() * 500 + 10)::numeric, 2),
    FLOOR(RANDOM() * 100 + 1)::int
FROM generate_series(1, 50000) AS s(i);
