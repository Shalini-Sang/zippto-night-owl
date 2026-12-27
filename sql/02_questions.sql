-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100*avg(night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q5
SELECT night, round(100*avg(on_time::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q6
SELECT night, round((sum(net_revenue-rider_cost-7) - CASE WHEN night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/count(*),2) AS cm_per_order
FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q7
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-7) v FROM orders WHERE since_launch AND night GROUP BY city),
s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY city)
SELECT city, round((v-c)/n,2) AS cm_per_night_order FROM o JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),2) AS night_repeat_pct FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND night GROUP BY 1);
-- Q9
SELECT night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q10
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE source_system='legacy_pos';
-- Q12
WITH g AS (SELECT experiment_group, count(*) users FROM assign GROUP BY 1),
o AS (SELECT experiment_group, count(*) orders FROM orders WHERE since_launch AND night GROUP BY 1),
x AS (SELECT experiment_group, orders*1.0/users AS per_user FROM g JOIN o USING(experiment_group))
SELECT f.per_user AS free_delivery, c.per_user AS control, round(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM x f, x c WHERE f.experiment_group='free_delivery' AND c.experiment_group='control';
