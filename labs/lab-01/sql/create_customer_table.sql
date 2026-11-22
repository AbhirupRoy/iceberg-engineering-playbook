-- ============================================================
-- Apache Iceberg LAB-01 - Initial customer table
-- ============================================================
--
-- This script demonstrates the first table lifecycle operation:
-- create a namespace, define an Iceberg table, and append seed rows.
-- The target catalog is "demo", configured as an Iceberg REST
-- catalog in config/spark/spark-defaults.conf. The table's files
-- are stored separately in the RustFS warehouse bucket.

-- A namespace is the catalog-level grouping for tables (similar in
-- purpose to a database/schema in other systems). IF NOT EXISTS makes
-- namespace setup safe to repeat when the namespace already exists.
CREATE NAMESPACE IF NOT EXISTS demo.default;

-- Define the table in the Iceberg catalog. IF NOT EXISTS protects
-- table creation from failing when the table is already registered;
-- it does NOT make the INSERT below idempotent.
CREATE TABLE IF NOT EXISTS demo.default.customer (
    customer_id BIGINT,
    first_name STRING,
    last_name STRING,
    email STRING,
    signup_ts TIMESTAMP,
    is_active BOOLEAN
)
USING iceberg

-- days(signup_ts) is an Iceberg partition transform. Iceberg derives
-- a day-level partition value from the timestamp while keeping the
-- original signup_ts column in the logical schema. Queries can filter
-- on signup_ts without exposing a physical partition column: this is
-- Iceberg hidden partitioning. The transform is recorded in table
-- metadata, so readers can perform partition pruning consistently.
PARTITIONED BY (days(signup_ts))

TBLPROPERTIES (
    -- Format version 2 enables the v2 table-format capabilities.
    -- It is a table-format compatibility choice, not a Parquet version.
    'format-version' = '2'
);

-- Append the three deterministic seed records used by the LAB-01
-- validation scripts. In Iceberg, a successful INSERT commits a new
-- snapshot: new data files and metadata are written, then the catalog
-- is updated to point at the committed table metadata.
--
-- IMPORTANT: this INSERT is intentionally a one-time bootstrap step.
-- Running this SQL file repeatedly appends the same three customer IDs
-- again, because CREATE TABLE IF NOT EXISTS does not guard the INSERT.
-- The Python create/recovery script has its own duplicate protection
-- for the normal lab startup workflow.
INSERT INTO demo.default.customer
    (customer_id, first_name, last_name, email, signup_ts, is_active)
VALUES
    (1, 'Ada', 'Lovelace', 'ada@example.com',
        TIMESTAMP '2024-01-15 10:00:00', true),
    (2, 'Grace', 'Hopper', 'grace@example.com',
        TIMESTAMP '2024-02-20 12:30:00', true),
    (3, 'Linus', 'Torvalds', 'linus@example.com',
        TIMESTAMP '2024-03-10 05:15:00', false);
