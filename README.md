# SafeCity-Project
Software Engineering project which is intended to teach us software designing methods and give us practical experience to the methods taught in class.

## Running locally

You need Python 3.12+ and MySQL 8.

```bash
cd server
python -m venv venv
venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env       # macOS/Linux: cp .env.example .env
```

Edit `server/.env`: keep `DJANGO_DEBUG=True` and set `DB_PASSWORD` to your MySQL password. Then create the database and run the app:

```bash
mysql -u root -p -e "CREATE DATABASE safecity_db CHARACTER SET utf8mb4;"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Run the tests with `python manage.py test`. GitHub Actions runs them on every pull request.

## Branches

- `main`: stable, demo-ready. Only `develop` is merged into it.
- `develop`: integration branch for the current sprint.
- `feature/US-x.x-short-name`: one branch per user story, merged into `develop` through a reviewed pull request. Nobody merges their own PR.
