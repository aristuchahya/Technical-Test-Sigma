-- Create EPC Data Warehouse Schema

CREATE SCHEMA IF NOT EXISTS epc_dw;

COMMENT ON SCHEMA epc_dw IS 'EPC Project Weekly Progress Data Warehouse';

SET search_path TO epc_dw;
