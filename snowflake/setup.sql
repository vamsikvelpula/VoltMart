-- ──────────────────────────────────────────────────────────────────────
-- Practice Snowflake setup: warehouse, database, schema, tables, stage
-- Run this once before loading data. The Python loader will also run it.
-- ──────────────────────────────────────────────────────────────────────

CREATE WAREHOUSE IF NOT EXISTS PRACTICE_WH
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

CREATE DATABASE IF NOT EXISTS VOLTMART;

USE DATABASE VOLTMART;
USE SCHEMA PUBLIC;
USE WAREHOUSE PRACTICE_WH;

-- ─── Tables ───────────────────────────────────────────────────────────

CREATE OR REPLACE TABLE customers (
  customer_id        INT          PRIMARY KEY,
  first_name         VARCHAR(50),
  last_name          VARCHAR(50),
  email              VARCHAR(100) UNIQUE,
  phone              VARCHAR(20),
  city               VARCHAR(50),
  country            VARCHAR(50),
  signup_date        DATE,
  customer_segment   VARCHAR(20),
  is_active          BOOLEAN
);

CREATE OR REPLACE TABLE orders (
  order_id       INT           PRIMARY KEY,
  customer_id    INT           REFERENCES customers(customer_id),
  order_date     DATE,
  shipped_date   DATE,
  status         VARCHAR(20),
  product_name   VARCHAR(100),
  category       VARCHAR(50),
  quantity       INT,
  unit_price     DECIMAL(10,2),
  discount_pct   DECIMAL(5,2),
  region         VARCHAR(30)
);

CREATE OR REPLACE TABLE billing (
  billing_id       INT           PRIMARY KEY,
  order_id         INT           REFERENCES orders(order_id),
  customer_id      INT           REFERENCES customers(customer_id),
  invoice_date     DATE,
  due_date         DATE,
  amount_due       DECIMAL(10,2),
  amount_paid      DECIMAL(10,2),
  payment_date     DATE,
  payment_method   VARCHAR(30),
  payment_status   VARCHAR(20)
);

-- ─── Device catalog (master + 3 specialized) ──────────────────────────

CREATE OR REPLACE TABLE device (
  device_id           INT          PRIMARY KEY,
  category            VARCHAR(20)  NOT NULL,
  brand               VARCHAR(50)  NOT NULL,
  model_name          VARCHAR(100) NOT NULL,
  sku                 VARCHAR(30)  NOT NULL,
  base_price          DECIMAL(10,2) NOT NULL,
  launch_date         DATE         NOT NULL,
  in_stock            INT          NOT NULL,
  weight_grams        INT          NOT NULL,
  color               VARCHAR(30)  NOT NULL,
  warranty_months     INT          NOT NULL,
  country_of_origin   VARCHAR(30)  NOT NULL,
  shipping_region     VARCHAR(30)  NOT NULL,
  is_available        BOOLEAN      NOT NULL
);

CREATE OR REPLACE TABLE smartphones (
  smartphone_id        INT           PRIMARY KEY,
  device_id            INT           NOT NULL REFERENCES device(device_id),
  screen_size_inches   DECIMAL(3,1)  NOT NULL,
  ram_gb               INT           NOT NULL,
  storage_gb           INT           NOT NULL,
  battery_mah          INT           NOT NULL,
  rear_camera_mp       INT           NOT NULL,
  front_camera_mp      INT           NOT NULL,
  os                   VARCHAR(20)   NOT NULL,
  os_version           VARCHAR(20)   NOT NULL,
  network_5g           BOOLEAN       NOT NULL,
  refresh_rate_hz      INT           NOT NULL,
  ip_rating            VARCHAR(10)   NOT NULL,
  processor            VARCHAR(50)   NOT NULL,
  sim_type             VARCHAR(20)   NOT NULL,
  fast_charging_w      INT           NOT NULL
);

CREATE OR REPLACE TABLE laptops (
  laptop_id            INT           PRIMARY KEY,
  device_id            INT           NOT NULL REFERENCES device(device_id),
  screen_size_inches   DECIMAL(3,1)  NOT NULL,
  processor            VARCHAR(60)   NOT NULL,
  ram_gb               INT           NOT NULL,
  storage_gb           INT           NOT NULL,
  gpu                  VARCHAR(60)   NOT NULL,
  battery_hours        DECIMAL(4,1)  NOT NULL,
  weight_kg            DECIMAL(4,2)  NOT NULL,
  os                   VARCHAR(30)   NOT NULL,
  usb_c_ports          INT           NOT NULL,
  usb_a_ports          INT           NOT NULL,
  keyboard_backlight   BOOLEAN       NOT NULL,
  touchscreen          BOOLEAN       NOT NULL,
  form_factor          VARCHAR(30)   NOT NULL
);

CREATE OR REPLACE TABLE accessories (
  accessory_id         INT           PRIMARY KEY,
  device_id            INT           NOT NULL REFERENCES device(device_id),
  accessory_type       VARCHAR(40)   NOT NULL,
  compatibility        VARCHAR(40)   NOT NULL,
  color                VARCHAR(30)   NOT NULL,
  material             VARCHAR(30)   NOT NULL,
  wireless             BOOLEAN       NOT NULL,
  power_watts          INT           NOT NULL,
  length_meters        DECIMAL(4,2)  NOT NULL,
  package_contents     VARCHAR(100)  NOT NULL,
  rating_avg           DECIMAL(2,1)  NOT NULL,
  review_count         INT           NOT NULL
);

-- ─── Stage + file format for CSV loading ──────────────────────────────

CREATE OR REPLACE FILE FORMAT csv_format
  TYPE = CSV
  FIELD_DELIMITER = ','
  SKIP_HEADER = 1
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  NULL_IF = ('', 'NULL')
  EMPTY_FIELD_AS_NULL = TRUE;

CREATE OR REPLACE STAGE practice_stage
  FILE_FORMAT = csv_format;
