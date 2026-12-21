# Payment App

A simple payment app built with Python (FastAPI) and MySQL.

Users can register, log in, see their balance, send money and see their transfers.

The app runs on a home laptop. The database runs in a private subnet in AWS and has no public IP. The app reaches it through a WireGuard VPN on a bastion host.

## Architecture

Full drawing: [`Remote_vpn_architecture.pdf`](Remote_vpn_architecture.pdf)

```mermaid
flowchart LR
    subgraph HOME["Home laptop — LAN 192.168.8.0/24"]
        U[Browser] -->|HTTPS :443| N[Nginx<br/>TLS + reverse proxy]
        N -->|:1101| A1["/login, /register"]
        N -->|:1102| A2["/home, /transactions"]
        N -->|:1103| A3["/transfer"]
        A1 & A2 & A3 --> C["mysql.connector<br/>host 10.0.1.84:3306"]
        C --> R1["Kernel route<br/>10.0.0.0/16 → wg0"]
        R1 --> WGC["WireGuard client wg0<br/>10.8.0.6"]
    end

    WGC -->|"UDP 51820 (encrypted)"| HR[Home router / NAT] --> NET((Internet))

    subgraph VPC["AWS VPC — 10.0.0.0/16"]
        subgraph S1["Public subnet"]
            B["Bastion host<br/>WireGuard server wg0<br/>public 13.62.58.230<br/>ip_forward=1 + MASQUERADE"]
        end
        subgraph S2["Private subnet"]
            DB[("MySQL :3306<br/>10.0.1.84")]
        end
        B -->|TCP 3306| DB
    end

    NET --> B
```

## Remote VPN to the database

![WireGuard configs](Vpn_config.png)

- **Laptop (VPN client):** traffic to `10.0.0.0/16` goes into the `wg0` tunnel. Everything else uses the normal internet connection.
- **Bastion host (VPN server):** listens on UDP `51820`. It decrypts the traffic and forwards it into the VPC (`ip_forward = 1`).
- **MASQUERADE NAT:** the VPC does not know the VPN network `10.8.0.0/24`. The bastion replaces the source address with its own private IP, so MySQL's replies come back through the bastion.
- **Database:** sits in a private subnet with no internet route. It only accepts port `3306` from inside the VPC.

## Status

Work in progress:

- [x] FastAPI app + MySQL database
- [x] Database in a private AWS subnet
- [x] WireGuard VPN through the bastion host
- [ ] Run the app in Docker
- [ ] Nginx with HTTPS in front of the app

## Database

- `users`: usernames and hashed passwords
- `accounts`: account numbers and balances
- `transections`: all transfers between accounts

One user can have many accounts. An account can send to and receive from many other accounts.

![Database diagram](DIAGRAM.png)

## How to run

You need Python 3.10+, MySQL 8.0 and the VPN connection.

```bash
mysql -h 10.0.1.84 -u <user> -p < database/schema.sql
mysql -h 10.0.1.84 -u <user> -p < database/data.sql

python3 -m venv .venv && source .venv/bin/activate
pip install "fastapi[standard]" mysql-connector-python bcrypt pyjwt python-dotenv

sudo wg-quick up wg0
fastapi dev main.py
```

Create `seqret.env` next to `main.py` with `SECRET_KEY` and `DBPASSWORD`. Then open http://127.0.0.1:8000

Test login: `anna` / `Test1234!`
