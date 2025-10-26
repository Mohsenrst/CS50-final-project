-- Create database schema for the Pavement Condition Management System (PCI Lite)

-- Table 1: segments (Road Segments)
CREATE TABLE segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,         -- Segment name or ID (created from road_type and street)

    -- Location and Road Type Columns
    province TEXT,              -- Province name (Constant: Tehran)
    city TEXT,                  -- City name (Constant: Tehran)
    street TEXT,                -- Street or Axis name
    road_type TEXT,             -- Road type: Highway (بزرگراه) or Street (خیابان)

    start_km REAL NOT NULL,     -- Start kilometerage of the segment
    end_km REAL NOT NULL,       -- End kilometerage of the segment
    length REAL,                -- Segment length (in meters)
    width REAL,                 -- Segment width (in meters)
    area REAL,                  -- Segment area (in square meters) - for PCI calculations
    last_pci REAL,              -- Last calculated PCI value

    -- Last Survey Date (Shamsi)
    last_survey_date TEXT,      -- Date of the last condition survey (in Shamsi format)
    recommended_action TEXT     -- Recommended action (e.g., 'Minor Maintenance', 'Overlay')
);

-- Table 2: distresses (Distresses)
CREATE TABLE distresses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    segment_id INTEGER NOT NULL,    -- Foreign key to the segments table
    distress_type TEXT NOT NULL,    -- Type of distress
    severity TEXT NOT NULL,         -- Severity (e.g., 'پایین', 'متوسط', 'بالا' - Low, Medium, High)
    quantity REAL NOT NULL,         -- Distress quantity (e.g., crack length in meters, or pothole count)
    unit TEXT NOT NULL,             -- Unit of measurement (e.g., 'm', 'count')
    distress_km REAL NOT NULL,      -- Precise kilometerage of the distress location within the segment

    -- Distress Record Date (Shamsi)
    survey_date TEXT NOT NULL,      -- Date the distress was recorded (in Shamsi format)

    FOREIGN KEY (segment_id) REFERENCES segments (id)
);

-- Table 3: actions (Actions)
-- This table stores executed actions (repairs or maintenance) on each segment.
CREATE TABLE actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    segment_id INTEGER NOT NULL,            -- Foreign key to the segments table
    action_date TEXT NOT NULL,              -- Date the action was executed (Shamsi)
    action_description TEXT NOT NULL,       -- Description of the action (e.g., 'Pothole repair', 'Asphalt overlay')

    FOREIGN KEY (segment_id) REFERENCES segments (id)
);

-- No sample data inserts included to keep the dashboard empty at startup
