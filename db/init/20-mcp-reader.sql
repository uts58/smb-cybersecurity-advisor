-- Creates the MCP server's login: it may connect to the app database, and nothing else.
-- It can read the NIST passages because that table is open to every login. PostgreSQL
-- keeps all other tables, including ones added later, closed to it.
--
-- Runs after 10-databases.sql on an empty volume. It is safe to run again by hand on an
-- existing one (see "The MCP server's login" in README.md).

\set ON_ERROR_STOP on
-- PostgreSQL logs the text of a statement that fails. Ours can hold a password.
SET log_min_error_statement = panic;

\getenv app_host APP_DB_HOST
\getenv app_name APP_DB_NAME
\getenv app_user APP_DB_USER
\getenv keycloak_user KEYCLOAK_DB_USER
\getenv mcp_user MCP_DB_USER
\getenv mcp_password MCP_DB_PASSWORD

SELECT
  :'app_host' = 'postgres' AS app_here,
  :'mcp_user' IN ('postgres', :'app_user', :'keycloak_user') AS taken
\gset

\if :app_here
  \if :taken
    DO $$ BEGIN RAISE EXCEPTION 'MCP_DB_USER must differ from the other database users'; END $$;
  \endif

  SELECT format('CREATE ROLE %I', :'mcp_user')
  WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'mcp_user') \gexec
  SELECT format(
    'ALTER ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',
    :'mcp_user', :'mcp_password') \gexec
  GRANT CONNECT ON DATABASE :"app_name" TO :"mcp_user";
\endif
