# Experiment results (generated from results.json)

## E1: Selectivity and composite-index column order (Q1/Q4)

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| no index | LGB | f: ALL / None / 1854163 | Using where | 294.1 ms | 274.9 ms | 1,861,859 | 0 |
| no index | LAX | f: ALL / None / 1854163 | Using where | 349.1 ms | 347.3 ms | 1,861,859 | 0 |
| INDEX(origin_code) | LGB | f: ref / ix_origin / 101506 | Using index condition; Using where | 64.2 ms | 39.8 ms | 50,876 | 0 |
| INDEX(origin_code) | LAX | f: ref / ix_origin / 926435 | Using index condition; Using where | 1,993.4 ms | 4,973.1 ms | 578,878 | 0 |
| INDEX(flight_date) | LGB | f: ALL / None / 1852870 | Using where | 343.8 ms | 273.0 ms | 1,861,859 | 0 |
| INDEX(flight_date) | LAX | f: ALL / None / 1852870 | Using where | 339.0 ms | 337.4 ms | 1,861,859 | 0 |
| INDEX(origin_code, flight_date) | LGB | f: range / ix_origin_date / 33240 | Using index condition; Using MRR | 65.4 ms | 29.8 ms | 17,650 | 0 |
| INDEX(origin_code, flight_date) | LAX | f: range / ix_origin_date / 393724 | Using index condition; Using MRR | 835.6 ms | 340.8 ms | 194,053 | 0 |
| INDEX(flight_date, origin_code) | LGB | f: ALL / None / 1852440 | Using where | 299.2 ms | 266.6 ms | 1,861,859 | 0 |
| INDEX(flight_date, origin_code) | LAX | f: ALL / None / 1852440 | Using where | 335.8 ms | 337.2 ms | 1,861,859 | 0 |
| INDEX(origin_code) FORCED | LGB | f: ref / ix_origin / 101506 | Using index condition; Using where | 112.6 ms | 65.8 ms | 50,876 | 0 |
| INDEX(origin_code) FORCED | LAX | f: ref / ix_origin / 927297 | Using index condition; Using where | 3,107.8 ms | 4,126.7 ms | 578,878 | 0 |
| INDEX(origin_code) IGNORED | LGB | f: ALL / None / 1854594 | Using where | 1,081.9 ms | 265.3 ms | 1,861,859 | 0 |
| INDEX(origin_code) IGNORED | LAX | f: ALL / None / 1854594 | Using where | 338.3 ms | 341.8 ms | 1,861,859 | 0 |

**EXPLAIN ANALYZE: no index | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=191523 rows=1) (actual time=2365..2365 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189463 rows=20600) (actual time=113..2364 rows=17650 loops=1)
        -> Table scan on f  (cost=189463 rows=1.85e+6) (actual time=0.126..2292 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: no index | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=190291 rows=1) (actual time=395..395 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=188231 rows=20600) (actual time=128..381 rows=194053 loops=1)
        -> Table scan on f  (cost=188231 rows=1.85e+6) (actual time=0.129..244 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code) | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=15208 rows=1) (actual time=57.5..57.5 rows=1 loops=1)
    -> Filter: (f.flight_date between '2024-01-01' and '2024-12-31')  (cost=14080 rows=11277) (actual time=13.6..56.4 rows=17650 loops=1)
        -> Index lookup on f using ix_origin (origin_code='LGB'), with index condition: (f.origin_code = 'LGB')  (cost=14080 rows=101506) (actual time=0.75..50.3 rows=50876 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code) | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=35529 rows=1) (actual time=3679..3679 rows=1 loops=1)
    -> Filter: (f.flight_date between '2024-01-01' and '2024-12-31')  (cost=25492 rows=100366) (actual time=688..3666 rows=194053 loops=1)
        -> Index lookup on f using ix_origin (origin_code='LAX'), with index condition: (f.origin_code = 'LAX')  (cost=25492 rows=903387) (actual time=3..3594 rows=578878 loops=1)

```

**EXPLAIN ANALYZE: INDEX(flight_date) | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=198428 rows=1) (actual time=309..309 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189164 rows=92644) (actual time=98.3..308 rows=17650 loops=1)
        -> Table scan on f  (cost=189164 rows=1.85e+6) (actual time=0.121..237 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(flight_date) | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=197973 rows=1) (actual time=390..390 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=188709 rows=92644) (actual time=119..376 rows=194053 loops=1)
        -> Table scan on f  (cost=188709 rows=1.85e+6) (actual time=0.12..238 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code, flight_date) | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=24105 rows=1) (actual time=37..37 rows=1 loops=1)
    -> Index range scan on f using ix_origin_date over (origin_code = 'LGB' AND '2024-01-01' <= flight_date <= '2024-12-31'), with index condition: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=20781 rows=33240) (actual time=6.87..35.6 rows=17650 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code, flight_date) | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=251283 rows=1) (actual time=311..311 rows=1 loops=1)
    -> Index range scan on f using ix_origin_date over (origin_code = 'LAX' AND '2024-01-01' <= flight_date <= '2024-12-31'), with index condition: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=211910 rows=393724) (actual time=26.6..296 rows=194053 loops=1)

```

**EXPLAIN ANALYZE: INDEX(flight_date, origin_code) | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=198527 rows=1) (actual time=311..311 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189265 rows=92622) (actual time=103..309 rows=17650 loops=1)
        -> Table scan on f  (cost=189265 rows=1.85e+6) (actual time=0.132..239 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(flight_date, origin_code) | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=198070 rows=1) (actual time=389..389 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=188807 rows=92622) (actual time=127..376 rows=194053 loops=1)
        -> Table scan on f  (cost=188807 rows=1.85e+6) (actual time=0.147..238 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code) FORCED | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=15702 rows=1) (actual time=96.3..96.3 rows=1 loops=1)
    -> Filter: (f.flight_date between '2024-01-01' and '2024-12-31')  (cost=14575 rows=11277) (actual time=28.3..95.1 rows=17650 loops=1)
        -> Index lookup on f using ix_origin (origin_code='LGB'), with index condition: (f.origin_code = 'LGB')  (cost=14575 rows=101506) (actual time=1.66..88.7 rows=50876 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code) FORCED | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=34441 rows=1) (actual time=4480..4480 rows=1 loops=1)
    -> Filter: (f.flight_date between '2024-01-01' and '2024-12-31')  (cost=24139 rows=103023) (actual time=1360..4466 rows=194053 loops=1)
        -> Index lookup on f using ix_origin (origin_code='LAX'), with index condition: (f.origin_code = 'LAX')  (cost=24139 rows=927297) (actual time=15.9..4394 rows=578878 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code) IGNORED | LGB**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=189623 rows=1) (actual time=329..329 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189472 rows=1504) (actual time=115..327 rows=17650 loops=1)
        -> Table scan on f  (cost=189472 rows=1.85e+6) (actual time=0.157..251 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code) IGNORED | LAX**

```text
-> Aggregate: count(0), avg(f.dep_delay_min), avg((f.dep_delay_min < 15))  (cost=189623 rows=1) (actual time=392..392 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189472 rows=1504) (actual time=121..378 rows=194053 loops=1)
        -> Table scan on f  (cost=189472 rows=1.85e+6) (actual time=0.143..237 rows=1.86e+6 loops=1)

```

## E2: Histogram statistics on origin_code

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| no histogram | LGB | f: ALL / None / 1852870 | Using where | 235.7 ms | 233.3 ms | 1,861,859 | 0 |
| no histogram | LAX | f: ALL / None / 1852870 | Using where | 239.7 ms | 236.6 ms | 1,861,859 | 0 |
| histogram on origin_code | LGB | f: ALL / None / 1852870 | Using where | 235.6 ms | 221.8 ms | 1,861,859 | 0 |
| histogram on origin_code | LAX | f: ALL / None / 1852870 | Using where | 238.8 ms | 237.4 ms | 1,861,859 | 0 |
| join | histogram on origin_code | f: ALL / None / 1852870 ; w: eq_ref / PRIMARY / 1 | Using where ; Using where | 493.4 ms | 512.9 ms | 1,861,859 | 0 |
| join | no histogram | f: ALL / None / 1852870 ; w: eq_ref / PRIMARY / 1 | Using where ; Using where | 518.5 ms | 500.7 ms | 1,861,859 | 0 |

**EXPLAIN ANALYZE: no histogram | LGB**

```text
-> Aggregate: count(0)  (cost=195489 rows=1) (actual time=294..294 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.dep_delay_min > 60))  (cost=189314 rows=61756) (actual time=3.18..294 rows=2223 loops=1)
        -> Table scan on f  (cost=189314 rows=1.85e+6) (actual time=0.137..228 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: no histogram | LAX**

```text
-> Aggregate: count(0)  (cost=195477 rows=1) (actual time=290..290 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.dep_delay_min > 60))  (cost=189302 rows=61756) (actual time=0.221..289 rows=35496 loops=1)
        -> Table scan on f  (cost=189302 rows=1.85e+6) (actual time=0.212..214 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: histogram on origin_code | LGB**

```text
-> Aggregate: count(0)  (cost=190559 rows=1) (actual time=279..279 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.dep_delay_min > 60))  (cost=188844 rows=17150) (actual time=2.83..279 rows=2223 loops=1)
        -> Table scan on f  (cost=188844 rows=1.85e+6) (actual time=0.123..212 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: histogram on origin_code | LAX**

```text
-> Aggregate: count(0)  (cost=208209 rows=1) (actual time=285..285 rows=1 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.dep_delay_min > 60))  (cost=188841 rows=193674) (actual time=0.128..284 rows=35496 loops=1)
        -> Table scan on f  (cost=188841 rows=1.85e+6) (actual time=0.119..208 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: join | histogram on origin_code**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=240652 rows=1) (actual time=565..565 rows=1 loops=1)
    -> Nested loop inner join  (cost=240395 rows=2573) (actual time=5.84..565 rows=547 loops=1)
        -> Filter: ((f.origin_code = 'LGB') and (f.sched_dep_hour is not null))  (cost=188583 rows=51455) (actual time=5.82..481 rows=50876 loops=1)
            -> Table scan on f  (cost=188583 rows=1.85e+6) (actual time=0.106..410 rows=1.86e+6 loops=1)
        -> Filter: ((w.airport_code = 'LGB') and (w.precip_mm > 2.00))  (cost=0.907 rows=0.05) (actual time=0.0016..0.00161 rows=0.0108 loops=50876)
            -> Single-row index lookup on w using PRIMARY (airport_code='LGB', obs_time=f.sched_dep_hour)  (cost=0.907 rows=1) (actual time=0.00145..0.00146 rows=1 loops=50876)

```

**EXPLAIN ANALYZE: join | no histogram**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=376770 rows=1) (actual time=568..568 rows=1 loops=1)
    -> Nested loop inner join  (cost=375844 rows=9264) (actual time=5.78..568 rows=547 loops=1)
        -> Filter: ((f.origin_code = 'LGB') and (f.sched_dep_hour is not null))  (cost=188580 rows=185287) (actual time=5.76..483 rows=50876 loops=1)
            -> Table scan on f  (cost=188580 rows=1.85e+6) (actual time=0.105..413 rows=1.86e+6 loops=1)
        -> Filter: ((w.airport_code = 'LGB') and (w.precip_mm > 2.00))  (cost=0.911 rows=0.05) (actual time=0.00161..0.00161 rows=0.0108 loops=50876)
            -> Single-row index lookup on w using PRIMARY (airport_code='LGB', obs_time=f.sched_dep_hour)  (cost=0.911 rows=1) (actual time=0.00146..0.00147 rows=1 loops=50876)

```

