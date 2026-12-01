# Stage 3.1: Database Design

This document explains how the flat Superstore table was turned into a relational database, why each key was chosen, and where the data refused to fit a textbook design. The DDL is in [`sql/01_schema.sql`](../sql/01_schema.sql), the load in [`sql/02_load_from_staging.sql`](../sql/02_load_from_staging.sql), and the build and its 19 checks in [`src/build_database.py`](../src/build_database.py) (report: [`reports/database_build_report.md`](../reports/database_build_report.md)).

## Entity-relationship diagram

```mermaid
erDiagram
    regions ||--o{ states : "has"
    states ||--o{ orders : "ships to"
    customers ||--o{ order_lines : "buys"
    orders ||--|{ order_lines : "contains"
    products ||--o{ order_lines : "sold as"
    orders ||--o| order_returns : "may be returned"

    regions {
        TEXT region PK
        TEXT regional_manager UK
    }
    states {
        TEXT country PK
        TEXT state_province PK
        TEXT region FK
    }
    customers {
        TEXT customer_id PK
        TEXT customer_name
        TEXT segment
    }
    products {
        TEXT product_key PK
        TEXT product_id
        TEXT product_name
        TEXT category
        TEXT sub_category
        INT is_ambiguous_product_id
    }
    orders {
        TEXT order_id PK
        TEXT order_date
        TEXT ship_date
        TEXT ship_mode
        TEXT country FK
        TEXT state_province FK
    }
    order_returns {
        TEXT order_id PK, FK
    }
    order_lines {
        INT row_id PK
        TEXT order_id FK
        TEXT customer_id FK
        TEXT product_key FK
        TEXT city
        TEXT postal_code
        REAL sales
        INT quantity
        REAL discount
        REAL profit
    }
```

Row counts after loading: regions 4, states 59, customers 804, products 1,894, orders 5,111, order_returns 296, order_lines 10,194.

## Tables and keys

| Table | Grain (one row is...) | Primary key | Foreign keys |
|---|---|---|---|
| `regions` | a sales region | `region` | none (`regional_manager` is UNIQUE) |
| `states` | a state or province within a country | (`country`, `state_province`) | `region` to `regions` |
| `customers` | a customer | `customer_id` | none |
| `products` | a distinct product (ID plus name) | `product_key` | none |
| `orders` | an order | `order_id` | (`country`, `state_province`) to `states` |
| `order_returns` | a returned order | `order_id` | `order_id` to `orders` |
| `order_lines` | a line on an order (the fact table) | `row_id` | `order_id`, `customer_id`, `product_key` |

Other constraints: `segment` is restricted by CHECK; `ship_date >= order_date`; `sales > 0`; `quantity >= 1`; `discount` in [0, 1); `product_key` must equal `product_id || ' | ' || product_name`. Six indexes cover the foreign keys used in joins. `PRAGMA foreign_keys = ON` is required in every SQLite connection because SQLite does not enforce foreign keys by default.

The view `v_sales` joins everything back into one wide table (with year, month, ship lag, loss and return flags). The build script uses it to prove the round trip: all 356,790 values of the original table are recovered exactly from the normalised tables.

## Decision 1: why `product_key` exists

The audit found that 32 Product IDs are each used by two different products, with different names (typically about three times apart, and more than 10% apart in all 32 cases). Using Product ID alone as a primary key would silently merge different products and misstate their sales and profit.

The approved design keeps the original Product ID and Product Name unchanged and builds `product_key = product_id || ' | ' || product_name`. Properties:

- Nothing is lost: both original columns remain, and a CHECK constraint stops the key drifting from them.
- It is human-readable, so query output can be understood without a lookup.
- It is deterministic, so rebuilding the database gives the same keys (a surrogate integer would depend on load order).
- `is_ambiguous_product_id` flags the 64 affected products so analysts can see them.

Cost: a text key is slower and larger than an integer. At 10,194 rows that is irrelevant; at tens of millions of rows a surrogate integer key with a mapping table would be the better engineering choice.

Q18 quantifies the effect: the 32 shared IDs correspond to 64 products, 343 order lines and 4.21% of sales (97,934.61). Analysing by Product ID alone would have blended those products.

## Decision 2: customer, city and postal code live on the order line

A textbook design would put `customer_id` and the ship-to address on `orders`. The data does not support that:

- 2 orders (CA-2025-121465 and CA-2026-130494) each have 4 lines with 4 different customer IDs (flagged `is_customer_id_conflict`).
- 2 orders (CA-2023-131807 and CA-2026-131807) each ship to 2 different cities.

If these columns were on `orders`, the load would either fail or silently pick one value. Keeping them on `order_lines` stores exactly what the source says. The trade-off is that "orders by customer" has to be derived from lines (`COUNT(DISTINCT order_id)`), which every customer query does. `state_province` and `country` are single-valued per order and therefore sit on `orders`.

## Decision 3: how the load proves the keys are real

Dimensions are loaded with `INSERT ... SELECT DISTINCT` from a staging table into tables that already have their primary keys. If any key had more than one set of attributes (for example the same customer ID with two different names), the DISTINCT would return two rows and the primary key would reject the second, failing the load. The load succeeded, which is evidence the keys are valid. This is also how the product-ID problem was exposed.

## Assumptions and limitations

- **Synthetic timeline.** Order dates run 2023-01-03 to 2026-12-30, and 497 order lines are dated after the audit date (2026-11-29). The audit concluded the timeline is synthetic, because a real company cannot have orders dated in the future. Trends over time describe the file, not a real company. All of these lines are kept and flagged (`is_future_dated_order`); Q09 and Q32 show their size.
- **Sales net of discount.** Inferred from price constancy (96.6% of products have a constant implied unit price when discount is added back, versus 8.6% otherwise), not stated in any source documentation.
- **Returns.** The returns table is order level only. The source does not say whether Sales and Profit already net out returned goods, so returned orders are reported separately and never subtracted.
- **Regions and managers.** The region-to-manager mapping comes from the People sheet and is assumed current for the entire period.
- **Currency and units.** Not stated by the source; amounts are treated as a single currency.
- **No time dimension table.** Dates are stored as ISO text and processed with `strftime`. A calendar table would be added in a production warehouse.
- **SQLite typing.** SQLite uses type affinity; the declared types are documentation of intent and are not strictly enforced (see [SQLite versus SQL Server](06_sqlite_vs_sql_server.md)).
