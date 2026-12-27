CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv.gz', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/stores.csv';
CREATE OR REPLACE TABLE customers AS SELECT * FROM 'data/customers.csv';
CREATE OR REPLACE TABLE assign AS SELECT * FROM 'data/experiment_assignment.csv';
CREATE OR REPLACE TABLE rider AS SELECT * FROM 'data/cost_rider_by_hour.csv';
-- IST timestamps (legacy_pos is UTC) and one spelling per city
CREATE OR REPLACE TABLE typed AS SELECT * EXCLUDE(city),
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN source_system='legacy_pos' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts,
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city
FROM raw;
-- one row per order_id (the same order arrives from both source systems)
CREATE OR REPLACE TABLE dedup AS SELECT * FROM typed QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system)=1;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
  FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE OR REPLACE TABLE orders AS
SELECT d.order_id, d.customer_id, d.store_id, d.city, d.ts, d.gmv, d.discount, d.delivery_fee,
  d.delivered_minutes<=d.promised_minutes AS on_time, coalesce(f.refund,0) AS refund,
  hour(d.ts)<4 AS night, d.ts>=TIMESTAMP '2026-09-28' AS since_launch,
  CAST(floor(date_diff('day',DATE '2026-08-03',CAST(d.ts AS DATE))/7) AS INT)+1 AS week,
  r.rider_cost_per_order AS rider_cost, a.experiment_group,
  0.22*(d.gmv-d.discount)+d.delivery_fee AS net_revenue
FROM dedup d LEFT JOIN refunds f USING(order_id)
JOIN rider r ON r.hour=hour(d.ts) LEFT JOIN assign a USING(customer_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;
-- every night-enabled store x every night since launch, including empty ones
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, n.d AS night_date, 2300.0 AS cost FROM stores s,
 (SELECT CAST(range AS DATE) d FROM range(TIMESTAMP '2026-09-28', (SELECT date_trunc('day',max(ts)) FROM orders)+INTERVAL 1 DAY, INTERVAL 1 DAY)) n
WHERE s.night_enabled;