## E3: Covering index for Q2

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| no index | LAX->SFO | f: ALL / None / 1852870 ; c: eq_ref / PRIMARY / 1 | Using where; Using temporary; Using filesort | 367.5 ms | 342.8 ms | 1,861,868 | 0 |
| no index | BUR->LAS | f: ALL / None / 1852870 ; c: eq_ref / PRIMARY / 1 | Using where; Using temporary; Using filesort | 332.5 ms | 330.3 ms | 1,861,863 | 0 |
| INDEX(origin_code, dest_code) | LAX->SFO | f: ref / ix_route / 64598 ; c: eq_ref / PRIMARY / 1 | Using index condition; Using where; Using temporary; Using filesort | 112.0 ms | 146.3 ms | 34,038 | 0 |
| INDEX(origin_code, dest_code) | BUR->LAS | f: ref / ix_route / 24964 ; c: eq_ref / PRIMARY / 1 | Using index condition; Using where; Using temporary; Using filesort | 184.3 ms | 60.1 ms | 13,319 | 0 |
| covering INDEX(origin_code, dest_code, carrier_code, arr_delay_min) | LAX->SFO | c: ALL / None / 12 ; f: ref / ix_route_cover / 1886 | Using temporary; Using filesort ; Using where; Using index | 20.6 ms | 20.3 ms | 34,051 | 0 |
| covering INDEX(origin_code, dest_code, carrier_code, arr_delay_min) | BUR->LAS | c: ALL / None / 12 ; f: ref / ix_route_cover / 1886 | Using temporary; Using filesort ; Using where; Using index | 7.4 ms | 7.7 ms | 13,332 | 0 |

**EXPLAIN ANALYZE: no index | LAX->SFO**

```text
-> Sort: on_time_arrival_pct DESC  (actual time=395..395 rows=8 loops=1)
    -> Filter: (`count(0)` >= 30)  (actual time=395..395 rows=8 loops=1)
        -> Table scan on <temporary>  (actual time=395..395 rows=8 loops=1)
            -> Aggregate using temporary table  (actual time=395..395 rows=8 loops=1)
                -> Nested loop inner join  (cost=194363 rows=16676) (actual time=0.851..382 rows=33710 loops=1)
                    -> Filter: ((f.dest_code = 'SFO') and (f.origin_code = 'LAX') and (f.arr_delay_min is not null))  (cost=188527 rows=16676) (actual time=0.847..376 rows=33710 loops=1)
                        -> Table scan on f  (cost=188527 rows=1.85e+6) (actual time=0.162..308 rows=1.86e+6 loops=1)
                    -> Single-row index lookup on c using PRIMARY (carrier_code=f.carrier_code)  (cost=0.25 rows=1) (actual time=91.8e-6..105e-6 rows=1 loops=33710)

```

**EXPLAIN ANALYZE: no index | BUR->LAS**

```text
-> Sort: on_time_arrival_pct DESC  (actual time=387..387 rows=3 loops=1)
    -> Filter: (`count(0)` >= 30)  (actual time=387..387 rows=3 loops=1)
        -> Table scan on <temporary>  (actual time=387..387 rows=3 loops=1)
            -> Aggregate using temporary table  (actual time=387..387 rows=3 loops=1)
                -> Nested loop inner join  (cost=194363 rows=16676) (actual time=3.71..382 rows=13071 loops=1)
                    -> Filter: ((f.dest_code = 'LAS') and (f.origin_code = 'BUR') and (f.arr_delay_min is not null))  (cost=188527 rows=16676) (actual time=3.7..380 rows=13071 loops=1)
                        -> Table scan on f  (cost=188527 rows=1.85e+6) (actual time=0.162..308 rows=1.86e+6 loops=1)
                    -> Single-row index lookup on c using PRIMARY (carrier_code=f.carrier_code)  (cost=0.25 rows=1) (actual time=98.9e-6..112e-6 rows=1 loops=13071)

```

**EXPLAIN ANALYZE: INDEX(origin_code, dest_code) | LAX->SFO**

```text
-> Sort: on_time_arrival_pct DESC  (actual time=113..113 rows=8 loops=1)
    -> Filter: (`count(0)` >= 30)  (actual time=113..113 rows=8 loops=1)
        -> Table scan on <temporary>  (actual time=113..113 rows=8 loops=1)
            -> Aggregate using temporary table  (actual time=113..113 rows=8 loops=1)
                -> Nested loop inner join  (cost=40149 rows=58138) (actual time=5.35..101 rows=33710 loops=1)
                    -> Filter: (f.arr_delay_min is not null)  (cost=19800 rows=58138) (actual time=5.35..95.9 rows=33710 loops=1)
                        -> Index lookup on f using ix_route (origin_code='LAX', dest_code='SFO'), with index condition: ((f.dest_code = 'SFO') and (f.origin_code = 'LAX'))  (cost=19800 rows=64598) (actual time=5.35..94.7 rows=34029 loops=1)
                    -> Single-row index lookup on c using PRIMARY (carrier_code=f.carrier_code)  (cost=0.25 rows=1) (actual time=73.4e-6..86.4e-6 rows=1 loops=33710)

```

**EXPLAIN ANALYZE: INDEX(origin_code, dest_code) | BUR->LAS**

```text
-> Sort: on_time_arrival_pct DESC  (actual time=69.2..69.2 rows=3 loops=1)
    -> Filter: (`count(0)` >= 30)  (actual time=69.2..69.2 rows=3 loops=1)
        -> Table scan on <temporary>  (actual time=69.2..69.2 rows=3 loops=1)
            -> Aggregate using temporary table  (actual time=69.2..69.2 rows=3 loops=1)
                -> Nested loop inner join  (cost=24663 rows=22468) (actual time=5.06..65.1 rows=13071 loops=1)
                    -> Filter: (f.arr_delay_min is not null)  (cost=16800 rows=22468) (actual time=5.05..62.9 rows=13071 loops=1)
                        -> Index lookup on f using ix_route (origin_code='BUR', dest_code='LAS'), with index condition: ((f.dest_code = 'LAS') and (f.origin_code = 'BUR'))  (cost=16800 rows=24964) (actual time=5.05..62.5 rows=13315 loops=1)
                    -> Single-row index lookup on c using PRIMARY (carrier_code=f.carrier_code)  (cost=0.25 rows=1) (actual time=75.3e-6..89.3e-6 rows=1 loops=13071)

```

**EXPLAIN ANALYZE: covering INDEX(origin_code, dest_code, carrier_code, arr_delay_min) | LAX->SFO**

```text
-> Sort: on_time_arrival_pct DESC  (actual time=22..22 rows=8 loops=1)
    -> Filter: (`count(0)` >= 30)  (actual time=21.9..21.9 rows=8 loops=1)
        -> Table scan on <temporary>  (actual time=21.9..21.9 rows=8 loops=1)
            -> Aggregate using temporary table  (actual time=21.9..21.9 rows=8 loops=1)
                -> Nested loop inner join  (cost=2401 rows=20373) (actual time=0.0386..11.2 rows=33710 loops=1)
                    -> Table scan on c  (cost=1.45 rows=12) (actual time=0.00428..0.00916 rows=12 loops=1)
                    -> Filter: ((f.dest_code = 'SFO') and (f.origin_code = 'LAX') and (f.arr_delay_min is not null))  (cost=25.5 rows=1698) (actual time=0.0272..0.848 rows=2809 loops=12)
                        -> Covering index lookup on f using ix_route_cover (origin_code='LAX', dest_code='SFO', carrier_code=c.carrier_code)  (cost=25.5 rows=1886) (actual time=0.0237..0.576 rows=2836 loops=12)

```

**EXPLAIN ANALYZE: covering INDEX(origin_code, dest_code, carrier_code, arr_delay_min) | BUR->LAS**

```text
-> Sort: on_time_arrival_pct DESC  (actual time=8.49..8.49 rows=3 loops=1)
    -> Filter: (`count(0)` >= 30)  (actual time=8.46..8.46 rows=3 loops=1)
        -> Table scan on <temporary>  (actual time=8.46..8.46 rows=3 loops=1)
            -> Aggregate using temporary table  (actual time=8.46..8.46 rows=3 loops=1)
                -> Nested loop inner join  (cost=2401 rows=20373) (actual time=0.0242..4.48 rows=13071 loops=1)
                    -> Table scan on c  (cost=1.45 rows=12) (actual time=0.00522..0.00954 rows=12 loops=1)
                    -> Filter: ((f.dest_code = 'LAS') and (f.origin_code = 'BUR') and (f.arr_delay_min is not null))  (cost=25.5 rows=1698) (actual time=0.00917..0.337 rows=1089 loops=12)
                        -> Covering index lookup on f using ix_route_cover (origin_code='BUR', dest_code='LAS', carrier_code=c.carrier_code)  (cost=25.5 rows=1886) (actual time=0.00676..0.225 rows=1110 loops=12)

```

## E4: ORDER BY ... LIMIT: filesort vs. index order (Q4)

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| no index | LGB | f: ALL / None / 1854594 | Using where; Using filesort | 462.4 ms | 395.9 ms | 1,861,859 | 0 |
| no index | LAX | f: ALL / None / 1854594 | Using where; Using filesort | 466.8 ms | 467.6 ms | 1,861,859 | 0 |
| INDEX(origin_code, flight_date) | LGB | f: range / ix_origin_date / 33240 | Using index condition; Using MRR; Using filesort | 78.2 ms | 39.3 ms | 17,650 | 0 |
| INDEX(origin_code, flight_date) | LAX | f: range / ix_origin_date / 393724 | Using index condition; Using MRR; Using filesort | 1,055.3 ms | 456.7 ms | 194,053 | 0 |
| INDEX(origin_code, arr_delay_min) | LGB | f: ref / ix_origin_arr / 97378 | Using where; Backward index scan | 4.3 ms | 4.8 ms | 0 | 0 |
| INDEX(origin_code, arr_delay_min) | LAX | f: ref / ix_origin_arr / 926220 | Using where; Backward index scan | 5.1 ms | 4.1 ms | 0 | 0 |
| both indexes | LGB | f: range / ix_origin_arr / 97378 | Using index condition; Using where; Backward index scan | 3.7 ms | 3.4 ms | 0 | 0 |
| both indexes | LAX | f: ref / ix_origin_arr / 926220 | Using where; Backward index scan | 4.4 ms | 3.9 ms | 0 | 0 |

**EXPLAIN ANALYZE: no index | LGB**

