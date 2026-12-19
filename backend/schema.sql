CREATE TABLE IF NOT EXISTS shipments (
  id SERIAL PRIMARY KEY,
  number TEXT UNIQUE NOT NULL,
  carrier TEXT,
  status TEXT,
  eta TIMESTAMPTZ,
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS events (
  id SERIAL PRIMARY KEY,
  shipment_id INT REFERENCES shipments(id) ON DELETE CASCADE,
  label TEXT,
  location TEXT,
  lat DOUBLE PRECISION,
  lng DOUBLE PRECISION,
  occurred_at TIMESTAMPTZ,
  UNIQUE (shipment_id, label, occurred_at)
);

CREATE TABLE IF NOT EXISTS alerts (
  id SERIAL PRIMARY KEY,
  shipment_id INT REFERENCES shipments(id) ON DELETE CASCADE,
  phone TEXT NOT NULL,
  UNIQUE (shipment_id, phone)
);
