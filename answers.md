# Answer table

## Q1
```
 delivered_orders
           316981
```
```sql
SELECT count(*) AS delivered_orders FROM orders;
```

## Q2
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3
```
 night_share_pct
           16.89
```
```sql
SELECT round(100*avg(night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
```

## Q4
```
 night    aov
  True 475.08
 False 575.30
```
```sql
SELECT night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q5
```
 night  on_time_pct
  True        80.31
 False        66.58
```
```sql
SELECT night, round(100*avg(on_time::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q6
```
 night  cm_per_order
  True        -21.52
 False         97.17
```
```sql
SELECT night, round((sum(net_revenue-rider_cost-7) - CASE WHEN night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/count(*),2) AS cm_per_order
FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q7
```
     city  cm_per_night_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```
```sql
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-7) v FROM orders WHERE since_launch AND night GROUP BY city),
s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY city)
SELECT city, round((v-c)/n,2) AS cm_per_night_order FROM o JOIN s USING(city) ORDER BY 2;
```

## Q8
```
 night_repeat_pct
            85.72
```
```sql
SELECT round(100*avg((n>=2)::INT),2) AS night_repeat_pct FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND night GROUP BY 1);
```

## Q9
```
 night  refund_rate_pct
  True            2.719
 False            1.810
```
```sql
SELECT night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night DESC;
```

## Q10
```
 duplicate_rows_removed
                   3702
```
```sql
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
```

## Q11
```
 utc_rows
   102224
```
```sql
SELECT count(*) AS utc_rows FROM raw WHERE source_system='legacy_pos';
```

## Q12
```
 free_delivery  control  lift_pct
      0.746706 0.650129     14.85
```
```sql
WITH g AS (SELECT experiment_group, count(*) users FROM assign GROUP BY 1),
o AS (SELECT experiment_group, count(*) orders FROM orders WHERE since_launch AND night GROUP BY 1),
x AS (SELECT experiment_group, orders*1.0/users AS per_user FROM g JOIN o USING(experiment_group))
SELECT f.per_user AS free_delivery, c.per_user AS control, round(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM x f, x c WHERE f.experiment_group='free_delivery' AND c.experiment_group='control';
```