```text
-> Limit: 20 row(s)  (cost=189109 rows=20) (actual time=427..427 rows=20 loops=1)
    -> Sort: f.arr_delay_min DESC, limit input to 20 row(s) per chunk  (cost=189109 rows=1.85e+6) (actual time=427..427 rows=20 loops=1)
        -> Filter: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189109 rows=1.85e+6) (actual time=143..426 rows=17650 loops=1)
            -> Table scan on f  (cost=189109 rows=1.85e+6) (actual time=0.211..354 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: no index | LAX**

```text
-> Limit: 20 row(s)  (cost=189109 rows=20) (actual time=517..517 rows=20 loops=1)
    -> Sort: f.arr_delay_min DESC, limit input to 20 row(s) per chunk  (cost=189109 rows=1.85e+6) (actual time=517..517 rows=20 loops=1)
        -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=189109 rows=1.85e+6) (actual time=163..501 rows=194053 loops=1)
            -> Table scan on f  (cost=189109 rows=1.85e+6) (actual time=0.206..362 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code, flight_date) | LGB**

```text
-> Limit: 20 row(s)  (cost=21418 rows=20) (actual time=60..60 rows=20 loops=1)
    -> Sort: f.arr_delay_min DESC, limit input to 20 row(s) per chunk  (cost=21418 rows=33240) (actual time=60..60 rows=20 loops=1)
        -> Index range scan on f using ix_origin_date over (origin_code = 'LGB' AND '2024-01-01' <= flight_date <= '2024-12-31'), with index condition: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=21418 rows=33240) (actual time=8.55..58 rows=17650 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code, flight_date) | LAX**

```text
-> Limit: 20 row(s)  (cost=210411 rows=20) (actual time=427..427 rows=20 loops=1)
    -> Sort: f.arr_delay_min DESC, limit input to 20 row(s) per chunk  (cost=210411 rows=393724) (actual time=427..427 rows=20 loops=1)
        -> Index range scan on f using ix_origin_date over (origin_code = 'LAX' AND '2024-01-01' <= flight_date <= '2024-12-31'), with index condition: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=210411 rows=393724) (actual time=28.8..411 rows=194053 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code, arr_delay_min) | LGB**

```text
-> Limit: 20 row(s)  (cost=17170 rows=20) (actual time=12..12 rows=20 loops=1)
    -> Filter: ((f.origin_code = 'LGB') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=17170 rows=10819) (actual time=12..12 rows=20 loops=1)
        -> Index lookup on f using ix_origin_arr (origin_code='LGB') (reverse)  (cost=17170 rows=97378) (actual time=12..12 rows=68 loops=1)

```

**EXPLAIN ANALYZE: INDEX(origin_code, arr_delay_min) | LAX**

```text
-> Limit: 20 row(s)  (cost=25166 rows=20) (actual time=15.1..15.1 rows=20 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=25166 rows=102903) (actual time=15.1..15.1 rows=20 loops=1)
        -> Index lookup on f using ix_origin_arr (origin_code='LAX') (reverse)  (cost=25166 rows=926220) (actual time=15.1..15.1 rows=100 loops=1)

```

**EXPLAIN ANALYZE: both indexes | LGB**

```text
-> Limit: 20 row(s)  (cost=6661 rows=20) (actual time=8.52..8.54 rows=20 loops=1)
    -> Filter: (f.flight_date between '2024-01-01' and '2024-12-31')  (cost=6661 rows=10819) (actual time=8.52..8.54 rows=20 loops=1)
        -> Index range scan on f using ix_origin_arr over (origin_code = 'LGB') (reverse), with index condition: (f.origin_code = 'LGB')  (cost=6661 rows=97378) (actual time=8.52..8.52 rows=68 loops=1)

```

**EXPLAIN ANALYZE: both indexes | LAX**

```text
-> Limit: 20 row(s)  (cost=27437 rows=20) (actual time=18.9..18.9 rows=20 loops=1)
    -> Filter: ((f.origin_code = 'LAX') and (f.flight_date between '2024-01-01' and '2024-12-31'))  (cost=27437 rows=102903) (actual time=18.9..18.9 rows=20 loops=1)
        -> Index lookup on f using ix_origin_arr (origin_code='LAX') (reverse)  (cost=27437 rows=926220) (actual time=18.9..18.9 rows=100 loops=1)

```

## E5: External merge sort and sort_buffer_size

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| sort_buffer_size = 32 KB | f: ALL / None / 1852870 | Using where; Using filesort | 3,591.9 ms | 3,471.0 ms | 1,861,859 | 141 |
| sort_buffer_size = 256 KB (default) | f: ALL / None / 1852870 | Using where; Using filesort | 3,444.2 ms | 3,397.2 ms | 1,861,859 | 22 |
| sort_buffer_size = 2 MB | f: ALL / None / 1852870 | Using where; Using filesort | 3,362.8 ms | 3,367.5 ms | 1,861,859 | 1 |
| sort_buffer_size = 64 MB | f: ALL / None / 1852870 | Using where; Using filesort | 3,380.3 ms | 3,406.1 ms | 1,861,859 | 0 |

**EXPLAIN ANALYZE: sort_buffer_size = 32 KB**

