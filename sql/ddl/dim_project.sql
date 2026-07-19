-- Dimension: Project

CREATE TABLE IF NOT EXISTS epc_dw.dim_project (
    project_id      SERIAL PRIMARY KEY,
    project_name    VARCHAR(255) NOT NULL,
    project_code    VARCHAR(50)  NOT NULL UNIQUE,
    contractor      VARCHAR(255),
    owner           VARCHAR(255),
    location        VARCHAR(255),
    start_date      DATE,
    end_date        DATE,
    status          VARCHAR(50)  DEFAULT 'Active',
    created_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE epc_dw.dim_project IS 'Project dimension table';
COMMENT ON COLUMN epc_dw.dim_project.project_code IS 'Unique project code/identifier';
