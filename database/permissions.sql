CREATE DATABASE IF NOT EXISTS hoosfind
    CHARACTER SET utf8mb4;
CREATE DATABASE IF NOT EXISTS hoosfind_dev
    CHARACTER SET utf8mb4;

CREATE USER IF NOT EXISTS 'hoosfind_admin'@'localhost'
    IDENTIFIED BY 'CHANGE_ME_admin'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1;

GRANT ALL PRIVILEGES ON hoosfind.*     TO 'hoosfind_admin'@'localhost';
GRANT ALL PRIVILEGES ON hoosfind_dev.* TO 'hoosfind_admin'@'localhost';

-- STAGE 2
DROP USER IF EXISTS ''@'localhost';

CREATE ROLE IF NOT EXISTS 'hoosfind_app_role';
CREATE ROLE IF NOT EXISTS 'hoosfind_dev_role';

GRANT SELECT, INSERT ON hoosfind.user_account TO 'hoosfind_app_role';
GRANT UPDATE (name) ON hoosfind.user_account TO 'hoosfind_app_role';
GRANT SELECT, INSERT, DELETE ON hoosfind.user_phone TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.category TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.location TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.building TO 'hoosfind_app_role';
GRANT SELECT ON hoosfind.outdoors TO 'hoosfind_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON hoosfind.item_report TO 'hoosfind_app_role';
GRANT SELECT, INSERT, DELETE         ON hoosfind.images      TO 'hoosfind_app_role';
GRANT SELECT, INSERT, DELETE         ON hoosfind.belongsTo   TO 'hoosfind_app_role';
GRANT SELECT, INSERT, UPDATE, DELETE ON hoosfind.claim TO 'hoosfind_app_role';
GRANT EXECUTE ON PROCEDURE hoosfind.decide_claim TO 'hoosfind_app_role';

GRANT ALL PRIVILEGES ON hoosfind_dev.* TO 'hoosfind_dev_role';

GRANT SELECT ON hoosfind.category    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.location    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.building    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.outdoors    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.item_report TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.images      TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.belongsTo   TO 'hoosfind_dev_role';


CREATE USER IF NOT EXISTS 'hoosfind_app'@'localhost'
    IDENTIFIED BY 'CHANGE_ME_app'
    WITH MAX_USER_CONNECTIONS 20
    PASSWORD EXPIRE NEVER;

CREATE USER IF NOT EXISTS 'dev_alice'@'localhost'
    IDENTIFIED BY 'CHANGE_ME_dev'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1
    PASSWORD EXPIRE INTERVAL 90 DAY;

GRANT 'hoosfind_app_role' TO 'hoosfind_app'@'localhost';
GRANT 'hoosfind_dev_role' TO 'dev_alice'@'localhost';

SET DEFAULT ROLE 'hoosfind_app_role' TO 'hoosfind_app'@'localhost';
SET DEFAULT ROLE 'hoosfind_dev_role' TO 'dev_alice'@'localhost';

-- REVOKE examples
GRANT  SELECT ON hoosfind.claim TO 'hoosfind_dev_role';

REVOKE SELECT ON hoosfind.claim FROM 'hoosfind_dev_role';

REVOKE 'hoosfind_dev_role' FROM 'dev_alice'@'localhost';
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'dev_alice'@'localhost';
ALTER USER 'dev_alice'@'localhost' ACCOUNT LOCK;

SHOW GRANTS FOR 'hoosfind_app'@'localhost' USING 'hoosfind_app_role';
SHOW GRANTS FOR 'hoosfind_dev_role';