```text
-> Sort: f.arr_delay_min DESC  (cost=189558 rows=1.85e+6) (actual time=584..612 rows=578878 loops=1)
    -> Filter: (f.origin_code = 'LAX')  (cost=189558 rows=1.85e+6) (actual time=0.216..434 rows=578878 loops=1)
        -> Table scan on f  (cost=189558 rows=1.85e+6) (actual time=0.21..364 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: sort_buffer_size = 256 KB (default)**

```text
-> Sort: f.arr_delay_min DESC  (cost=189558 rows=1.85e+6) (actual time=570..598 rows=578878 loops=1)
    -> Filter: (f.origin_code = 'LAX')  (cost=189558 rows=1.85e+6) (actual time=0.212..430 rows=578878 loops=1)
        -> Table scan on f  (cost=189558 rows=1.85e+6) (actual time=0.207..360 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: sort_buffer_size = 2 MB**

```text
-> Sort: f.arr_delay_min DESC  (cost=189558 rows=1.85e+6) (actual time=536..565 rows=578878 loops=1)
    -> Filter: (f.origin_code = 'LAX')  (cost=189558 rows=1.85e+6) (actual time=0.206..429 rows=578878 loops=1)
        -> Table scan on f  (cost=189558 rows=1.85e+6) (actual time=0.201..359 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: sort_buffer_size = 64 MB**

```text
-> Sort: f.arr_delay_min DESC  (cost=189558 rows=1.85e+6) (actual time=554..602 rows=578878 loops=1)
    -> Filter: (f.origin_code = 'LAX')  (cost=189558 rows=1.85e+6) (actual time=0.211..436 rows=578878 loops=1)
        -> Table scan on f  (cost=189558 rows=1.85e+6) (actual time=0.206..366 rows=1.86e+6 loops=1)

```

## E6: GROUP BY: temporary table vs. index order

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| no index | GROUP BY carrier (avg dep delay) | f: ALL / None / 1852440 | Using temporary | 2,002.4 ms | 1,974.2 ms | 1,861,885 | 0 |
| no index | GROUP BY origin, MAX(arr delay) | f: ALL / None / 1852440 | Using temporary | 398.5 ms | 399.4 ms | 1,861,987 | 0 |
| INDEX(carrier_code, dep_delay_min) + INDEX(origin_code, arr_delay_min) | GROUP BY carrier (avg dep delay) | f: index / ix_carrier_dep / 1853732 | Using index | 220.9 ms | 218.1 ms | 1,861,858 | 0 |
| INDEX(carrier_code, dep_delay_min) + INDEX(origin_code, arr_delay_min) | GROUP BY origin, MAX(arr delay) | f: range / ix_origin_arr / 121 | Using index for group-by | 1.1 ms | 0.9 ms | 0 | 0 |

**EXPLAIN ANALYZE: no index | GROUP BY carrier (avg dep delay)**

```text
-> Table scan on <temporary>  (actual time=2033..2033 rows=12 loops=1)
    -> Aggregate using temporary table  (actual time=2033..2033 rows=12 loops=1)
        -> Table scan on f  (cost=188374 rows=1.85e+6) (actual time=0.151..256 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: no index | GROUP BY origin, MAX(arr delay)**

```text
-> Table scan on <temporary>  (actual time=425..425 rows=127 loops=1)
    -> Aggregate using temporary table  (actual time=425..425 rows=127 loops=1)
        -> Table scan on f  (cost=188095 rows=1.85e+6) (actual time=0.134..228 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(carrier_code, dep_delay_min) + INDEX(origin_code, arr_delay_min) | GROUP BY carrier (avg dep delay)**

```text
-> Group aggregate: count(0), avg(f.dep_delay_min)  (cost=376584 rows=11) (actual time=35..263 rows=12 loops=1)
    -> Covering index scan on f using ix_carrier_dep  (cost=191211 rows=1.85e+6) (actual time=0.0817..162 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(carrier_code, dep_delay_min) + INDEX(origin_code, arr_delay_min) | GROUP BY origin, MAX(arr delay)**

```text
-> Covering index skip scan for grouping on f using ix_origin_arr  (cost=163 rows=121) (actual time=0.0175..0.407 rows=127 loops=1)

```

## E7: Join algorithms: index nested-loop vs. hash join (Q5)

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| weather_hour PK (index nested-loop) | f: ALL / None / 1855024 ; w: eq_ref / PRIMARY / 1 | Using temporary ; Using where | 2,712.2 ms | 2,602.9 ms | 1,861,863 | 0 |
| weather_lab, no index (hash join) | w: ALL / None / 131495 ; f: ALL / None / 1855024 | Using temporary ; Using where; Using join buffer (hash join) | 1,362.9 ms | 1,356.4 ms | 1,993,384 | 0 |
| weather_hour PK, hash join forced (NO_BNL off / NO_INDEX) | f: ALL / None / 1855024 ; w: ALL / None / 131378 | Using temporary ; Using where; Using join buffer (hash join) | 1,327.2 ms | 1,320.6 ms | 1,993,384 | 0 |

**EXPLAIN ANALYZE: weather_hour PK (index nested-loop)**

```text
-> Table scan on <temporary>  (actual time=2911..2911 rows=3 loops=1)
    -> Aggregate using temporary table  (actual time=2911..2911 rows=3 loops=1)
        -> Nested loop inner join  (cost=1.46e+6 rows=1.86e+6) (actual time=0.192..2578 rows=930907 loops=1)
            -> Table scan on f  (cost=190264 rows=1.86e+6) (actual time=0.144..359 rows=1.86e+6 loops=1)
            -> Filter: (w.obs_time = (f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.583 rows=1) (actual time=0.00111..0.00113 rows=0.5 loops=1.86e+6)
                -> Single-row index lookup on w using PRIMARY (airport_code=f.origin_code, obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.583 rows=1) (actual time=0.00102..0.00103 rows=0.5 loops=1.86e+6)

```

**EXPLAIN ANALYZE: weather_lab, no index (hash join)**

```text
-> Table scan on <temporary>  (actual time=1425..1425 rows=3 loops=1)
    -> Aggregate using temporary table  (actual time=1425..1425 rows=3 loops=1)
        -> Inner hash join (f.origin_code = w.airport_code), (w.obs_time = (f.sched_dep - interval minute(f.sched_dep) minute))  (cost=24.4e+9 rows=24.4e+9) (actual time=55.4..1135 rows=930907 loops=1)
            -> Table scan on f  (cost=0.598 rows=1.86e+6) (actual time=0.163..307 rows=1.86e+6 loops=1)
            -> Hash
                -> Table scan on w  (cost=13270 rows=131495) (actual time=0.0399..38 rows=131520 loops=1)

```

**EXPLAIN ANALYZE: weather_hour PK, hash join forced (NO_BNL off / NO_INDEX)**

```text
-> Table scan on <temporary>  (actual time=1262..1262 rows=3 loops=1)
    -> Aggregate using temporary table  (actual time=1262..1262 rows=3 loops=1)
        -> Inner hash join (w.airport_code = f.origin_code), (w.obs_time = (f.sched_dep - interval minute(f.sched_dep) minute))  (cost=24.4e+9 rows=6.09e+9) (actual time=565..988 rows=930907 loops=1)
            -> Table scan on w  (cost=0.0321 rows=131378) (actual time=0.359..17.5 rows=131520 loops=1)
            -> Hash
                -> Table scan on f  (cost=190106 rows=1.86e+6) (actual time=0.169..296 rows=1.86e+6 loops=1)

```

## E8: Sargable join keys and the generated column sched_dep_hour

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| INDEX(origin_code, sched_dep) | function on sched_dep in join | f: ref / ix_origin_dep / 176026 ; w: eq_ref / PRIMARY / 1 | Using index condition ; Using where | 187.7 ms | 359.3 ms | 91,078 | 0 |
| INDEX(origin_code, sched_dep) | sargable range rewrite | w: ref / PRIMARY / 53924 ; f: ref / ix_origin_dep / 176026 | Using where ; Using index condition | 7,182.5 ms | 7,220.3 ms | 28,160 | 0 |
| INDEX(origin_code, sched_dep_hour) | generated column in join | w: ref / PRIMARY / 53924 ; f: ref / ix_origin_dephour / 3 | Using where ; Using where | 10.2 ms | 9.3 ms | 28,160 | 0 |
| INDEX(origin_code, sched_dep_hour) | original function expression in join | f: ref / ix_origin_dephour / 185976 ; w: eq_ref / PRIMARY / 1 | Using where ; Using where | 317.4 ms | 284.1 ms | 91,078 | 0 |
| INDEX(origin_code, sched_dep_hour) + precip histogram | generated column in join | w: ref / PRIMARY / 53924 ; f: ref / ix_origin_dephour / 3 | Using where ; Using where | 9.8 ms | 8.9 ms | 28,160 | 0 |
| INDEX(origin_code, sched_dep_hour) + precip histogram | original function expression in join | f: ref / ix_origin_dephour / 185976 ; w: eq_ref / PRIMARY / 1 | Using where ; Using where | 202.6 ms | 187.0 ms | 91,078 | 0 |
| INDEX(origin_code, sched_dep) + precip histogram | function on sched_dep in join | f: ref / ix_origin_dep / 176026 ; w: eq_ref / PRIMARY / 1 | Using index condition ; Using where | 355.4 ms | 255.4 ms | 91,078 | 0 |
| INDEX(origin_code, sched_dep) + precip histogram | sargable range rewrite | w: ref / PRIMARY / 53924 ; f: ref / ix_origin_dep / 176026 | Using where ; Using index condition | 7,251.0 ms | 7,213.5 ms | 28,160 | 0 |

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep) | function on sched_dep in join**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=186778 rows=1) (actual time=298..298 rows=1 loops=1)
    -> Nested loop inner join  (cost=185898 rows=8801) (actual time=4.19..298 rows=1856 loops=1)
        -> Index lookup on f using ix_origin_dep (origin_code='BUR'), with index condition: (f.origin_code = 'BUR')  (cost=31580 rows=176026) (actual time=4.03..250 rows=91078 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00) and ((f.sched_dep - interval minute(f.sched_dep) minute) = w.obs_time))  (cost=0.777 rows=0.05) (actual time=477e-6..478e-6 rows=0.0204 loops=91078)
            -> Single-row index lookup on w using PRIMARY (airport_code='BUR', obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.777 rows=1) (actual time=340e-6..353e-6 rows=1 loops=91078)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep) | sargable range rewrite**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=181e+6 rows=1) (actual time=7327..7327 rows=1 loops=1)
    -> Nested loop inner join  (cost=164e+6 rows=167e+6) (actual time=45.9..7325 rows=1856 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00))  (cost=153 rows=951) (actual time=0.527..7.87 rows=560 loops=1)
            -> Index lookup on w using PRIMARY (airport_code='BUR')  (cost=153 rows=53924) (actual time=0.525..4.78 rows=26304 loops=1)
        -> Index lookup on f using ix_origin_dep (origin_code='BUR'), with index condition: ((f.origin_code = 'BUR') and (f.sched_dep >= w.obs_time) and (f.sched_dep < (w.obs_time + interval 1 hour)))  (cost=14206 rows=176026) (actual time=13.1..13.1 rows=3.31 loops=560)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep_hour) | generated column in join**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=3086 rows=1) (actual time=10..10 rows=1 loops=1)
    -> Nested loop inner join  (cost=2778 rows=3083) (actual time=0.675..9.89 rows=1856 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00))  (cost=157 rows=951) (actual time=0.603..5.73 rows=560 loops=1)
            -> Index lookup on w using PRIMARY (airport_code='BUR')  (cost=157 rows=53924) (actual time=0.601..4.09 rows=26304 loops=1)
        -> Filter: (f.origin_code = 'BUR')  (cost=2.43 rows=3.24) (actual time=0.00531..0.00722 rows=3.31 loops=560)
            -> Index lookup on f using ix_origin_dephour (origin_code='BUR', sched_dep_hour=w.obs_time)  (cost=2.43 rows=3.24) (actual time=0.00523..0.00698 rows=3.31 loops=560)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep_hour) | original function expression in join**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=210827 rows=1) (actual time=284..284 rows=1 loops=1)
    -> Nested loop inner join  (cost=209897 rows=9299) (actual time=2.04..284 rows=1856 loops=1)
        -> Filter: (f.origin_code = 'BUR')  (cost=33704 rows=185976) (actual time=1.85..235 rows=91078 loops=1)
            -> Index lookup on f using ix_origin_dephour (origin_code='BUR')  (cost=33704 rows=185976) (actual time=1.85..230 rows=91078 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00) and ((f.sched_dep - interval minute(f.sched_dep) minute) = w.obs_time))  (cost=0.847 rows=0.05) (actual time=491e-6..492e-6 rows=0.0204 loops=91078)
            -> Single-row index lookup on w using PRIMARY (airport_code='BUR', obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.847 rows=1) (actual time=350e-6..364e-6 rows=1 loops=91078)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep_hour) + precip histogram | generated column in join**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=2866 rows=1) (actual time=9.36..9.36 rows=1 loops=1)
    -> Nested loop inner join  (cost=2515 rows=3509) (actual time=0.528..9.24 rows=1856 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00))  (cost=129 rows=1083) (actual time=0.492..5.4 rows=560 loops=1)
            -> Index lookup on w using PRIMARY (airport_code='BUR')  (cost=129 rows=53924) (actual time=0.491..3.76 rows=26304 loops=1)
        -> Filter: (f.origin_code = 'BUR')  (cost=1.88 rows=3.24) (actual time=0.00509..0.00668 rows=3.31 loops=560)
            -> Index lookup on f using ix_origin_dephour (origin_code='BUR', sched_dep_hour=w.obs_time)  (cost=1.88 rows=3.24) (actual time=0.00501..0.00644 rows=3.31 loops=560)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep_hour) + precip histogram | original function expression in join**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=104573 rows=1) (actual time=261..261 rows=1 loops=1)
    -> Nested loop inner join  (cost=103644 rows=9299) (actual time=2.27..260 rows=1856 loops=1)
        -> Filter: (f.origin_code = 'BUR')  (cost=33706 rows=185976) (actual time=2.1..210 rows=91078 loops=1)
            -> Index lookup on f using ix_origin_dephour (origin_code='BUR')  (cost=33706 rows=185976) (actual time=2.09..205 rows=91078 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00) and ((f.sched_dep - interval minute(f.sched_dep) minute) = w.obs_time))  (cost=0.276 rows=0.05) (actual time=508e-6..509e-6 rows=0.0204 loops=91078)
            -> Single-row index lookup on w using PRIMARY (airport_code='BUR', obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.276 rows=1) (actual time=365e-6..378e-6 rows=1 loops=91078)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep) + precip histogram | function on sched_dep in join**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=200358 rows=1) (actual time=273..273 rows=1 loops=1)
    -> Nested loop inner join  (cost=199478 rows=8801) (actual time=8.6..273 rows=1856 loops=1)
        -> Index lookup on f using ix_origin_dep (origin_code='BUR'), with index condition: (f.origin_code = 'BUR')  (cost=32711 rows=176026) (actual time=8.43..200 rows=91078 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00) and ((f.sched_dep - interval minute(f.sched_dep) minute) = w.obs_time))  (cost=0.847 rows=0.05) (actual time=747e-6..748e-6 rows=0.0204 loops=91078)
            -> Single-row index lookup on w using PRIMARY (airport_code='BUR', obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.847 rows=1) (actual time=602e-6..616e-6 rows=1 loops=91078)

```

**EXPLAIN ANALYZE: INDEX(origin_code, sched_dep) + precip histogram | sargable range rewrite**

```text
-> Aggregate: count(0), avg(f.dep_delay_min)  (cost=207e+6 rows=1) (actual time=7343..7343 rows=1 loops=1)
    -> Nested loop inner join  (cost=188e+6 rows=191e+6) (actual time=44.3..7343 rows=1856 loops=1)
        -> Filter: ((w.airport_code = 'BUR') and (w.precip_mm >= 1.00))  (cost=171 rows=1083) (actual time=0.583..6.6 rows=560 loops=1)
            -> Index lookup on w using PRIMARY (airport_code='BUR')  (cost=171 rows=53924) (actual time=0.582..4.36 rows=26304 loops=1)
        -> Index lookup on f using ix_origin_dep (origin_code='BUR'), with index condition: ((f.origin_code = 'BUR') and (f.sched_dep >= w.obs_time) and (f.sched_dep < (w.obs_time + interval 1 hour)))  (cost=15111 rows=176026) (actual time=13.1..13.1 rows=3.31 loops=560)

