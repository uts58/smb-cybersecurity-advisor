-- Creates the app and Keycloak databases, each with its own login role.
--
-- The PostgreSQL image runs this as the superuser, on an empty volume only.
-- It is safe to run again by hand on an existing volume (see "Database and API"
-- in README.md). Running it again also sets the passwords to the current values.

\set ON_ERROR_STOP on

\set app_password ''
\set keycloak_password ''
\getenv app_password APP_DB_PASSWORD
\getenv keycloak_password KEYCLOAK_DB_PASSWORD

SELECT coalesce(:'app_password', '') = '' OR coalesce(:'keycloak_password', '') = '' AS password_missing \gset
\if :password_missing
  DO $$ BEGIN RAISE EXCEPTION 'APP_DB_PASSWORD and KEYCLOAK_DB_PASSWORD must both be set'; END $$;
\endif

SELECT format('CREATE ROLE %I', name)
FROM (VALUES ('app'), ('keycloak')) AS wanted (name)
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = name) \gexec

ALTER ROLE app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';
ALTER ROLE keycloak LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'keycloak_password';

SELECT format('CREATE DATABASE %I', name)
FROM (VALUES ('app'), ('keycloak')) AS wanted (name)
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = name) \gexec

-- By default every role may connect to every database. The superuser keeps
-- ownership, so neither service role can grant that access back.
REVOKE ALL ON DATABASE app, keycloak, postgres, template1 FROM PUBLIC;
GRANT CONNECT, CREATE, TEMPORARY ON DATABASE app TO app;
GRANT CONNECT, CREATE, TEMPORARY ON DATABASE keycloak TO keycloak;

\connect app
GRANT USAGE, CREATE ON SCHEMA public TO app;
-- Only a superuser may create this extension, so a migration cannot do it.
CREATE EXTENSION IF NOT EXISTS vector;

\connect keycloak
GRANT USAGE, CREATE ON SCHEMA public TO keycloak;
