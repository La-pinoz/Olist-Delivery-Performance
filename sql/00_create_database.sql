-- 00_create_database.sql: create the project database if it is missing, then connect.
SELECT 'CREATE DATABASE olist_delivery ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'olist_delivery')
\gexec
\connect olist_delivery
