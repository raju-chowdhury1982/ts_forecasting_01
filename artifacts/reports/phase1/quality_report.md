# Phase 1 Store Sales Quality Report

Generated (UTC): 2026-07-17T14:59:29.321881+00:00

## Core panel

- Train: 3,000,888 rows, 2013-01-01 through 2017-08-15.
- Test: 28,512 rows, 2017-08-16 through 2017-08-31 (16 days).
- Panel: 54 stores × 33 families = 1,782 series.
- Every series has 1,684 rows; every observed date has 1,782 rows.
- Missing train calendar dates: 2013-12-25, 2014-12-25, 2015-12-25, 2016-12-25; confirmed national Christmas holidays: True.
- Train zeros: 939,130 (31.30%); fractional positive sales: 462,113.

## Integrity

- Duplicate train/test keys: 0 / 0.
- Train-test key overlap: 0; train-test ID overlap: 0.
- Unmapped stores: 0; sample submission matches test IDs: True.

## Auxiliary quality

- Transaction store-date coverage: 91.81%.
- Explicit missing oil values: 43 (3.53%); calendar missingness including weekends: 31.04%.
- Exact holiday duplicates: 0; rows on non-unique holiday dates: 69.

## Phase 1 gate

**PASS_WITH_DOCUMENTED_LIMITATIONS**

- Four national Christmas closure dates are absent and must remain not-applicable rather than silently zero-filled.
- Transactions are realized same-day and unavailable for the test horizon; contemporaneous use would leak.
- Oil publication timing is absent; only forecast-origin-safe filling/scenarios are allowed.
- Holiday rows sharing dates may reflect different scopes/events and cannot be blindly deduplicated.
- Competition access terms govern educational use; unrestricted redistribution is not assumed.