```

## E9: Join order and predicate selectivity (Q6/Q9)

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| Q9 | 3 years | f: ALL / None / 1852870 ; a: eq_ref / PRIMARY / 1 ; m: eq_ref / PRIMARY / 1 | Using where; Using temporary ; Using where | 6,305.2 ms | 5,694.9 ms | 1,862,083 | 0 |
| Q9 | one week | f: range / uq_flight_natural / 28340 ; a: eq_ref / PRIMARY / 1 ; m: eq_ref / PRIMARY / 1 | Using index condition; Using where; Using MRR; Using temporary ; Using where | 23.0 ms | 21.8 ms | 12,166 | 0 |
| Q9 | 3 years, only Embraer models | m: ALL / None / 120 ; a: ref / fk_aircraft_model / 47 ; f: ref / ix_flight_tail_dep / 327 | Using where; Using temporary ; Using index ; Using where | 293.1 ms | 250.2 ms | 195,965 | 0 |
| Q6 | weather_min > 0, 3 years | d: ALL / None / 344646 ; f: eq_ref / PRIMARY / 1 ; w: eq_ref / PRIMARY / 1 | Using where; Using temporary ; Using where ; Using where | 66.8 ms | 71.0 ms | 344,709 | 0 |
| Q6 | weather_min > 300, 3 years | d: ALL / None / 344646 ; f: eq_ref / PRIMARY / 1 ; w: eq_ref / PRIMARY / 1 | Using where; Using temporary ; Using where ; Using where | 30.8 ms | 31.8 ms | 344,709 | 0 |
| Q6 | weather_min > 0, one week | f: range / ix_flight_origin_date / 6035 ; w: eq_ref / PRIMARY / 1 ; d: eq_ref / PRIMARY / 1 | Using index condition ; Using where ; Using where | 12.5 ms | 12.7 ms | 6,035 | 0 |

**EXPLAIN ANALYZE: Q9 | 3 years**

```text
-> Filter: (`count(0)` >= 10)  (actual time=6404..6405 rows=116 loops=1)
    -> Table scan on <temporary>  (actual time=6404..6405 rows=116 loops=1)
        -> Aggregate using temporary table  (actual time=6404..6404 rows=116 loops=1)
            -> Nested loop inner join  (cost=253109 rows=92644) (actual time=0.156..2746 rows=1.75e+6 loops=1)
                -> Nested loop inner join  (cost=220684 rows=92644) (actual time=0.154..2012 rows=1.75e+6 loops=1)
                    -> Filter: ((f.cancelled = 0) and (f.flight_date between '2023-01-01' and '2025-12-31') and (f.tail_number is not null))  (cost=188259 rows=92644) (actual time=0.148..681 rows=1.85e+6 loops=1)
                        -> Table scan on f  (cost=188259 rows=1.85e+6) (actual time=0.146..346 rows=1.86e+6 loops=1)
                    -> Filter: (a.model_code is not null)  (cost=0.25 rows=1) (actual time=601e-6..641e-6 rows=0.947 loops=1.85e+6)
                        -> Single-row index lookup on a using PRIMARY (tail_number=f.tail_number)  (cost=0.25 rows=1) (actual time=532e-6..545e-6 rows=1 loops=1.85e+6)
                -> Single-row index lookup on m using PRIMARY (model_code=a.model_code)  (cost=0.25 rows=1) (actual time=318e-6..331e-6 rows=1 loops=1.75e+6)

```

**EXPLAIN ANALYZE: Q9 | one week**

```text
-> Filter: (`count(0)` >= 10)  (actual time=27.1..27.1 rows=75 loops=1)
    -> Table scan on <temporary>  (actual time=27.1..27.1 rows=94 loops=1)
        -> Aggregate using temporary table  (actual time=27.1..27.1 rows=94 loops=1)
            -> Nested loop inner join  (cost=16756 rows=2834) (actual time=5.01..22.5 rows=11286 loops=1)
                -> Nested loop inner join  (cost=15764 rows=2834) (actual time=5.01..18.2 rows=11286 loops=1)
                    -> Filter: ((f.cancelled = 0) and (f.tail_number is not null))  (cost=14772 rows=2834) (actual time=5..11.4 rows=12006 loops=1)
                        -> Index range scan on f using uq_flight_natural over ('2024-07-01' <= flight_date <= '2024-07-07'), with index condition: (f.flight_date between '2024-07-01' and '2024-07-07')  (cost=14772 rows=28340) (actual time=5..10.7 rows=12071 loops=1)
                    -> Filter: (a.model_code is not null)  (cost=0.25 rows=1) (actual time=447e-6..485e-6 rows=0.94 loops=12006)
                        -> Single-row index lookup on a using PRIMARY (tail_number=f.tail_number)  (cost=0.25 rows=1) (actual time=364e-6..378e-6 rows=1 loops=12006)
                -> Single-row index lookup on m using PRIMARY (model_code=a.model_code)  (cost=0.25 rows=1) (actual time=272e-6..284e-6 rows=1 loops=11286)

```

**EXPLAIN ANALYZE: Q9 | 3 years, only Embraer models**

```text
-> Filter: (`count(0)` >= 10)  (actual time=248..248 rows=4 loops=1)
    -> Table scan on <temporary>  (actual time=248..248 rows=4 loops=1)
        -> Aggregate using temporary table  (actual time=248..248 rows=4 loops=1)
            -> Nested loop inner join  (cost=118499 rows=10309) (actual time=0.057..173 rows=194382 loops=1)
                -> Nested loop inner join  (cost=88.5 rows=629) (actual time=0.0251..0.192 rows=340 loops=1)
                    -> Filter: (m.manufacturer like 'EMBRAER%%')  (cost=12.2 rows=13.3) (actual time=0.0188..0.0372 rows=4 loops=1)
                        -> Table scan on m  (cost=12.2 rows=120) (actual time=0.00651..0.029 rows=120 loops=1)
                    -> Covering index lookup on a using fk_aircraft_model (model_code=m.model_code)  (cost=1.35 rows=47.2) (actual time=0.00677..0.0345 rows=85 loops=4)
                -> Filter: ((f.cancelled = 0) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=155 rows=16.4) (actual time=0.0225..0.49 rows=572 loops=340)
                    -> Index lookup on f using ix_flight_tail_dep (tail_number=a.tail_number)  (cost=155 rows=328) (actual time=0.0222..0.403 rows=575 loops=340)

