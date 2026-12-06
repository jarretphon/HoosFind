"""Deterministic synthetic accounts and report scenarios for both database modes."""

from datetime import date, timedelta

import click
from werkzeug.security import generate_password_hash

from .db import one, run, transaction

PASSWORD = "HoosFind2026!"
NAMES = [
    "Alex Morgan",
    "Maya Patel",
    "Jordan Lee",
    "Priya Shah",
    "Daniel Kim",
    "Emma Brooks",
    "Noah Davis",
    "Sam Taylor",
    "Riley Chen",
    "Casey Jones",
]
TITLES = [
    "Black laptop",
    "Blue backpack",
    "Silver water bottle",
    "Key ring",
    "Gray hoodie",
    "Calculus textbook",
    "Black wallet",
    "Wireless headphones",
    "Red umbrella",
    "Blue notebook",
    "USB-C charger",
    "Reading glasses",
    "Green scarf",
    "Navy gym bag",
    "Student planner",
    "Black phone",
    "Orange baseball cap",
    "Laptop sleeve",
    "Biology lab manual",
    "Bicycle lock",
    "Canvas tote bag",
    "Earbuds case",
    "Lunch container",
    "Rain jacket",
    "Paperback novel",
]
CATEGORIES = ["Electronics", "Clothing", "Books", "Other", "Accessories"]
CATEGORY_IDS = [
    1,
    5,
    4,
    5,
    2,
    3,
    5,
    1,
    5,
    3,
    1,
    5,
    2,
    5,
    3,
    1,
    2,
    5,
    3,
    4,
    5,
    1,
    4,
    2,
    3,
]


def seed():
    with transaction():
        for table in (
            "user_account",
            "category",
            "location",
            "building",
            "outdoors",
            "item_report",
            "claim",
            "images",
            "belongsTo",
            "user_phone",
        ):
            if one(f"SELECT COUNT(*) AS n FROM {table}")["n"]:
                raise click.ClickException(
                    "Seed refused: application tables already contain data."
                )
        password_hash = generate_password_hash(PASSWORD)
        for i, name in enumerate(NAMES, 1):
            run(
                "INSERT INTO user_account(userID,name,email,passwordHash) VALUES (?,?,?,?)",
                (i, name, name.split()[0].lower() + "@virginia.edu", password_hash),
            )
            run(
                "INSERT INTO user_phone(userID,phoneNumber) VALUES (?,?)",
                (i, f"434-555-{100 + i:04}"),
            )
        for i, name in enumerate(CATEGORIES, 1):
            run("INSERT INTO category(categoryID,categoryName) VALUES (?,?)", (i, name))
        for i, name in enumerate(
            [
                "Observatory Hill",
                "The Corner",
                "Engineer's Way",
                "Central Grounds",
                "Clemons Library",
            ],
            1,
        ):
            run("INSERT INTO location(locationID,locationName) VALUES (?,?)", (i, name))
        run("INSERT INTO building VALUES (1, 'OHill Dining Hall', '1', '101')")
        run("INSERT INTO building VALUES (5, 'Clemons Library', '2', 'Reading Room')")
        for args in [
            (2, "University Avenue", "Sidewalk near the Corner"),
            (3, "Rice Hall", "Engineering courtyard"),
            (4, "Rotunda", "The Lawn"),
        ]:
            run("INSERT INTO outdoors VALUES (?,?,?)", args)
        for i, title in enumerate(TITLES, 1):
            # Casey (10) intentionally has no reports or claims, for empty states.
            owner = ((i - 1) % 9) + 1
            run(
                "INSERT INTO item_report(itemID,title,description,reportDate,userID,locationID) VALUES (?,?,?,?,?,?)",
                (
                    i,
                    title,
                    f"{title} found on Grounds. If this belongs to you, describe an identifying detail in your claim.",
                    (date.today() - timedelta(days=(i - 1) % 18)).isoformat(),
                    owner,
                    ((i - 1) % 5) + 1,
                ),
            )
            category = CATEGORY_IDS[i - 1]
            run("INSERT INTO belongsTo VALUES (?,?)", (i, category))
            if i in {1, 2, 8, 14}:
                extra = 5 if category != 5 else 2
                run("INSERT INTO belongsTo VALUES (?,?)", (i, extra))
            if i % 4:
                run(
                    "INSERT INTO images(imageURL,itemID) VALUES (?,?)",
                    (f"/static/images/category-{category}.svg", i),
                )
            if i in {1, 2, 8}:
                run(
                    "INSERT INTO images(imageURL,itemID) VALUES (?,?)",
                    ("/static/images/detail.svg", i),
                )
        claims = [
            (1, 2, 1, "PENDING", "I can identify the laptop serial number."),
            (2, 3, 1, "PENDING", "There is a small sticker underneath the laptop."),
            (3, 4, 1, "REJECTED", "My laptop has a different keyboard layout."),
            (4, 1, 2, "ACCEPTED", "My initials are sewn into the inside pocket."),
            (5, 5, 2, "REJECTED", "I thought this was my backpack."),
            (6, 1, 3, "PENDING", "I can describe the sticker on the bottle."),
            (7, 7, 4, "ACCEPTED", "The blue lanyard has a small metal charm."),
            (8, 8, 4, "REJECTED", "My keys have a different keyring."),
            (9, 9, 5, "PENDING", "My name is on the tag inside the collar."),
            (10, 1, 8, "PENDING", "I can identify the headphone model and case."),
            (11, 2, 10, "ACCEPTED", "The first page has my chemistry section number."),
        ]
        for cid, uid, iid, status, message in claims:
            run(
                "INSERT INTO claim(claimID,userID,itemID,claimStatus,message) VALUES (?,?,?,?,?)",
                (cid, uid, iid, status, message),
            )
