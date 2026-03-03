-- 数据库 Schema for Citation Analysis

CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    original_query TEXT NOT NULL,
    variant_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS variants (
    variant_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    variant_query TEXT NOT NULL,
    variant_index INTEGER NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(run_id)
);

CREATE TABLE IF NOT EXISTS results (
    result_id TEXT PRIMARY KEY,
    variant_id TEXT NOT NULL,
    model_name TEXT NOT NULL,
    answer TEXT,
    status TEXT DEFAULT 'success',
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (variant_id) REFERENCES variants(variant_id)
);

CREATE TABLE IF NOT EXISTS citations (
    citation_id TEXT PRIMARY KEY,
    result_id TEXT NOT NULL,
    url TEXT NOT NULL,
    domain TEXT,
    position INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (result_id) REFERENCES results(result_id)
);

-- 索引优化查询
CREATE INDEX IF NOT EXISTS idx_variants_run ON variants(run_id);
CREATE INDEX IF NOT EXISTS idx_results_variant ON results(variant_id);
CREATE INDEX IF NOT EXISTS idx_results_model ON results(model_name);
CREATE INDEX IF NOT EXISTS idx_citations_result ON citations(result_id);
CREATE INDEX IF NOT EXISTS idx_citations_domain ON citations(domain);
