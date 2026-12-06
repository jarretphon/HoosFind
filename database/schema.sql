CREATE TABLE user_account (
    userID INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    passwordHash VARCHAR(255) NOT NULL,
    accountCreationDate DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE user_phone (
    userID INT UNSIGNED NOT NULL,
    phoneNumber VARCHAR(25) NOT NULL,
    PRIMARY KEY (userID, phoneNumber),
    FOREIGN KEY (userID) REFERENCES user_account(userID) ON DELETE CASCADE
);

CREATE TABLE category (
    categoryID INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    categoryName VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE location (
    locationID INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    locationName VARCHAR(150) NOT NULL
);

CREATE TABLE building (
    locationID INT UNSIGNED PRIMARY KEY,
    block VARCHAR(80) NOT NULL,
    floor VARCHAR(30),
    roomNumber VARCHAR(30),
    FOREIGN KEY (locationID) REFERENCES location(locationID) ON DELETE CASCADE
);

CREATE TABLE outdoors (
    locationID INT UNSIGNED PRIMARY KEY,
    closestLandmark VARCHAR(150),
    area VARCHAR(150) NOT NULL,
    FOREIGN KEY (locationID) REFERENCES location(locationID) ON DELETE CASCADE
);

CREATE TABLE item_report (
    itemID INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    reportDate DATE NOT NULL,
    reportType ENUM('LOST', 'FOUND') NOT NULL,
    status ENUM('OPEN', 'CLAIMED', 'RETURNED') NOT NULL DEFAULT 'OPEN',
    userID INT UNSIGNED NOT NULL,
    locationID INT UNSIGNED NOT NULL,
    CONSTRAINT chk_item_title CHECK (CHAR_LENGTH(TRIM(title)) > 0),
    FOREIGN KEY (userID) REFERENCES user_account(userID) ON DELETE RESTRICT,
    FOREIGN KEY (locationID) REFERENCES location(locationID) ON DELETE RESTRICT
);

CREATE TABLE images (
    imageID INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    imageURL VARCHAR(2048) NOT NULL,
    uploadedAt DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    itemID INT UNSIGNED NOT NULL,
    FOREIGN KEY (itemID) REFERENCES item_report(itemID) ON DELETE CASCADE
);

CREATE TABLE belongsTo (
    itemID INT UNSIGNED NOT NULL,
    categoryID INT UNSIGNED NOT NULL,
    PRIMARY KEY (itemID, categoryID),
    FOREIGN KEY (itemID) REFERENCES item_report(itemID) ON DELETE CASCADE,
    FOREIGN KEY (categoryID) REFERENCES category(categoryID) ON DELETE RESTRICT
);

CREATE TABLE claim (
    claimID INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    message VARCHAR(1000) NOT NULL,
    claimDate DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    claimStatus ENUM('PENDING', 'ACCEPTED', 'REJECTED') NOT NULL DEFAULT 'PENDING',
    userID INT UNSIGNED NOT NULL,
    itemID INT UNSIGNED NOT NULL,
    acceptedItemID INT UNSIGNED GENERATED ALWAYS AS
        (CASE WHEN claimStatus = 'ACCEPTED' THEN itemID END) VIRTUAL,
    CONSTRAINT uq_one_accepted_claim UNIQUE (acceptedItemID),
    INDEX idx_claim_item_status (itemID, claimStatus),
    FOREIGN KEY (userID) REFERENCES user_account(userID) ON DELETE RESTRICT,
    FOREIGN KEY (itemID) REFERENCES item_report(itemID) ON DELETE CASCADE
);

DELIMITER $$

-- All claim writers lock the parent report first, so submissions, decisions
-- and status changes for the same report run in a consistent order.
CREATE PROCEDURE submit_claim(
    IN p_item INT UNSIGNED,
    IN p_user INT UNSIGNED,
    IN p_message VARCHAR(1000)
)
BEGIN
    DECLARE v_creator INT UNSIGNED;
    DECLARE v_type VARCHAR(5);
    DECLARE v_status VARCHAR(8);
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    SELECT userID, reportType, status INTO v_creator, v_type, v_status
    FROM item_report WHERE itemID = p_item FOR UPDATE;

    IF v_creator IS NULL OR v_type <> 'FOUND' OR v_status <> 'OPEN' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only open found reports can receive claims.';
    END IF;
    IF v_creator = p_user THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'You cannot claim your own report.';
    END IF;
    IF p_message IS NULL OR CHAR_LENGTH(TRIM(p_message)) = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Provide an identifying detail.';
    END IF;

    INSERT INTO claim (message, userID, itemID) VALUES (p_message, p_user, p_item);
    COMMIT;
END$$

CREATE PROCEDURE decide_claim(
    IN p_status VARCHAR(10),
    IN p_claim INT UNSIGNED,
    IN p_creator INT UNSIGNED
)
BEGIN
    DECLARE v_item INT UNSIGNED;
    DECLARE v_creator INT UNSIGNED;
    DECLARE v_type VARCHAR(5);
    DECLARE v_status VARCHAR(8);
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;
    SELECT itemID INTO v_item FROM claim WHERE claimID = p_claim;
    SELECT userID, reportType, status INTO v_creator, v_type, v_status
    FROM item_report WHERE itemID = v_item FOR UPDATE;

    IF p_creator IS NULL OR v_creator IS NULL OR v_creator <> p_creator OR v_type <> 'FOUND' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only the report creator can review its claims.';
    END IF;
    IF v_status <> 'OPEN' OR p_status IS NULL OR p_status NOT IN ('ACCEPTED', 'REJECTED') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This report is closed to claim decisions.';
    END IF;

    UPDATE claim SET claimStatus = p_status
    WHERE claimID = p_claim AND itemID = v_item AND claimStatus = 'PENDING';
    IF ROW_COUNT() <> 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This claim has already been decided.';
    END IF;

    IF p_status = 'ACCEPTED' THEN
        UPDATE item_report SET status = 'CLAIMED' WHERE itemID = v_item;
        UPDATE claim SET claimStatus = 'REJECTED'
        WHERE itemID = v_item AND claimStatus = 'PENDING';
    END IF;
    COMMIT;
END$$

DELIMITER ;
