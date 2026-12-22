ALTER TABLE farm_plots ADD COLUMN IF NOT EXISTS irrigation_type text NOT NULL DEFAULT 'rainfed'
  CHECK (irrigation_type IN ('rainfed','drip','sprinkler','manual_watering_can'));
