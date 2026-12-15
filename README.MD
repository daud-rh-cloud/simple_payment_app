# Payment App

A simple payment app built with Python (FastAPI) and MySQL.

Users can register, log in, see their balance, send money and see their transfers.

## Database

- `users`: usernames and hashed passwords
- `accounts`: account numbers and balances
- `transections`: all transfers between accounts

One user can have many accounts. An account can send to and receive from many other accounts.

## How to run

You need Python 3.10+ and MySQL 8.0.

**1. Create the database** (it must not already contain data)

```bash
mysql -u root -p < schema.sql
mysql -u root -p < data.sql
```

**2. Install the packages**

```bash
cd app
python3 -m venv .venv
source .venv/bin/activate
pip install "fastapi[standard]" mysql-connector-python bcrypt pyjwt python-dotenv
```

**3. Create the file `app/seqret.env`**

```
SECRET_KEY=a-long-random-text
DBPASSWORD=your-mysql-password
```

**4. Set your MySQL `host` and `user` in `app/main.py`**

**5. Start the app**

```bash
fastapi dev main.py
```

Open http://127.0.0.1:8000

## Test login

Username: `anna`
Password: `Test1234!`

## SQL queries

All queries are in `queries.sql`:

```bash
mysql -u root -p < queries.sql
```