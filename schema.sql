-- ============================================
-- AMR Surveillance Database Schema
-- Author: Humayra
-- Date: 22/04/26
-- ============================================

-- Drop existing tables (for clean restart)
DROP TABLE IF EXISTS projections CASCADE;
DROP TABLE IF EXISTS surveillance_data CASCADE;
DROP TABLE IF EXISTS locations CASCADE;
DROP TABLE IF EXISTS antibiotics CASCADE;
DROP TABLE IF EXISTS organisms CASCADE;

-- ============================================
-- TABLE: organisms
-- ============================================
CREATE TABLE organisms (
    organism_id SERIAL PRIMARY KEY,
    scientific_name VARCHAR(100) NOT NULL UNIQUE,
    gram_type VARCHAR(20) CHECK (gram_type IN ('Gram-positive', 'Gram-negative', 'Other')),
    pathogen_priority VARCHAR(20) CHECK (pathogen_priority IN ('Critical', 'High', 'Medium')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- TABLE: antibiotics
-- ============================================
CREATE TABLE antibiotics (
    antibiotic_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    class VARCHAR(100) NOT NULL,
    who_aware_category VARCHAR(10) CHECK (who_aware_category IN ('Access', 'Watch', 'Reserve')),
    mechanism_of_action VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- TABLE: locations
-- ============================================
CREATE TABLE locations (
    location_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    level VARCHAR(20) CHECK (level IN ('Global', 'Region', 'Country', 'Division', 'Hospital')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (name, level)
);

-- ============================================
-- TABLE: surveillance_data
-- ============================================
CREATE TABLE surveillance_data (
    record_id SERIAL PRIMARY KEY,
    organism_id INTEGER NOT NULL REFERENCES organisms(organism_id),
    antibiotic_id INTEGER NOT NULL REFERENCES antibiotics(antibiotic_id),
    location_id INTEGER NOT NULL REFERENCES locations(location_id),
    year INTEGER NOT NULL CHECK (year BETWEEN 2016 AND 2030),
    specimen_type VARCHAR(50) CHECK (specimen_type IN ('Blood', 'Urine', 'Stool', 'Sputum', 'Wound', 'Other')),
    resistance_rate_percent DECIMAL(5, 2) CHECK (resistance_rate_percent BETWEEN 0 AND 100),
    sample_size INTEGER CHECK (sample_size > 0),
    tested_isolates INTEGER CHECK (tested_isolates > 0),
    resistant_isolates INTEGER CHECK (resistant_isolates >= 0),
    data_source VARCHAR(50) CHECK (data_source IN ('WHO-GLASS', 'IEDCR', 'ResistanceMap', 'Published Literature')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (organism_id, antibiotic_id, location_id, year, specimen_type, data_source)
);

-- ============================================
-- TABLE: projections
-- ============================================
CREATE TABLE projections (
    projection_id SERIAL PRIMARY KEY,
    organism_id INTEGER NOT NULL REFERENCES organisms(organism_id),
    antibiotic_id INTEGER NOT NULL REFERENCES antibiotics(antibiotic_id),
    location_id INTEGER NOT NULL REFERENCES locations(location_id),
    projection_year INTEGER NOT NULL CHECK (projection_year BETWEEN 2024 AND 2030),
    scenario VARCHAR(20) CHECK (scenario IN ('Baseline', 'Optimistic', 'Pessimistic')),
    projected_resistance_rate DECIMAL(5, 2) CHECK (projected_resistance_rate BETWEEN 0 AND 100),
    confidence_interval_lower DECIMAL(5, 2),
    confidence_interval_upper DECIMAL(5, 2),
    model_type VARCHAR(50) CHECK (model_type IN ('Linear', 'Exponential', 'Logistic')),
    r_squared DECIMAL(5, 4),
    projected_treatment_failures INTEGER,
    projected_excess_deaths INTEGER,
    projected_hospital_stay INTEGER,

    date_generated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (organism_id, antibiotic_id, location_id, projection_year, scenario)
);

-- ============================================
-- INDEXES for query performance
-- ============================================
CREATE INDEX idx_surveillance_organism ON surveillance_data(organism_id);
CREATE INDEX idx_surveillance_antibiotic ON surveillance_data(antibiotic_id);
CREATE INDEX idx_surveillance_location ON surveillance_data(location_id);
CREATE INDEX idx_surveillance_year ON surveillance_data(year);
CREATE INDEX idx_projections_year ON projections(projection_year);

-- ============================================
-- VIEWS for common queries
-- ============================================

-- View: Bangladesh vs Global Comparison
CREATE VIEW v_bangladesh_vs_global AS
SELECT 
    o.scientific_name,
    a.name as antibiotic,
    s.year,
    s.specimen_type,
    AVG(CASE WHEN l.country_code = 'BGD' THEN s.resistance_rate_percent END) as bangladesh_rate,
    AVG(CASE WHEN l.level = 'Global' THEN s.resistance_rate_percent END) as global_rate,
    AVG(CASE WHEN l.name = 'South-East Asia' THEN s.resistance_rate_percent END) as seasia_rate
FROM surveillance_data s
JOIN organisms o ON s.organism_id = o.organism_id
JOIN antibiotics a ON s.antibiotic_id = a.antibiotic_id
JOIN locations l ON s.location_id = l.location_id
GROUP BY o.scientific_name, a.name, s.year, s.specimen_type;

-- View: Latest Resistance Rates
CREATE VIEW v_latest_resistance AS
SELECT 
    o.scientific_name,
    a.name as antibiotic,
    l.name as location,
    s.year,
    s.resistance_rate_percent,
    s.sample_size,
    s.data_source
FROM surveillance_data s
JOIN organisms o ON s.organism_id = o.organism_id
JOIN antibiotics a ON s.antibiotic_id = a.antibiotic_id
JOIN locations l ON s.location_id = l.location_id
WHERE s.year = (SELECT MAX(year) FROM surveillance_data);

-- ============================================
-- Insert reference data
-- ============================================

-- Insert key organisms
INSERT INTO organisms (scientific_name, gram_type, pathogen_priority) VALUES
('Escherichia coli', 'Gram-negative', 'Critical'),
('Klebsiella pneumoniae', 'Gram-negative', 'Critical'),
('Staphylococcus aureus',  'Gram-positive', 'High'),
('Pseudomonas aeruginosa',  'Gram-negative', 'Critical');

-- Insert key antibiotics
INSERT INTO antibiotics (name, class, who_aware_category, mechanism_of_action) VALUES
('Cefixime', 'Third-generation cephalosporins', 'Watch', 'Cell wall synthesis inhibition'),
('Azithromycin', 'Macrolides', 'Watch', 'Protein synthesis inhibition'),
('Doxycycline', 'Tetracyclines', 'Access', 'Protein synthesis inhibition'),
('Cefuroxime + beta-lactamase inhibitor', 'Second-generation cephalosporins', 'Watch', 'Cell wall synthesis inhibition'),
('Flucloxacillin', 'Penicillins (beta-lactamase resistant)', 'Access', 'Cell wall synthesis inhibition'),
('Metronidazole', 'Nitroimidazoles', 'Access', 'DNA damage via free radical formation');

-- Insert locations
INSERT INTO locations (name, level, country_code, parent_location_id) VALUES
('Global', 'Global', NULL, NULL),
('South-East Asia', 'Region', NULL, 1),
('Bangladesh', 'Country', 'BGD', 2),
('Dhaka', 'Division', 'BGD', 3),
('Sylhet', 'Division', 'BGD', 3),
('Mymensingh', 'Division', 'BGD', 3);
('Rajshahi', 'Division', 'BGD', 3);
('Rangpur', 'Division', 'BGD', 3);
('Khulna', 'Division', 'BGD', 3);
('Chittagong', 'Division', 'BGD', 3);

-- Confirmation
SELECT 'Database schema created successfully!' as status;