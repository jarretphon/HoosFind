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
