-- The MySQL image creates this dedicated login. Replace its initial database
-- grant with the permissions used by Flask.
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'hoosfind_app'@'%';

GRANT SELECT ON hoosfind.* TO 'hoosfind_app'@'%';
GRANT INSERT, UPDATE (name) ON hoosfind.user_account TO 'hoosfind_app'@'%';
GRANT INSERT, DELETE ON hoosfind.user_phone TO 'hoosfind_app'@'%';
GRANT INSERT (title, description, reportDate, reportType, userID, locationID),
    UPDATE (title, description, reportDate, reportType, locationID, status), DELETE
    ON hoosfind.item_report TO 'hoosfind_app'@'%';
GRANT INSERT, DELETE ON hoosfind.belongsTo TO 'hoosfind_app'@'%';
GRANT INSERT, DELETE ON hoosfind.images TO 'hoosfind_app'@'%';
GRANT EXECUTE ON PROCEDURE hoosfind.submit_claim TO 'hoosfind_app'@'%';
GRANT EXECUTE ON PROCEDURE hoosfind.decide_claim TO 'hoosfind_app'@'%';

-- Limit how many connections the application account can hold open
ALTER USER 'hoosfind_app'@'%' WITH MAX_USER_CONNECTIONS 20;


-- Controls for developers
CREATE DATABASE IF NOT EXISTS hoosfind_dev CHARACTER SET utf8mb4;

CREATE ROLE IF NOT EXISTS 'hoosfind_dev_role';

GRANT ALL PRIVILEGES ON hoosfind_dev.* TO 'hoosfind_dev_role';

GRANT SELECT ON hoosfind.category    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.location    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.building    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.outdoors    TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.item_report TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.images      TO 'hoosfind_dev_role';
GRANT SELECT ON hoosfind.belongsTo   TO 'hoosfind_dev_role';


CREATE USER IF NOT EXISTS 'dev_yicong'@'localhost'
    IDENTIFIED BY 'yicong_password_placeholder'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1
    PASSWORD EXPIRE INTERVAL 90 DAY;
CREATE USER IF NOT EXISTS 'dev_shivam'@'localhost'
    IDENTIFIED BY 'shivam_password_placeholder'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1
    PASSWORD EXPIRE INTERVAL 90 DAY;
CREATE USER IF NOT EXISTS 'dev_jarret'@'localhost'
    IDENTIFIED BY 'jarret_password_placeholder'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1
    PASSWORD EXPIRE INTERVAL 90 DAY;
CREATE USER IF NOT EXISTS 'dev_griffin'@'localhost'
    IDENTIFIED BY 'griffin_password_placeholder'
    FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1
    PASSWORD EXPIRE INTERVAL 90 DAY;

GRANT 'hoosfind_dev_role' TO
    'dev_yicong'@'localhost',
    'dev_shivam'@'localhost',
    'dev_jarret'@'localhost',
    'dev_griffin'@'localhost';

SET DEFAULT ROLE 'hoosfind_dev_role' TO
    'dev_yicong'@'localhost',
    'dev_shivam'@'localhost',
    'dev_jarret'@'localhost',
    'dev_griffin'@'localhost';