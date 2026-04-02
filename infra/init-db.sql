-- Initial database setup for local-first system
-- This script runs automatically when postgres container starts

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create database-level settings
ALTER DATABASE local_first_db SET timezone = 'UTC';

-- Log statement
SELECT 'Database initialization complete' as status;
