-- Financial Data ETL Pipeline Database Schema
-- PostgreSQL

-- Create database (run this separately if needed)
-- CREATE DATABASE financial_db;

-- Table: daily_trades
-- Stores stock trading data
CREATE TABLE IF NOT EXISTS daily_trades (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    trade_date DATE NOT NULL,
    open_price NUMERIC(12, 4),
    high_price NUMERIC(12, 4),
    low_price NUMERIC(12, 4),
    close_price NUMERIC(12, 4) NOT NULL,
    volume BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Constraints
    CHECK (open_price > 0),
    CHECK (high_price > 0),
    CHECK (low_price > 0),
    CHECK (close_price > 0),
    CHECK (volume >= 0),
    CHECK (high_price >= low_price),
    
    -- Unique constraint: one record per ticker per day
    UNIQUE(ticker, trade_date)
);

-- Index for common queries
CREATE INDEX IF NOT EXISTS idx_daily_trades_ticker ON daily_trades(ticker);
CREATE INDEX IF NOT EXISTS idx_daily_trades_date ON daily_trades(trade_date);
CREATE INDEX IF NOT EXISTS idx_daily_trades_ticker_date ON daily_trades(ticker, trade_date);

-- Table: pipeline_logs
-- Tracks ETL pipeline execution
CREATE TABLE IF NOT EXISTS pipeline_logs (
    id SERIAL PRIMARY KEY,
    run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    stage VARCHAR(100),
    status VARCHAR(20) CHECK (status IN ('success', 'failed', 'running')),
    records_processed INT,
    records_failed INT,
    duration_seconds FLOAT,
    error_message TEXT,
    
    -- Index for queries
    CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_pipeline_logs_timestamp ON pipeline_logs(run_timestamp);
CREATE INDEX IF NOT EXISTS idx_pipeline_logs_status ON pipeline_logs(status);

-- View: trading_summary
-- Aggregated view of trading data
CREATE OR REPLACE VIEW trading_summary AS
SELECT 
    ticker,
    trade_date,
    open_price,
    close_price,
    high_price,
    low_price,
    volume,
    ROUND((close_price - open_price) / open_price * 100, 2) as daily_change_pct,
    ROUND((high_price - low_price) / low_price * 100, 2) as range_pct,
    ROUND(close_price * volume, 2) as total_value
FROM daily_trades
ORDER BY trade_date DESC, ticker;

-- View: ticker_statistics
-- Summary statistics per ticker
CREATE OR REPLACE VIEW ticker_statistics AS
SELECT 
    ticker,
    COUNT(*) as trading_days,
    MIN(trade_date) as first_trade_date,
    MAX(trade_date) as last_trade_date,
    ROUND(AVG(close_price)::NUMERIC, 2) as avg_close_price,
    ROUND(MIN(close_price)::NUMERIC, 2) as min_close_price,
    ROUND(MAX(close_price)::NUMERIC, 2) as max_close_price,
    ROUND(SUM(volume)::NUMERIC, 0) as total_volume,
    ROUND(AVG(volume)::NUMERIC, 0) as avg_volume
FROM daily_trades
GROUP BY ticker
ORDER BY ticker;

-- Sample queries for verification

-- Query 1: Check all data loaded
-- SELECT COUNT(*) as total_records FROM daily_trades;

-- Query 2: Check by ticker
-- SELECT ticker, COUNT(*) as records FROM daily_trades GROUP BY ticker ORDER BY ticker;

-- Query 3: Get recent prices
-- SELECT ticker, trade_date, open_price, close_price, volume 
-- FROM daily_trades 
-- WHERE trade_date >= CURRENT_DATE - INTERVAL '7 days'
-- ORDER BY trade_date DESC, ticker;

-- Query 4: Check for gaps (missing dates)
-- SELECT 
--     ticker, 
--     trade_date,
--     LEAD(trade_date) OVER (PARTITION BY ticker ORDER BY trade_date) - trade_date as gap_days
-- FROM daily_trades
-- WHERE gap_days > 1;

-- Query 5: Pipeline execution history
-- SELECT stage, status, records_processed, records_failed, duration_seconds, run_timestamp
-- FROM pipeline_logs
-- ORDER BY run_timestamp DESC
-- LIMIT 10;
