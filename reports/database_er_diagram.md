# Online Retail database

```mermaid
erDiagram
    customers |o--o{ orders : places
    orders ||--o{ order_items : contains
    products ||--o{ order_items : identifies
    customers |o--o{ model_predictions : targets
    products |o--o{ model_predictions : targets

    customers {
        varchar customer_id PK
        varchar country
        date first_seen_date
        date last_seen_date
    }
    products {
        varchar stock_code PK
        text description
        boolean is_merchandise
    }
    orders {
        varchar invoice_no PK
        datetime invoice_datetime
        varchar customer_id FK
        varchar country
        boolean is_cancellation
    }
    order_items {
        bigint order_item_id PK
        bigint source_staging_id UK
        varchar invoice_no FK
        varchar stock_code FK
        int quantity
        decimal unit_price
    }
    model_predictions {
        bigint prediction_id PK
        varchar customer_id FK
        varchar stock_code FK
        varchar model_name
        varchar model_version
        json prediction
        decimal score
        timestamp created_at
    }
```

The source invoice number identifies an order. When a source invoice has several timestamps, the order stores the earliest and staging keeps the individual timestamps. Unknown customer IDs stay NULL.

Each order item keeps its unique staging row ID for traceability and reruns. The schema enforces uniqueness for that ID. A model prediction references a customer, a product, or both.