```

**EXPLAIN ANALYZE: Q6 | weather_min > 0, 3 years**

```text
-> Table scan on <temporary>  (actual time=104..104 rows=5 loops=1)
    -> Aggregate using temporary table  (actual time=104..104 rows=5 loops=1)
        -> Nested loop inner join  (cost=125865 rows=50801) (actual time=0.806..103 rows=4138 loops=1)
            -> Nested loop inner join  (cost=105627 rows=50801) (actual time=0.8..93.4 rows=4138 loops=1)
                -> Filter: (d.weather_min > 0)  (cost=34665 rows=114871) (actual time=0.774..48.4 rows=12315 loops=1)
                    -> Table scan on d  (cost=34665 rows=344646) (actual time=0.757..40.3 rows=344702 loops=1)
                -> Filter: ((f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=0.518 rows=0.442) (actual time=0.00357..0.00359 rows=0.336 loops=12315)
                    -> Single-row index lookup on f using PRIMARY (flight_id=d.flight_id)  (cost=0.518 rows=1) (actual time=0.00335..0.00336 rows=1 loops=12315)
            -> Filter: (w.obs_time = (f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.298 rows=1) (actual time=0.0021..0.00215 rows=1 loops=4138)
                -> Single-row index lookup on w using PRIMARY (airport_code=f.origin_code, obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.298 rows=1) (actual time=0.00197..0.00199 rows=1 loops=4138)

```

**EXPLAIN ANALYZE: Q6 | weather_min > 300, 3 years**

```text
-> Table scan on <temporary>  (actual time=41.1..41.1 rows=5 loops=1)
    -> Aggregate using temporary table  (actual time=41.1..41.1 rows=5 loops=1)
        -> Nested loop inner join  (cost=126945 rows=50801) (actual time=0.648..41 rows=151 loops=1)
            -> Nested loop inner join  (cost=106707 rows=50801) (actual time=0.643..40.5 rows=151 loops=1)
                -> Filter: (d.weather_min > 300)  (cost=34665 rows=114871) (actual time=0.633..39.2 rows=367 loops=1)
                    -> Table scan on d  (cost=34665 rows=344646) (actual time=0.609..31.7 rows=344702 loops=1)
                -> Filter: ((f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=0.527 rows=0.442) (actual time=0.00356..0.00358 rows=0.411 loops=367)
                    -> Single-row index lookup on f using PRIMARY (flight_id=d.flight_id)  (cost=0.527 rows=1) (actual time=0.00315..0.00317 rows=1 loops=367)
            -> Filter: (w.obs_time = (f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.298 rows=1) (actual time=0.0028..0.00286 rows=1 loops=151)
                -> Single-row index lookup on w using PRIMARY (airport_code=f.origin_code, obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.298 rows=1) (actual time=0.00261..0.00263 rows=1 loops=151)

```

**EXPLAIN ANALYZE: Q6 | weather_min > 0, one week**

```text
-> Group aggregate: count(0), avg(((w.precip_mm = 0) and (w.wind_gust_kmh < 30)))  (cost=9086 rows=134) (actual time=2.61..14.2 rows=3 loops=1)
    -> Nested loop inner join  (cost=8885 rows=2011) (actual time=1.47..14.2 rows=11 loops=1)
        -> Nested loop inner join  (cost=6755 rows=6035) (actual time=0.535..9.33 rows=6035 loops=1)
            -> Index range scan on f using ix_flight_origin_date over (origin_code = 'BUR' AND '2024-07-01' <= flight_date <= '2024-07-07') OR (origin_code = 'LAX' AND '2024-07-01' <= flight_date <= '2024-07-07') OR (3 more), with index condition: ((f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2024-07-01' and '2024-07-07'))  (cost=4350 rows=6035) (actual time=0.528..4.72 rows=6035 loops=1)
            -> Filter: (w.obs_time = (f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.298 rows=1) (actual time=649e-6..689e-6 rows=1 loops=6035)
                -> Single-row index lookup on w using PRIMARY (airport_code=f.origin_code, obs_time=(f.sched_dep - interval minute(f.sched_dep) minute))  (cost=0.298 rows=1) (actual time=545e-6..557e-6 rows=1 loops=6035)
        -> Filter: (d.weather_min > 0)  (cost=0.253 rows=0.333) (actual time=753e-6..753e-6 rows=0.00182 loops=6035)
            -> Single-row index lookup on d using PRIMARY (flight_id=f.flight_id)  (cost=0.253 rows=1) (actual time=692e-6..694e-6 rows=0.172 loops=6035)

```

## E10: Self-join vs. window function (Q8)

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| no index | self-join + NOT EXISTS | Jan 2024 | a: ALL / None / 1852870 ; d: ALL / None / 1852870 ; x: ALL / None / 1852870 | Using where; Using temporary; Using filesort ; Using where; Using join buffer (hash join) ; Using where; Not exists; Using join buffer (hash join) | 2,122.4 ms | 2,011.1 ms | 5,585,583 | 0 |
| no index | LAG window function | Jan 2024 | <derived2>: ref / <auto_key0> / 185 ; <derived3>: ALL / None / 18526 ; flight_lab: ALL / None / 1852870 ; flight_lab: ALL / None / 1852870 | Using where; Using temporary; Using filesort ; Using filesort ; Using where ; Using where | 972.9 ms | 977.6 ms | 3,849,276 | 1 |
| INDEX(tail_number) | self-join + NOT EXISTS | Jan 2024 | a: ALL / None / 1852870 ; d: ref / ix_tail / 304 ; x: ref / ix_tail / 304 | Using where; Using temporary; Using filesort ; Using where ; Using where; Not exists | 36,740.4 ms | 44,312.7 ms | 22,170,135 | 0 |
| INDEX(tail_number) | LAG window function | Jan 2024 | <derived2>: ref / <auto_key0> / 102 ; <derived3>: ALL / None / 10292 ; flight_lab: ALL / None / 1852870 ; flight_lab: ALL / None / 1852870 | Using where; Using temporary; Using filesort ; Using filesort ; Using where ; Using where | 912.7 ms | 887.9 ms | 3,849,276 | 1 |
| INDEX(tail_number, sched_dep) | self-join + NOT EXISTS | Jan 2024 | a: ALL / None / 1852870 ; d: ref / ix_tail_dep / 244 ; x: ref / ix_tail_dep / 244 | Using where; Using temporary; Using filesort ; Using index condition; Using where ; Using where; Not exists | 25,784.9 ms | 27,773.4 ms | 11,871,191 | 0 |
| INDEX(tail_number, sched_dep) | LAG window function | Jan 2024 | <derived2>: ref / <auto_key0> / 102 ; <derived3>: ALL / None / 10292 ; flight_lab: ALL / None / 1852870 ; flight_lab: ALL / None / 1852870 | Using where; Using temporary; Using filesort ; Using filesort ; Using where ; Using where | 895.3 ms | 889.1 ms | 3,849,276 | 1 |

**EXPLAIN ANALYZE: no index | self-join + NOT EXISTS | Jan 2024**

```text
-> Sort: inbound_arrival  (actual time=2251..2251 rows=5 loops=1)
    -> Table scan on <temporary>  (actual time=2251..2251 rows=5 loops=1)
        -> Aggregate using temporary table  (actual time=2251..2251 rows=5 loops=1)
            -> Hash antijoin (x.tail_number = a.tail_number), extra conditions: (x.sched_dep > a.sched_arr) and (x.sched_dep < d.sched_dep)  (cost=92.2e+6 rows=785e+6) (actual time=1995..2246 rows=12539 loops=1)
                -> Filter: ((d.sched_dep > a.sched_arr) and (d.sched_dep <= (a.sched_arr + interval 12 hour)))  (cost=1.47e+6 rows=424) (actual time=718..1501 rows=14851 loops=1)
                    -> Inner hash join (d.tail_number = a.tail_number)  (cost=1.47e+6 rows=424) (actual time=485..1279 rows=4.07e+6 loops=1)
                        -> Filter: ((d.cancelled = 0) and (d.origin_code = 'LAX'))  (cost=48.5 rows=206) (actual time=0.162..475 rows=574409 loops=1)
                            -> Table scan on d  (cost=48.5 rows=1.85e+6) (actual time=0.155..384 rows=1.86e+6 loops=1)
                        -> Hash
                            -> Filter: ((a.dest_code = 'LAX') and (a.arr_delay_min is not null) and (a.flight_date between '2024-01-01' and '2024-01-31'))  (cost=191357 rows=18527) (actual time=155..483 rows=14717 loops=1)
                                -> Table scan on a  (cost=191357 rows=1.85e+6) (actual time=0.163..346 rows=1.86e+6 loops=1)
                -> Hash
                    -> Filter: ((x.cancelled = 0) and (x.origin_code = 'LAX'))  (cost=4.56e+6 rows=1.85e+6) (actual time=0.161..427 rows=574409 loops=1)
                        -> Table scan on x  (cost=4.56e+6 rows=1.85e+6) (actual time=0.156..336 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: no index | LAG window function | Jan 2024**

```text
-> Sort: inbound_arrival  (actual time=1078..1078 rows=5 loops=1)
    -> Table scan on <temporary>  (actual time=1078..1078 rows=5 loops=1)
        -> Aggregate using temporary table  (actual time=1078..1078 rows=5 loops=1)
            -> Filter: ((timeline.prev_kind = 'ARR') and (timeline.event_time <= (timeline.prev_time + interval 12 hour)))  (cost=7.6..46.9 rows=6.17) (actual time=1071..1074 rows=12514 loops=1)
                -> Index lookup on timeline using <auto_key0> (kind='DEP')  (cost=0.253..46.9 rows=185) (actual time=1071..1073 rows=15260 loops=1)
                    -> Materialize CTE timeline  (cost=0..0 rows=0) (actual time=1071..1071 rows=29977 loops=1)
                        -> Window aggregate with buffering: lag(lax_events.kind) OVER w, lag(lax_events.event_time) OVER w, lag(lax_events.delay_min) OVER w  (actual time=991..1048 rows=29977 loops=1)
                            -> Sort: lax_events.tail_number, lax_events.event_time  (cost=412920..412920 rows=18527) (actual time=991..992 rows=29977 loops=1)
                                -> Table scan on lax_events  (cost=384567..384801 rows=18527) (actual time=981..982 rows=29977 loops=1)
                                    -> Materialize union CTE lax_events  (cost=384567..384567 rows=18527) (actual time=981..981 rows=29977 loops=1)
                                        -> Filter: ((flight_lab.dest_code = 'LAX') and (flight_lab.arr_delay_min is not null) and (flight_lab.tail_number is not null) and (flight_lab.flight_date between '2024-01-01' and '2024-01-31'))  (cost=191357 rows=16674) (actual time=155..468 rows=14717 loops=1)
                                            -> Table scan on flight_lab  (cost=191357 rows=1.85e+6) (actual time=0.172..327 rows=1.86e+6 loops=1)
                                        -> Filter: ((flight_lab.cancelled = 0) and (flight_lab.origin_code = 'LAX') and (flight_lab.tail_number is not null) and (flight_lab.flight_date between '2024-01-01' and <cache>(('2024-01-31' + interval 1 day))))  (cost=191357 rows=1853) (actual time=165..507 rows=15260 loops=1)
                                            -> Table scan on flight_lab  (cost=191357 rows=1.85e+6) (actual time=0.145..353 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(tail_number) | self-join + NOT EXISTS | Jan 2024**

```text
-> Sort: inbound_arrival  (actual time=41451..41451 rows=5 loops=1)
    -> Table scan on <temporary>  (actual time=41451..41451 rows=5 loops=1)
        -> Aggregate using temporary table  (actual time=41451..41451 rows=5 loops=1)
            -> Nested loop antijoin  (cost=4.59e+6 rows=1.91e+6) (actual time=172..41394 rows=12539 loops=1)
                -> Nested loop inner join  (cost=3.48e+6 rows=6263) (actual time=162..21918 rows=14851 loops=1)
                    -> Filter: ((a.dest_code = 'LAX') and (a.arr_delay_min is not null) and (a.flight_date between '2024-01-01' and '2024-01-31') and (a.tail_number is not null))  (cost=189483 rows=18527) (actual time=161..717 rows=14717 loops=1)
                        -> Table scan on a  (cost=189483 rows=1.85e+6) (actual time=0.178..559 rows=1.86e+6 loops=1)
                    -> Filter: ((d.cancelled = 0) and (d.origin_code = 'LAX') and (d.sched_dep > a.sched_arr) and (d.sched_dep <= (a.sched_arr + interval 12 hour)))  (cost=147 rows=0.338) (actual time=0.777..1.44 rows=1.01 loops=14717)
                        -> Index lookup on d using ix_tail (tail_number=a.tail_number)  (cost=147 rows=304) (actual time=0.122..1.39 rows=701 loops=14717)
                -> Filter: ((x.cancelled = 0) and (x.origin_code = 'LAX') and (x.sched_dep > a.sched_arr) and (x.sched_dep < d.sched_dep))  (cost=44753 rows=304) (actual time=1.31..1.31 rows=0.156 loops=14851)
                    -> Index lookup on x using ix_tail (tail_number=a.tail_number)  (cost=44753 rows=304) (actual time=0.064..1.27 rows=673 loops=14851)

```

**EXPLAIN ANALYZE: INDEX(tail_number) | LAG window function | Jan 2024**

```text
-> Sort: inbound_arrival  (actual time=985..985 rows=5 loops=1)
    -> Table scan on <temporary>  (actual time=985..985 rows=5 loops=1)
        -> Aggregate using temporary table  (actual time=985..985 rows=5 loops=1)
            -> Filter: ((timeline.prev_kind = 'ARR') and (timeline.event_time <= (timeline.prev_time + interval 12 hour)))  (cost=7.6..25.8 rows=3.4) (actual time=978..981 rows=12514 loops=1)
                -> Index lookup on timeline using <auto_key0> (kind='DEP')  (cost=0.253..25.8 rows=102) (actual time=978..980 rows=15260 loops=1)
                    -> Materialize CTE timeline  (cost=0..0 rows=0) (actual time=978..978 rows=29977 loops=1)
                        -> Window aggregate with buffering: lag(lax_events.kind) OVER w, lag(lax_events.event_time) OVER w, lag(lax_events.delay_min) OVER w  (actual time=899..954 rows=29977 loops=1)
                            -> Sort: lax_events.tail_number, lax_events.event_time  (cost=394818..394818 rows=10293) (actual time=899..900 rows=29977 loops=1)
                                -> Table scan on lax_events  (cost=379938..380070 rows=10293) (actual time=888..890 rows=29977 loops=1)
                                    -> Materialize union CTE lax_events  (cost=379938..379938 rows=10293) (actual time=888..888 rows=29977 loops=1)
                                        -> Filter: ((flight_lab.dest_code = 'LAX') and (flight_lab.arr_delay_min is not null) and (flight_lab.tail_number is not null) and (flight_lab.flight_date between '2024-01-01' and '2024-01-31'))  (cost=189450 rows=9263) (actual time=142..420 rows=14717 loops=1)
                                            -> Table scan on flight_lab  (cost=189450 rows=1.85e+6) (actual time=0.156..280 rows=1.86e+6 loops=1)
                                        -> Filter: ((flight_lab.cancelled = 0) and (flight_lab.origin_code = 'LAX') and (flight_lab.tail_number is not null) and (flight_lab.flight_date between '2024-01-01' and <cache>(('2024-01-31' + interval 1 day))))  (cost=189459 rows=1029) (actual time=158..463 rows=15260 loops=1)
                                            -> Table scan on flight_lab  (cost=189459 rows=1.85e+6) (actual time=0.16..308 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: INDEX(tail_number, sched_dep) | self-join + NOT EXISTS | Jan 2024**

```text
-> Sort: inbound_arrival  (actual time=24833..24833 rows=5 loops=1)
    -> Table scan on <temporary>  (actual time=24833..24833 rows=5 loops=1)
        -> Aggregate using temporary table  (actual time=24833..24833 rows=5 loops=1)
            -> Nested loop antijoin  (cost=3.57e+6 rows=1.23e+6) (actual time=165..24788 rows=12539 loops=1)
                -> Nested loop inner join  (cost=2.85e+6 rows=5035) (actual time=160..2620 rows=14851 loops=1)
                    -> Filter: ((a.dest_code = 'LAX') and (a.arr_delay_min is not null) and (a.flight_date between '2024-01-01' and '2024-01-31') and (a.tail_number is not null))  (cost=189517 rows=18527) (actual time=160..692 rows=14717 loops=1)
                        -> Table scan on a  (cost=189517 rows=1.85e+6) (actual time=0.178..538 rows=1.86e+6 loops=1)
                    -> Filter: ((d.cancelled = 0) and (d.origin_code = 'LAX'))  (cost=119 rows=0.272) (actual time=0.13..0.131 rows=1.01 loops=14717)
                        -> Index lookup on d using ix_tail_dep (tail_number=a.tail_number), with index condition: ((d.sched_dep > a.sched_arr) and (d.sched_dep <= (a.sched_arr + interval 12 hour)))  (cost=119 rows=245) (actual time=0.13..0.13 rows=1.36 loops=14717)
                -> Filter: ((x.cancelled = 0) and (x.origin_code = 'LAX') and (x.sched_dep > a.sched_arr) and (x.sched_dep < d.sched_dep))  (cost=29159 rows=245) (actual time=1.49..1.49 rows=0.156 loops=14851)
                    -> Index lookup on x using ix_tail_dep (tail_number=a.tail_number)  (cost=29159 rows=245) (actual time=0.0969..1.45 rows=673 loops=14851)

```

**EXPLAIN ANALYZE: INDEX(tail_number, sched_dep) | LAG window function | Jan 2024**

```text
-> Sort: inbound_arrival  (actual time=964..964 rows=5 loops=1)
    -> Table scan on <temporary>  (actual time=964..964 rows=5 loops=1)
        -> Aggregate using temporary table  (actual time=964..964 rows=5 loops=1)
            -> Filter: ((timeline.prev_kind = 'ARR') and (timeline.event_time <= (timeline.prev_time + interval 12 hour)))  (cost=7.6..25.8 rows=3.4) (actual time=956..960 rows=12514 loops=1)
                -> Index lookup on timeline using <auto_key0> (kind='DEP')  (cost=0.253..25.8 rows=102) (actual time=956..958 rows=15260 loops=1)
                    -> Materialize CTE timeline  (cost=0..0 rows=0) (actual time=956..956 rows=29977 loops=1)
                        -> Window aggregate with buffering: lag(lax_events.kind) OVER w, lag(lax_events.event_time) OVER w, lag(lax_events.delay_min) OVER w  (actual time=884..937 rows=29977 loops=1)
                            -> Sort: lax_events.tail_number, lax_events.event_time  (cost=394960..394960 rows=10293) (actual time=884..885 rows=29977 loops=1)
                                -> Table scan on lax_events  (cost=380080..380212 rows=10293) (actual time=874..876 rows=29977 loops=1)
                                    -> Materialize union CTE lax_events  (cost=380080..380080 rows=10293) (actual time=874..874 rows=29977 loops=1)
                                        -> Filter: ((flight_lab.dest_code = 'LAX') and (flight_lab.arr_delay_min is not null) and (flight_lab.tail_number is not null) and (flight_lab.flight_date between '2024-01-01' and '2024-01-31'))  (cost=189521 rows=9263) (actual time=141..421 rows=14717 loops=1)
                                            -> Table scan on flight_lab  (cost=189521 rows=1.85e+6) (actual time=0.154..280 rows=1.86e+6 loops=1)
                                        -> Filter: ((flight_lab.cancelled = 0) and (flight_lab.origin_code = 'LAX') and (flight_lab.tail_number is not null) and (flight_lab.flight_date between '2024-01-01' and <cache>(('2024-01-31' + interval 1 day))))  (cost=189530 rows=1029) (actual time=154..449 rows=15260 loops=1)
                                            -> Table scan on flight_lab  (cost=189530 rows=1.85e+6) (actual time=0.156..296 rows=1.86e+6 loops=1)

```

## E11: Point lookup (Q10)

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| flight_lab (no secondary index) | f: ALL / None / 1852440 | Using where | 721.6 ms | 664.3 ms | 1,861,859 | 0 |
| flight (UNIQUE natural key) | f: const / uq_flight_natural / 1 |  | 0.5 ms | 0.4 ms | 0 | 0 |

**EXPLAIN ANALYZE: flight_lab (no secondary index)**

```text
-> Filter: ((f.origin_code = 'BUR') and (f.flight_number = 1208) and (f.carrier_code = 'AA') and (f.flight_date = DATE'2023-01-01'))  (cost=188991 rows=185) (actual time=1.78..717 rows=1 loops=1)
    -> Table scan on f  (cost=188991 rows=1.85e+6) (actual time=0.288..646 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: flight (UNIQUE natural key)**

```text
-> Rows fetched before execution  (cost=0..0 rows=1) (actual time=47e-6..83e-6 rows=1 loops=1)

```

## E12: B+ tree size and height

```json
{
 "index_stats": {
  "delay_cause.PRIMARY": {
   "n_leaf_pages": 738,
   "size": 801
  },
  "flight.PRIMARY": {
   "n_leaf_pages": 8616,
   "size": 8682
  },
  "flight.fk_flight_cancel": {
   "n_leaf_pages": 1212,
   "size": 1379
  },
  "flight.fk_flight_carrier": {
   "n_leaf_pages": 1450,
   "size": 1699
  },
  "flight.fk_flight_dest": {
   "n_leaf_pages": 1640,
   "size": 1892
  },
  "flight.ix_flight_origin_arr": {
   "n_leaf_pages": 1890,
   "size": 2212
  },
  "flight.ix_flight_origin_date": {
   "n_leaf_pages": 1893,
   "size": 2212
  },
  "flight.ix_flight_origin_dephour": {
   "n_leaf_pages": 2236,
   "size": 2597
  },
  "flight.ix_flight_route_cover": {
   "n_leaf_pages": 2692,
   "size": 3110
  },
  "flight.ix_flight_tail_dep": {
   "n_leaf_pages": 2579,
   "size": 2982
  },
  "flight.uq_flight_natural": {
   "n_leaf_pages": 4503,
   "size": 5167
  },
  "weather_hour.PRIMARY": {
   "n_leaf_pages": 403,
   "size": 417
  }
 },
 "tables": [
  {
   "table": "delay_cause",
   "rows_estimate": 344646,
   "avg_row_length": 38,
   "data_mb": 12.5,
   "index_mb": 0.0
  },
  {
   "table": "flight",
   "rows_estimate": 1852870,
   "avg_row_length": 76,
   "data_mb": 135.7,
   "index_mb": 363.3
  },
  {
   "table": "weather_hour",
   "rows_estimate": 131378,
   "avg_row_length": 52,
   "data_mb": 6.5,
   "index_mb": 0.0
  }
 ],
 "title": "B+ tree size and height",
 "minutes": 0.0
}
```

## E13: Write cost of the final indexes

```json
{
 "write_results": [
  {
   "label": "write_pk_only",
   "indexes": 1,
   "runs_s": [
    1.1537170689998675,
    1.0259090939998714,
    0.984955169999921
   ],
   "median_s": 1.0259090939998714,
   "data_mb": 14.5,
   "index_mb": 0.0
  },
  {
   "label": "write_all_indexes",
   "indexes": 10,
   "runs_s": [
    5.32062829699953,
    4.984931322999728,
    4.749750214999949
   ],
   "median_s": 4.984931322999728,
   "data_mb": 14.5,
   "index_mb": 58.6
  }
 ],
 "title": "Write cost of the final indexes",
 "minutes": 0.3
}
```

## E14: GROUP BY on workload queries Q1, Q3, Q7

| Case | Plan (table: type / key / est. rows) | Extra | First run | Warm median | Rows read (next + rnd_next) | Sort merge passes |
| --- | --- | --- | --- | --- | --- | --- |
| Q1 (GROUP BY origin, month expression) | no index | f: ALL / None / 1852870 | Using where; Using temporary; Using filesort | 3,214.5 ms | 2,995.2 ms | 1,862,070 | 0 |
| Q1 (GROUP BY origin, month expression) | INDEX(origin_code, flight_date) | f: ALL / None / 1854163 | Using where; Using temporary; Using filesort | 2,919.0 ms | 2,885.1 ms | 1,862,070 | 0 |
| Q1 (GROUP BY origin, month expression) | covering index | f: range / ix_cover / 1636730 | Using where; Using index; Using temporary; Using filesort | 2,227.9 ms | 2,251.9 ms | 931,122 | 0 |
| Q3 (GROUP BY origin, HOUR(sched_dep)) | no index | <derived2>: ALL / None / 10290 ; f: ALL / None / 1852440 | Using filesort ; Using where; Using temporary | 820.7 ms | 785.9 ms | 1,862,124 | 0 |
| Q3 (GROUP BY origin, HOUR(sched_dep)) | INDEX(origin_code, flight_date) | <derived2>: ALL / None / 162605 ; f: ALL / None / 1852870 | Using filesort ; Using where; Using temporary | 776.9 ms | 771.2 ms | 1,862,124 | 0 |
| Q3 (GROUP BY origin, HOUR(sched_dep)) | covering index | <derived2>: ALL / None / 162085 ; f: range / ix_cover / 1620855 | Using filesort ; Using where; Using index; Using temporary | 549.6 ms | 537.7 ms | 931,167 | 0 |
| Q7 (GROUP BY origin, YEAR(flight_date), cause) | no index | cr: ALL / None / 4 ; f: ALL / None / 1852870 | Using temporary; Using filesort ; Using where; Using join buffer (hash join) | 309.4 ms | 300.0 ms | 1,862,032 | 0 |
| Q7 (GROUP BY origin, YEAR(flight_date), cause) | INDEX(origin_code, flight_date) | cr: ALL / None / 4 ; f: ALL / None / 1852440 | Using temporary; Using filesort ; Using where; Using join buffer (hash join) | 288.3 ms | 284.3 ms | 1,862,032 | 0 |
| Q7 (GROUP BY origin, YEAR(flight_date), cause) | covering index | f: range / ix_cover / 8239 ; cr: ALL / None / 4 | Using where; Using index; Using temporary; Using filesort ; Using where; Using join buffer (hash join) | 6.3 ms | 6.9 ms | 8,412 | 0 |
| Q7 by origin + cause only | no index | f: ALL / None / 1853301 | Using where; Using temporary | 276.2 ms | 272.7 ms | 1,861,877 | 0 |
| Q7 by origin + cause only | INDEX(cancelled, origin_code, cancellation_code) | f: range / ix_cancel / 8239 | Using where; Using index | 2.7 ms | 2.7 ms | 8,239 | 0 |

**EXPLAIN ANALYZE: Q1 (GROUP BY origin, month expression) | no index**

```text
-> Sort: f.origin_code, `month`, season  (actual time=2996..2996 rows=180 loops=1)
    -> Table scan on <temporary>  (actual time=2996..2996 rows=180 loops=1)
        -> Aggregate using temporary table  (actual time=2996..2996 rows=180 loops=1)
            -> Filter: ((f.cancelled = 0) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=188896 rows=10293) (actual time=0.169..627 rows=922668 loops=1)
                -> Table scan on f  (cost=188896 rows=1.85e+6) (actual time=0.163..320 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: Q1 (GROUP BY origin, month expression) | INDEX(origin_code, flight_date)**

```text
-> Sort: f.origin_code, `month`, season  (actual time=2944..2944 rows=180 loops=1)
    -> Table scan on <temporary>  (actual time=2944..2944 rows=180 loops=1)
        -> Aggregate using temporary table  (actual time=2944..2944 rows=180 loops=1)
            -> Filter: ((f.cancelled = 0) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=188281 rows=162670) (actual time=0.141..604 rows=922668 loops=1)
                -> Table scan on f  (cost=188281 rows=1.85e+6) (actual time=0.136..306 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: Q1 (GROUP BY origin, month expression) | covering index**

```text
-> Sort: f.origin_code, `month`, season  (actual time=2340..2340 rows=180 loops=1)
    -> Table scan on <temporary>  (actual time=2340..2340 rows=180 loops=1)
        -> Aggregate using temporary table  (actual time=2340..2340 rows=180 loops=1)
            -> Filter: ((f.cancelled = 0) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=334720 rows=163673) (actual time=0.218..416 rows=922668 loops=1)
                -> Covering index range scan on f using ix_cover over (origin_code = 'BUR' AND '2023-01-01' <= flight_date <= '2025-12-31' AND cancelled = 0) OR (origin_code = 'LAX' AND '2023-01-01' <= flight_date <= '2025-12-31' AND cancelled = 0) OR (3 more)  (cost=334720 rows=1.64e+6) (actual time=0.216..182 rows=930902 loops=1)

```

**EXPLAIN ANALYZE: Q3 (GROUP BY origin, HOUR(sched_dep)) | no index**

```text
-> Sort: hourly.airport, hourly.dep_hour  (actual time=841..841 rows=87 loops=1)
    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=841..841 rows=87 loops=1)
        -> Temporary table  (cost=0..0 rows=0) (actual time=841..841 rows=87 loops=1)
            -> Window aggregate: rank() OVER (PARTITION BY hourly.airport ORDER BY hourly.avg_dep_delay desc )   (actual time=841..841 rows=87 loops=1)
                -> Sort: hourly.airport, hourly.avg_dep_delay DESC  (cost=2.6..2.6 rows=0) (actual time=841..841 rows=87 loops=1)
                    -> Table scan on hourly  (cost=2.5..2.5 rows=0) (actual time=841..841 rows=87 loops=1)
                        -> Materialize CTE hourly  (cost=0..0 rows=0) (actual time=841..841 rows=87 loops=1)
                            -> Filter: (`count(0)` >= 100)  (actual time=841..841 rows=87 loops=1)
                                -> Table scan on <temporary>  (actual time=841..841 rows=88 loops=1)
                                    -> Aggregate using temporary table  (actual time=841..841 rows=88 loops=1)
                                        -> Filter: ((f.cancelled = 0) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=189112 rows=10290) (actual time=0.202..633 rows=922668 loops=1)
                                            -> Table scan on f  (cost=189112 rows=1.85e+6) (actual time=0.195..350 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: Q3 (GROUP BY origin, HOUR(sched_dep)) | INDEX(origin_code, flight_date)**

```text
-> Sort: hourly.airport, hourly.dep_hour  (actual time=824..824 rows=87 loops=1)
    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=824..824 rows=87 loops=1)
        -> Temporary table  (cost=0..0 rows=0) (actual time=824..824 rows=87 loops=1)
            -> Window aggregate: rank() OVER (PARTITION BY hourly.airport ORDER BY hourly.avg_dep_delay desc )   (actual time=824..824 rows=87 loops=1)
                -> Sort: hourly.airport, hourly.avg_dep_delay DESC  (cost=2.6..2.6 rows=0) (actual time=824..824 rows=87 loops=1)
                    -> Table scan on hourly  (cost=2.5..2.5 rows=0) (actual time=824..824 rows=87 loops=1)
                        -> Materialize CTE hourly  (cost=0..0 rows=0) (actual time=824..824 rows=87 loops=1)
                            -> Filter: (`count(0)` >= 100)  (actual time=824..824 rows=87 loops=1)
                                -> Table scan on <temporary>  (actual time=824..824 rows=88 loops=1)
                                    -> Aggregate using temporary table  (actual time=824..824 rows=88 loops=1)
                                        -> Filter: ((f.cancelled = 0) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=188284 rows=162605) (actual time=0.202..622 rows=922668 loops=1)
                                            -> Table scan on f  (cost=188284 rows=1.85e+6) (actual time=0.195..337 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: Q3 (GROUP BY origin, HOUR(sched_dep)) | covering index**

```text
-> Sort: hourly.airport, hourly.dep_hour  (actual time=575..575 rows=87 loops=1)
    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=575..575 rows=87 loops=1)
        -> Temporary table  (cost=0..0 rows=0) (actual time=575..575 rows=87 loops=1)
            -> Window aggregate: rank() OVER (PARTITION BY hourly.airport ORDER BY hourly.avg_dep_delay desc )   (actual time=575..575 rows=87 loops=1)
                -> Sort: hourly.airport, hourly.avg_dep_delay DESC  (cost=2.6..2.6 rows=0) (actual time=575..575 rows=87 loops=1)
                    -> Table scan on hourly  (cost=2.5..2.5 rows=0) (actual time=575..575 rows=87 loops=1)
                        -> Materialize CTE hourly  (cost=0..0 rows=0) (actual time=575..575 rows=87 loops=1)
                            -> Filter: (`count(0)` >= 100)  (actual time=575..575 rows=87 loops=1)
                                -> Table scan on <temporary>  (actual time=575..575 rows=88 loops=1)
                                    -> Aggregate using temporary table  (actual time=575..575 rows=88 loops=1)
                                        -> Filter: ((f.cancelled = 0) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.flight_date between '2023-01-01' and '2025-12-31'))  (cost=332442 rows=162086) (actual time=0.17..386 rows=922668 loops=1)
                                            -> Covering index range scan on f using ix_cover over (origin_code = 'BUR' AND '2023-01-01' <= flight_date <= '2025-12-31' AND cancelled = 0) OR (origin_code = 'LAX' AND '2023-01-01' <= flight_date <= '2025-12-31' AND cancelled = 0) OR (3 more)  (cost=332442 rows=1.62e+6) (actual time=0.168..179 rows=930902 loops=1)

```

**EXPLAIN ANALYZE: Q7 (GROUP BY origin, YEAR(flight_date), cause) | no index**

```text
-> Sort: f.origin_code, `year`, cancellations DESC  (actual time=341..341 rows=49 loops=1)
    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=341..341 rows=49 loops=1)
        -> Temporary table  (cost=0..0 rows=0) (actual time=341..341 rows=49 loops=1)
            -> Window aggregate with buffering: sum(```count(0)```) OVER (PARTITION BY f.origin_code,`year` )   (actual time=341..341 rows=49 loops=1)
                -> Sort: f.origin_code, `year`  (actual time=341..341 rows=49 loops=1)
                    -> Table scan on <temporary>  (actual time=341..341 rows=49 loops=1)
                        -> Aggregate using temporary table  (actual time=341..341 rows=49 loops=1)
                            -> Inner hash join (f.cancellation_code = cr.`code`)  (cost=184217 rows=185) (actual time=0.176..337 rows=8239 loops=1)
                                -> Filter: ((f.cancelled = 1) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')))  (cost=45359 rows=9264) (actual time=0.148..336 rows=8239 loops=1)
                                    -> Table scan on f  (cost=45359 rows=1.85e+6) (actual time=0.133..289 rows=1.86e+6 loops=1)
                                -> Hash
                                    -> Table scan on cr  (cost=1.4 rows=4) (actual time=0.0223..0.0236 rows=4 loops=1)

```

**EXPLAIN ANALYZE: Q7 (GROUP BY origin, YEAR(flight_date), cause) | INDEX(origin_code, flight_date)**

```text
-> Sort: f.origin_code, `year`, cancellations DESC  (actual time=329..329 rows=49 loops=1)
    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=329..329 rows=49 loops=1)
        -> Temporary table  (cost=0..0 rows=0) (actual time=329..329 rows=49 loops=1)
            -> Window aggregate with buffering: sum(```count(0)```) OVER (PARTITION BY f.origin_code,`year` )   (actual time=329..329 rows=49 loops=1)
                -> Sort: f.origin_code, `year`  (actual time=329..329 rows=49 loops=1)
                    -> Table scan on <temporary>  (actual time=329..329 rows=49 loops=1)
                        -> Aggregate using temporary table  (actual time=329..329 rows=49 loops=1)
                            -> Inner hash join (f.cancellation_code = cr.`code`)  (cost=179215 rows=571) (actual time=0.164..325 rows=8239 loops=1)
                                -> Filter: ((f.cancelled = 1) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')))  (cost=43584 rows=16258) (actual time=0.143..324 rows=8239 loops=1)
                                    -> Table scan on f  (cost=43584 rows=1.85e+6) (actual time=0.128..276 rows=1.86e+6 loops=1)
                                -> Hash
                                    -> Table scan on cr  (cost=1.4 rows=4) (actual time=0.0142..0.0155 rows=4 loops=1)

```

**EXPLAIN ANALYZE: Q7 (GROUP BY origin, YEAR(flight_date), cause) | covering index**

```text
-> Sort: f.origin_code, `year`, cancellations DESC  (actual time=7.92..7.92 rows=49 loops=1)
    -> Table scan on <temporary>  (cost=2.5..2.5 rows=0) (actual time=7.9..7.91 rows=49 loops=1)
        -> Temporary table  (cost=0..0 rows=0) (actual time=7.9..7.9 rows=49 loops=1)
            -> Window aggregate with buffering: sum(```count(0)```) OVER (PARTITION BY f.origin_code,`year` )   (actual time=7.86..7.89 rows=49 loops=1)
                -> Sort: f.origin_code, `year`  (actual time=7.85..7.85 rows=49 loops=1)
                    -> Table scan on <temporary>  (actual time=7.83..7.83 rows=49 loops=1)
                        -> Aggregate using temporary table  (actual time=7.83..7.83 rows=49 loops=1)
                            -> Nested loop inner join  (cost=4558 rows=8239) (actual time=0.127..4.94 rows=8239 loops=1)
                                -> Filter: ((f.cancelled = 1) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')) and (f.cancellation_code is not null))  (cost=1674 rows=8239) (actual time=0.124..2.99 rows=8239 loops=1)
                                    -> Covering index range scan on f using ix_cover over (cancelled = 1 AND origin_code = 'BUR') OR (cancelled = 1 AND origin_code = 'LAX') OR (3 more)  (cost=1674 rows=8239) (actual time=0.123..1.91 rows=8239 loops=1)
                                -> Single-row index lookup on cr using PRIMARY (code=f.cancellation_code)  (cost=0.25 rows=1) (actual time=145e-6..157e-6 rows=1 loops=8239)

```

**EXPLAIN ANALYZE: Q7 by origin + cause only | no index**

```text
-> Table scan on <temporary>  (actual time=310..310 rows=17 loops=1)
    -> Aggregate using temporary table  (actual time=310..310 rows=17 loops=1)
        -> Filter: ((f.cancelled = 1) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')))  (cost=188674 rows=92665) (actual time=0.166..308 rows=8239 loops=1)
            -> Table scan on f  (cost=188674 rows=1.85e+6) (actual time=0.151..259 rows=1.86e+6 loops=1)

```

**EXPLAIN ANALYZE: Q7 by origin + cause only | INDEX(cancelled, origin_code, cancellation_code)**

```text
-> Group aggregate: count(0)  (cost=2495 rows=3344) (actual time=0.293..2.84 rows=17 loops=1)
    -> Filter: ((f.cancelled = 1) and (f.origin_code in ('LAX','BUR','LGB','SNA','ONT')))  (cost=1671 rows=8239) (actual time=0.188..2.36 rows=8239 loops=1)
        -> Covering index range scan on f using ix_cancel over (cancelled = 1 AND origin_code = 'BUR') OR (cancelled = 1 AND origin_code = 'LAX') OR (3 more)  (cost=1671 rows=8239) (actual time=0.187..1.61 rows=8239 loops=1)

```
