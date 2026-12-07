# HoosFind

HoosFind is a campus lost-and-found app. Search reports, post a lost or found item, and manage claims through a personal dashboard.

## Run from a fresh checkout

Install and start Docker Desktop, or install Docker Engine with the Compose v2 plugin. From the repository root, run:

```sh
docker compose up --build -d --wait
```

Open [HoosFind](http://localhost:8000). The first start creates the MySQL 8.4 database, loads 25 synthetic reports, grants Flask the privileges it needs, and creates a developer sandbox with four developer accounts. The app waits for MySQL to finish initializing. The database, uploaded photos, and generated session signing key survive restarts.

| Demo account | Use |
| --- | --- |
| `alex@example.com` | Reporter of the Blue water bottle |
| `jordan@example.com` | Has a pending claim on the bottle |
| `taylor@example.com` | Has a competing pending claim |

The password for these synthetic accounts is `HoosFindDemo26`. Use the seeded accounts only for a local or controlled classroom demo.

Use `docker compose ps` to check readiness and `docker compose logs db web` to diagnose startup problems. Use `docker compose down` to stop the app and keep its data. If port 8000 is busy, copy `.env.example` to `.env`, set `HOOSFIND_PORT` to a free port, and use that port in the browser. Make any database password overrides before the first startup, since the MySQL image initializes accounts only when its data volume is empty.

To start over **and erase this Compose project's reports, accounts, and uploads**, run `docker compose down -v` before running the startup command again.

## Demo with two users

1. Open the same app URL in two different browsers or one regular and one private window. Log in as Alex and Jordan. Both sessions use the same MySQL instance.
2. As Alex, create a found report with multiple categories and optional photos. Edit its description and use Browse to search by keyword and filter by category, location, date, type, or status.
3. As Jordan, find the report, submit an identifying detail, and open **Submitted claims** to see it pending. As Alex, open the report from **Received claims** and make a decision. Refresh Jordan's dashboard to see the result. The seeded Blue water bottle lets you show how accepting one claim rejects a competing pending claim.
4. As Alex, mark the claimed item returned. Log out and back in to show that the dashboard retained updates. Delete a test report through the confirmation page. Open the Wallet and Blue water bottle reports to show outdoor and building details, and open Alex's **Account** to show the stored phone numbers.

For a two-device demo on a trusted local network, set `HOOSFIND_BIND=0.0.0.0` in `.env`, recreate the containers with the startup command, and use the host Mac's LAN address with the app port. Keep the MySQL port inside the Compose network. The default setup uses HTTP for a local demo.

## Developer database accounts

The accounts `dev_yicong`, `dev_shivam`, `dev_jarret`, and `dev_griffin` are MySQL logins, not HoosFind logins, so they cannot be used on the app's sign-in page. They have the role: `hoosfind_dev_role`, which gives full control of the `hoosfind_dev` sandbox database and read-only access to the `category`, `location`, `building`, `outdoors`, `item_report`, `images`, and `belongsTo`tables in `hoosfind`. They have no access to `user_account`, `user_phone`, or `claim`.

The developer accounts are created for `localhost` inside the database container, so to connect with the dev_yicong account, do:

```sh 
docker compose exec -e MYSQL_PWD=yicong_password_placeholder db mysql -udev_yicong
```

Their passwords are placeholders set in the privileges.sql file. These should be changed to the developer's preference outside of a demo.

## Checking privileges

The setup account is `root`. Its password defaults to `hoosfind-local-setup` and can be set with `HOOSFIND_ROOT_PASSWORD`. The app's runtime account is `hoosfind_app`, with a default password of `hoosfind-local-app` that can be set with `HOOSFIND_DB_PASSWORD`. To inspect the grants:

```sh
docker compose exec -e MYSQL_PWD=hoosfind-local-setup db mysql -uroot -e "SHOW GRANTS FOR 'hoosfind_app'@'%'; SHOW GRANTS FOR 'hoosfind_dev_role';"
```

If `schema.sql` or `privileges.sql` are changed run `docker compose down -v` before starting again.

## Database and security

- [Schema and routines](database/schema.sql) uses all ten normalized Milestone 2 tables. Reports store their creator, lost/found type, and item status. Claims independently track their decision status. Categories are many-to-many, photos and phone numbers are one-to-many, and the seeded locations have either building or outdoor details.
- [Seed data](database/seed.sql) creates synthetic reports, accounts, and claims. The bundled [Blue Water Bottle photo](https://commons.wikimedia.org/wiki/File:Blue_Water_Bottle.jpg) is by Byoung82 and is dedicated to the public domain under CC0.
- The title `CHECK` protects report creation and editing at the database level. The claim review calls `decide_claim`, which locks the report and commits the claim decision and report status together. A unique index enforces at most one accepted claim per report. Claim submission also locks the report so it cannot race past an acceptance.
- [Privilege SQL](database/privileges.sql) sets the Flask service account's grants. The setup account creates tables and routines. Flask uses only its runtime account, which can query the project tables, write the fields used by the app, and execute two claim routines. Direct claim mutations and schema changes are outside its grants.
- Flask stores Werkzeug password hashes, keeps account identity in a signed session, and checks ownership before changing reports or displaying claim evidence. Forms use CSRF tokens, SQL binds user input as parameters, and uploaded images are validated and given generated filenames.
- Deleting a report also deletes linked categories, photos, and claims. A lost report can be marked returned directly. A found report is marked claimed through acceptance, and the creator can mark it returned after the handoff.

