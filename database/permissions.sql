-- =====================================================================
-- HoosFind database-level security (MySQL 8.4 / InnoDB)
--
-- Applies to DATABASE_MODE=mysql only. The SQLite demo database has no
-- users, GRANT or REVOKE; it is protected by file permissions instead.
--
-- Run as a privileged account (root) in TWO stages:
--   Stage 1  before `flask --app app init-db`
--   Stage 2  after  init-db / seed-db (grants on tables and on the
--            decide_claim procedure fail if those objects do not exist yet)
--
-- Replace every CHANGE_ME_* password. Never commit real passwords;
-- they belong in .env (DATABASE_URL), which is not tracked.
-- =====================================================================


-- =====================================================================
-- STAGE 1: databases and the schema owner
-- =====================================================================

CREATE DATABASE IF NOT EXISTS hoosfind
    CHARACTER SET utf8mb4;                 -- production data
CREATE DATABASE IF NOT EXISTS hoosfind_dev
    CHARACTER SET utf8mb4;                 -- developer sandbox (synthetic data)

-- Schema owner / DBA for HoosFind. Used ONLY to run init-db, seed-db and
-- migrations. The running web app never connects as this account.
CREATE USER IF NOT EXISTS 'hoosfind_admin'@'localhost'
    IDENTIFIED BY 'CHANGE_ME_admin'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1;

GRANT ALL PRIVILEGES ON hoosfind.*     TO 'hoosfind_admin'@'localhost';
GRANT ALL PRIVILEGES ON hoosfind_dev.* TO 'hoosfind_admin'@'localhost';

-- Now run (with DATABASE_URL pointing at hoosfind_admin):
--   flask --app app init-db
--   flask --app app seed-db


-- =====================================================================
-- STAGE 2: roles, users, grants
-- =====================================================================

-- Remove anonymous accounts. (MySQL has no PUBLIC pseudo-role, so "deny
-- by default" means: no anonymous users and no grants except below.)
DROP USER IF EXISTS ''@'localhost';

-- ---- Roles ----------------------------------------------------------
CREATE ROLE IF NOT EXISTS 'hoosfind_app_role';   -- the Flask application
CREATE ROLE IF NOT EXISTS 'hoosfind_dev_role';   -- developers

-- ---- Application role (acts on behalf of end users) -----------------
-- End users never get database logins; they sign in to the app and are
-- checked against user_account. Their rights are the app account's rights.

-- Accounts: register, log in, edit profile. No DELETE.
GRANT SELECT, INSERT ON hoosfind.user_account TO 'hoosfind_app_role';
-- Profile edits change the name only (email is fixed, no password change
-- in this version), so the column-level grant covers just that column.
GRANT UPDATE (name) ON hoosfind.user_account TO 'hoosfind_app_role';
GRANT SELECT, INSERT, DELETE ON hoosfind.user_phone TO 'hoosfind_app_role';

-- Reference data: read-only for the app. (Add INSERT on location /
-- building / outdoors only if the report form creates new locations.)
GRANT SELECT ON hoosfind.category TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.location TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.building TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.outdoors TO 'hoosfind_app_role';

-- Lost/found reports and their photos and categories.
GRANT SELECT, INSERT, UPDATE, DELETE ON hoosfind.item_report TO 'hoosfind_app_role';
GRANT SELECT, INSERT, DELETE         ON hoosfind.images      TO 'hoosfind_app_role';
GRANT SELECT, INSERT, DELETE         ON hoosfind.belongsTo   TO 'hoosfind_app_role';

-- Claims: create, read, and withdraw (DELETE). The app only allows
-- withdrawing PENDING claims; that rule lives in the app, not the database.
-- UPDATE is table-level because decide_claim uses SELECT ... FOR UPDATE,
-- and MySQL requires an UPDATE-type privilege for locking reads.
GRANT SELECT, INSERT, UPDATE, DELETE ON hoosfind.claim TO 'hoosfind_app_role';

-- Accept/reject goes through the stored procedure. It is SQL SECURITY
-- INVOKER, so the caller also needs the table privileges above.
GRANT EXECUTE ON PROCEDURE hoosfind.decide_claim TO 'hoosfind_app_role';

-- Deliberately NOT granted to the app: CREATE, ALTER, DROP, INDEX,
-- REFERENCES, CREATE ROUTINE, FILE, SUPER, GRANT OPTION.

-- ---- Developer role -------------------------------------------------
-- Full control only in the sandbox database.
GRANT ALL PRIVILEGES ON hoosfind_dev.* TO 'hoosfind_dev_role';

-- Read-only on non-sensitive production tables, for debugging.
GRANT SELECT ON hoosfind.category    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.location    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.building    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.outdoors    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.item_report TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.images      TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.belongsTo   TO 'hoosfind_dev_role';
-- No access to user_account (emails, password hashes), user_phone, or
-- claim (messages contain proof-of-ownership details).

-- ---- Login accounts -------------------------------------------------
-- Service account for the web app. No lockout policy: failed-login
-- lockout on a service account would let an attacker take the app down.
CREATE USER IF NOT EXISTS 'hoosfind_app'@'localhost'
    IDENTIFIED BY 'CHANGE_ME_app'
    WITH MAX_USER_CONNECTIONS 20
    PASSWORD EXPIRE NEVER;

-- Example developer account.
CREATE USER IF NOT EXISTS 'dev_alice'@'localhost'
    IDENTIFIED BY 'CHANGE_ME_dev'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1
    PASSWORD EXPIRE INTERVAL 90 DAY;

GRANT 'hoosfind_app_role' TO 'hoosfind_app'@'localhost';
GRANT 'hoosfind_dev_role' TO 'dev_alice'@'localhost';

-- Roles are inactive at login unless made default.
SET DEFAULT ROLE 'hoosfind_app_role' TO 'hoosfind_app'@'localhost';
SET DEFAULT ROLE 'hoosfind_dev_role' TO 'dev_alice'@'localhost';

-- If the server is remote (e.g. cloud MySQL), require TLS. This matches
-- the ssl_ca option that app/db.py reads from DATABASE_URL.
-- ALTER USER 'hoosfind_app'@'%' REQUIRE SSL;


-- =====================================================================
-- REVOKE examples
-- =====================================================================

-- 1) Time-boxed debugging access to claims, then taken away again.
GRANT  SELECT ON hoosfind.claim TO 'hoosfind_dev_role';
-- ... debugging finished ...
REVOKE SELECT ON hoosfind.claim FROM 'hoosfind_dev_role';

-- 2) A developer leaves the project.
REVOKE 'hoosfind_dev_role' FROM 'dev_alice'@'localhost';
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'dev_alice'@'localhost';
ALTER USER 'dev_alice'@'localhost' ACCOUNT LOCK;
-- DROP USER 'dev_alice'@'localhost';


-- =====================================================================
-- VERIFY
-- =====================================================================
SHOW GRANTS FOR 'hoosfind_app'@'localhost' USING 'hoosfind_app_role';
SHOW GRANTS FOR 'hoosfind_dev_role';

-- Negative tests, connected as hoosfind_app (each should fail with
-- ERROR 1142 "command denied"):
--   DROP TABLE claim;
--   DELETE FROM user_account;
--   SELECT * FROM mysql.user;
-- Positive test: CALL decide_claim('REJECTED', 1, 1); should succeed.