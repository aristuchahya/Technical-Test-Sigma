-- Dimension: Discipline

CREATE TABLE IF NOT EXISTS epc_dw.dim_discipline (
    discipline_id   SERIAL PRIMARY KEY,
    discipline_name VARCHAR(100) NOT NULL UNIQUE,
    discipline_code VARCHAR(20)  NOT NULL UNIQUE,
    category        VARCHAR(50),
    sort_order      INT          DEFAULT 0
);

COMMENT ON TABLE epc_dw.dim_discipline IS 'Discipline dimension table';

-- Seed default disciplines
INSERT INTO epc_dw.dim_discipline (discipline_name, discipline_code, category, sort_order) VALUES
    ('Engineering',    'ENG',  'Technical', 1),
    ('Procurement',    'PROC', 'Technical', 2),
    ('Construction',   'CONST','Technical', 3),
    ('Commissioning',  'COMM', 'Technical', 4),
    ('Overall',        'OVER', 'Summary',   5)
ON CONFLICT (discipline_code) DO NOTHING;
