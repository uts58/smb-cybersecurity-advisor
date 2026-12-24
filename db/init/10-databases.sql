-- Creates the app and Keycloak databases, each with its own login role.
--
-- The PostgreSQL image runs this as the superuser, on an empty volume only.
-- It is safe to run again by hand on an existing volume (see "Database and API"
-- in README.md). Running it again also sets the passwords to the current values.
--
-- Names and passwords come from the APP_DB_* and KEYCLOAK_DB_* settings. A database
-- on another server (its host is not "postgres") is skipped.

\set ON_ERROR_STOP on
-- PostgreSQL logs the text of a statement that fails. Ours can hold a password.
SET log_min_error_statement = panic;

\getenv app_host APP_DB_HOST
\getenv app_user APP_DB_USER
\getenv app_name APP_DB_NAME
\getenv app_password APP_DB_PASSWORD
\getenv keycloak_host KEYCLOAK_DB_HOST
\getenv keycloak_user KEYCLOAK_DB_USER
\getenv keycloak_name KEYCLOAK_DB_NAME
\getenv keycloak_password KEYCLOAK_DB_PASSWORD

CREATE TEMP TABLE wanted AS
SELECT service, db_user, db_name, password
FROM (VALUES
  ('app', :'app_host', :'app_user', :'app_name', :'app_password'),
  ('keycloak', :'keycloak_host', :'keycloak_user', :'keycloak_name', :'keycloak_password')
) AS settings (service, host, db_user, db_name, password)
WHERE host = 'postgres';

DO $$ BEGIN
  IF EXISTS (SELECT FROM wanted WHERE password = '') THEN
    RAISE EXCEPTION 'APP_DB_PASSWORD and KEYCLOAK_DB_PASSWORD must both be set';
  END IF;
  IF (SELECT count(*) > least(count(DISTINCT db_user), count(DISTINCT db_name)) FROM wanted) THEN
    RAISE EXCEPTION 'The app and Keycloak need different database names and different users';
  END IF;
  IF EXISTS (SELECT FROM wanted WHERE db_user = 'postgres' OR db_name IN ('postgres', 'template0', 'template1')) THEN
    RAISE EXCEPTION 'The app and Keycloak cannot use the administrator or its databases';
  END IF;
END $$;

SELECT format('CREATE ROLE %I', db_user)
FROM wanted
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = db_user) \gexec

SELECT format(
  'ALTER ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',
  db_user, password)
FROM wanted \gexec

SELECT format('CREATE DATABASE %I', db_name)
FROM wanted
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = db_name) \gexec

-- By default every role may connect to every database. The superuser keeps
-- ownership, so neither service role can grant that access back.
REVOKE ALL ON DATABASE postgres, template1 FROM PUBLIC;
SELECT format('REVOKE ALL ON DATABASE %I FROM PUBLIC', db_name) FROM wanted \gexec
SELECT format('GRANT CONNECT, CREATE, TEMPORARY ON DATABASE %I TO %I', db_name, db_user)
FROM wanted \gexec

-- \connect would read a name containing "=" as a connection string, so give it one.
SELECT
  :'app_host' = 'postgres' AS app_here,
  :'keycloak_host' = 'postgres' AS keycloak_here,
  'dbname=''' || regexp_replace(:'app_name', '([\\''])', '\\\1', 'g') || '''' AS app_connection,
  'dbname=''' || regexp_replace(:'keycloak_name', '([\\''])', '\\\1', 'g') || '''' AS keycloak_connection
\gset

\if :app_here
  \connect -reuse-previous=on :app_connection
  GRANT USAGE, CREATE ON SCHEMA public TO :"app_user";
  -- Only a superuser may create this extension, so a migration cannot do it.
  CREATE EXTENSION IF NOT EXISTS vector;
\endif

\if :keycloak_here
  \connect -reuse-previous=on :keycloak_connection
  GRANT USAGE, CREATE ON SCHEMA public TO :"keycloak_user";
\endif
