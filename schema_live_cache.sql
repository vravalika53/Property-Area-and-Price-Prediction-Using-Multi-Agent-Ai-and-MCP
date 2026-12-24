CREATE TABLE IF NOT EXISTS live_property_listings (
    listing_key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    provider_listing_id TEXT,
    locality TEXT,
    listing_type TEXT,
    price_rupees NUMERIC,
    area_sqft NUMERIC,
    bedrooms INTEGER,
    price_per_sqft NUMERIC,
    raw_listing JSONB NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL,
    search_location TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_live_property_locality
    ON live_property_listings (lower(locality));
CREATE INDEX IF NOT EXISTS idx_live_property_fetched
    ON live_property_listings (fetched_at DESC);
