-- Synthetic accounts share the documented local demo password.
SET @demo_hash = 'scrypt:32768:8:1$XkykExv9MtFRch7g$94800f61f8e45f95174367ad08ad483e22a3e93b253364359e631cf380df8cb6657cea197daa5c892552f39abb04e35eb0cb25fd17d51d814e900a6e0ac6d69c';

INSERT INTO user_account (userID, name, email, passwordHash) VALUES
    (1, 'Alex Morgan', 'alex@example.com', @demo_hash),
    (2, 'Jordan Rivera', 'jordan@example.com', @demo_hash),
    (3, 'Taylor Chen', 'taylor@example.com', @demo_hash),
    (4, 'Maya Patel', 'maya@example.com', @demo_hash),
    (5, 'Sam Brooks', 'sam@example.com', @demo_hash),
    (6, 'Priya Shah', 'priya@example.com', @demo_hash),
    (7, 'Noah Davis', 'noah@example.com', @demo_hash),
    (8, 'Emma Kim', 'emma@example.com', @demo_hash),
    (9, 'Avery Nguyen', 'avery@example.com', @demo_hash),
    (10, 'Riley Lee', 'riley@example.com', @demo_hash);

INSERT INTO user_phone (userID, phoneNumber) VALUES
    (1, '434-555-0101'), (1, '434-555-0102'), (2, '434-555-0103');

INSERT INTO category (categoryID, categoryName) VALUES
    (1, 'Electronics'), (2, 'Clothing'), (3, 'Books and supplies'),
    (4, 'Bags and accessories'), (5, 'Other');

INSERT INTO location (locationID, locationName) VALUES
    (1, 'Clemons Library'), (2, 'The Lawn'), (3, 'Rice Hall'),
    (4, 'The Corner'), (5, 'Observatory Hill Dining Hall'),
    (6, 'Engineering courtyard');

INSERT INTO building (locationID, block, floor, roomNumber) VALUES
    (1, 'Main building', '2', 'Reading room'),
    (3, 'Main building', '1', 'Lobby'),
    (5, 'Dining hall', '1', NULL);

INSERT INTO outdoors (locationID, closestLandmark, area) VALUES
    (2, 'Rotunda', 'Central Grounds'), (4, 'University Avenue', 'Sidewalk'),
    (6, 'Rice Hall', 'Engineering Grounds');

INSERT INTO item_report
    (itemID, title, description, reportDate, reportType, status, userID, locationID)
