# AI judgment
**Where AI helped:** Claude profiled the data and wrote the SQL, the experiment analysis, the dashboard and the draft memo.

**How it was checked:** row counts reconcile (340,249 - 3,702 duplicates - 900 test - 10,005 refund rows - 8,661 cancelled = 316,981); each duplicate pair has the same IST time after the UTC conversion; every refund matches one delivered order; the dashboard is compared with the SQL answers.

**Where AI was wrong:** its first refund check matched refund IDs (`O0306630-R`) directly to order IDs and reported all 10,128 refunds as orphans. Stripping the `-R` suffix matched every one.
