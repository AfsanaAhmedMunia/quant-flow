-- Quant-Flow Database Initialization Script
-- Phase 6 - EPIC 6.2: Production Infrastructure
--
-- This script initializes the PostgreSQL database for Quant-Flow.
-- It creates necessary extensions and sets up initial configuration.

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search optimization

-- Create indexes on commonly queried fields (if tables exist from GIBD)
-- These are idempotent operations

-- Performance settings for analytics workload
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '768MB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;
ALTER SYSTEM SET work_mem = '16MB';
ALTER SYSTEM SET min_wal_size = '100MB';
ALTER SYSTEM SET max_wal_size = '1GB';

-- Log slow queries (> 1 second)
ALTER SYSTEM SET log_min_duration_statement = 1000;

-- Connection settings
ALTER SYSTEM SET max_connections = 100;

-- Notify that initialization is complete
DO $$
BEGIN
    RAISE NOTICE 'Quant-Flow database initialization complete';
END $$;
