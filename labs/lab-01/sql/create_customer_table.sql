-- Create the namespace if it does not already exist.
CREATE NAMESPACE IF NOT EXISTS demo.default;

-- Create the Iceberg customer table.
CREATE TABLE IF NOT EXISTS demo.default.customer (
    customer_id BIGINT,
    first_name STRING,
    last_name STRING,
    email STRING,
    signup_ts TIMESTAMP,
    is_active BOOLEAN
)
USING iceberg
PARTITIONED BY (days(signup_ts))
TBLPROPERTIES (
    'format-version' = '2'
);

-- Insert initial customer records.
INSERT INTO demo.default.customer
    (customer_id, first_name, last_name, email, signup_ts, is_active)
VALUES
    (1, 'Ada', 'Lovelace', 'ada@example.com',
        TIMESTAMP '2024-01-15 10:00:00', true),
    (2, 'Grace', 'Hopper', 'grace@example.com',
        TIMESTAMP '2024-02-20 12:30:00', true),
    (3, 'Linus', 'Torvalds', 'linus@example.com',
        TIMESTAMP '2024-03-10 05:15:00', false);