VALUES
    (1, 'Blue water bottle', 'Reusable bottle left near the second-floor printers.', CURRENT_DATE, 'FOUND', 'OPEN', 1, 1),
    (2, 'Black wallet', 'Small folding wallet last seen near the bus stop.', CURRENT_DATE, 'LOST', 'OPEN', 2, 4),
    (3, 'Key ring', 'Set of keys on a lanyard near the steps.', CURRENT_DATE, 'FOUND', 'OPEN', 3, 2),
    (4, 'Gray hoodie', 'Zip-up hoodie left in the lobby.', CURRENT_DATE - INTERVAL 1 DAY, 'FOUND', 'CLAIMED', 4, 3),
    (5, 'Red umbrella', 'Folding umbrella with a curved handle.', CURRENT_DATE - INTERVAL 1 DAY, 'LOST', 'RETURNED', 5, 5),
    (6, 'Calculus textbook', 'Textbook with notes on the inside cover.', CURRENT_DATE - INTERVAL 1 DAY, 'FOUND', 'OPEN', 6, 1),
    (7, 'Tote bag', 'Canvas bag with a bookstore design.', CURRENT_DATE - INTERVAL 2 DAY, 'LOST', 'OPEN', 7, 4),
    (8, 'Wireless headphones', 'Over-ear headphones in a gray case.', CURRENT_DATE - INTERVAL 2 DAY, 'FOUND', 'OPEN', 8, 5),
    (9, 'Blue notebook', 'Spiral notebook for chemistry.', CURRENT_DATE - INTERVAL 2 DAY, 'LOST', 'OPEN', 9, 6),
    (10, 'Phone charger', 'White charging cable with a wall adapter.', CURRENT_DATE - INTERVAL 2 DAY, 'FOUND', 'OPEN', 10, 3),
    (11, 'Reading glasses', 'Brown glasses in a black case.', CURRENT_DATE - INTERVAL 3 DAY, 'FOUND', 'OPEN', 1, 5),
    (12, 'Green scarf', 'Knit scarf last seen on a bench.', CURRENT_DATE - INTERVAL 3 DAY, 'LOST', 'OPEN', 2, 2),
    (13, 'Gym bag', 'Navy bag with a towel inside.', CURRENT_DATE - INTERVAL 3 DAY, 'FOUND', 'OPEN', 3, 5),
    (14, 'Student planner', 'Weekly planner with a yellow cover.', CURRENT_DATE - INTERVAL 3 DAY, 'LOST', 'OPEN', 4, 6),
    (15, 'Black phone', 'Phone in a clear case near the bus stop.', CURRENT_DATE - INTERVAL 4 DAY, 'FOUND', 'OPEN', 5, 4),
    (16, 'Orange baseball cap', 'Cap with a small UVA logo.', CURRENT_DATE - INTERVAL 4 DAY, 'LOST', 'OPEN', 6, 2),
    (17, 'Laptop sleeve', 'Padded gray sleeve beside a library desk.', CURRENT_DATE - INTERVAL 4 DAY, 'FOUND', 'OPEN', 7, 1),
    (18, 'Biology lab manual', 'Manual with a purple binder clip.', CURRENT_DATE - INTERVAL 4 DAY, 'LOST', 'OPEN', 8, 3),
    (19, 'Bike lock', 'Coiled cable lock with a red sleeve.', CURRENT_DATE - INTERVAL 5 DAY, 'FOUND', 'OPEN', 9, 6),
    (20, 'Earbud case', 'White wireless earbud case near the steps.', CURRENT_DATE - INTERVAL 5 DAY, 'LOST', 'OPEN', 10, 2),
    (21, 'Lunch container', 'Clear container with a blue lid.', CURRENT_DATE - INTERVAL 5 DAY, 'FOUND', 'OPEN', 1, 5),
    (22, 'Rain jacket', 'Light blue jacket left on the coat rack.', CURRENT_DATE - INTERVAL 6 DAY, 'FOUND', 'RETURNED', 2, 1),
    (23, 'Paperback novel', 'Novel with a receipt as a bookmark.', CURRENT_DATE - INTERVAL 6 DAY, 'LOST', 'OPEN', 3, 1),
    (24, 'USB drive', 'Silver USB drive from the lobby.', CURRENT_DATE - INTERVAL 6 DAY, 'FOUND', 'OPEN', 4, 3),
    (25, 'Pencil pouch', 'Black pouch with a green zipper.', CURRENT_DATE - INTERVAL 6 DAY, 'LOST', 'OPEN', 5, 6);

INSERT INTO belongsTo (itemID, categoryID) VALUES
    (1, 5), (2, 4), (3, 4), (4, 2), (5, 4), (6, 3), (7, 4),
    (8, 1), (8, 4), (9, 3), (10, 1), (11, 4), (12, 2), (13, 4),
    (14, 3), (15, 1), (16, 2), (17, 1), (17, 4), (18, 3), (19, 5),
    (20, 1), (21, 5), (22, 2), (23, 3), (24, 1), (25, 3), (25, 4);

INSERT INTO images (imageURL, itemID) VALUES
    ('/static/images/blue-water-bottle.jpg', 1);

INSERT INTO claim (message, claimStatus, userID, itemID) VALUES
    ('There is a small dent at the base.', 'PENDING', 2, 1),
    ('My initials are marked on the bottom.', 'PENDING', 3, 1),
    ('My initials are on the inside label.', 'ACCEPTED', 5, 4),
    ('I left a different size in the lobby.', 'REJECTED', 6, 4),
    ('I can identify the repair on the left sleeve.', 'ACCEPTED', 3, 22);
