-- Fact: Weekly Progress

CREATE TABLE IF NOT EXISTS epc_dw.fact_progress (
    progress_id             SERIAL PRIMARY KEY,
    project_id              INT         NOT NULL,
    discipline_id           INT         NOT NULL,
    date_id                 INT         NOT NULL,
    report_week             INT         NOT NULL,
    report_year             INT         NOT NULL,
    weight_factor           DECIMAL(5,4) DEFAULT 0,
    plan                    DECIMAL(8,4) DEFAULT 0,
    recovery                DECIMAL(8,4) DEFAULT 0,
    actual                  DECIMAL(8,4) DEFAULT 0,
    variance                DECIMAL(8,4) DEFAULT 0,
    cumulative_plan         DECIMAL(8,4) DEFAULT 0,
    cumulative_recovery     DECIMAL(8,4) DEFAULT 0,
    cumulative_actual       DECIMAL(8,4) DEFAULT 0,
    cumulative_variance     DECIMAL(8,4) DEFAULT 0,
    spi                     DECIMAL(8,4) DEFAULT 0,
    traffic_light           VARCHAR(10),
    status                  VARCHAR(20),
    created_at              TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
    updated_at              TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Keys
    CONSTRAINT fk_project
        FOREIGN KEY (project_id)
        REFERENCES epc_dw.dim_project (project_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_discipline
        FOREIGN KEY (discipline_id)
        REFERENCES epc_dw.dim_discipline (discipline_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_date
        FOREIGN KEY (date_id)
        REFERENCES epc_dw.dim_calendar (date_id)
        ON DELETE CASCADE,

    -- Unique constraint: one progress record per project/discipline/week
    CONSTRAINT uq_progress UNIQUE (project_id, discipline_id, report_week, report_year)
);

COMMENT ON TABLE epc_dw.fact_progress IS 'Fact table for weekly project progress';
COMMENT ON COLUMN epc_dw.fact_progress.weight_factor IS 'Discipline weight factor (0-1)';
COMMENT ON COLUMN epc_dw.fact_progress.traffic_light IS 'Traffic light: Green, Yellow, Red';
COMMENT ON COLUMN epc_dw.fact_progress.status IS 'Schedule status: Ahead, On Track, Delay';

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_fact_progress_project ON epc_dw.fact_progress (project_id);
CREATE INDEX IF NOT EXISTS idx_fact_progress_discipline ON epc_dw.fact_progress (discipline_id);
CREATE INDEX IF NOT EXISTS idx_fact_progress_date ON epc_dw.fact_progress (date_id);
CREATE INDEX IF NOT EXISTS idx_fact_progress_week ON epc_dw.fact_progress (report_week, report_year);
CREATE INDEX IF NOT EXISTS idx_fact_progress_spi ON epc_dw.fact_progress (spi);
CREATE INDEX IF NOT EXISTS idx_fact_progress_traffic ON epc_dw.fact_progress (traffic_light);
