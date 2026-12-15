-- schema.sql: builds the database for the payment app
 
CREATE DATABASE IF NOT EXISTS Payment_app_cloud_DB
    CHARACTER SET utf8mb4;
USE Payment_app_cloud_DB;

-- One row per customer. password holds a bcrypt hash, never plain text.
CREATE TABLE IF NOT EXISTS users (
    user_id  INT          NOT NULL AUTO_INCREMENT,
    username VARCHAR(30)  NOT NULL,
    password VARCHAR(255) NOT NULL,
    PRIMARY KEY (user_id),
    UNIQUE (username)
);

-- One-to-many: one user can have many accounts.
CREATE TABLE IF NOT EXISTS accounts (
    account_id     INT           NOT NULL AUTO_INCREMENT,
    account_number VARCHAR(34)   NOT NULL,
    balance        DECIMAL(15,2) NOT NULL DEFAULT 0.00,
    user_id        INT           NOT NULL,
    PRIMARY KEY (account_id),
    UNIQUE (account_number),
    CHECK (balance >= 0),
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

-- Many-to-many: an account can send to many accounts and receive from many.
-- This is the junction table: both foreign keys point to accounts.
CREATE TABLE IF NOT EXISTS transections (
    transection_id INT           NOT NULL AUTO_INCREMENT,
    created_at     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    from_acc_id    INT           NOT NULL,
    to_acc_id      INT           NOT NULL,
    ammount        DECIMAL(15,2) NOT NULL,
    PRIMARY KEY (transection_id),
    CHECK (ammount > 0),
    FOREIGN KEY (from_acc_id) REFERENCES accounts (account_id),
    FOREIGN KEY (to_acc_id)   REFERENCES accounts (account_id)
);

-- View: transfers seen from each user's side.
-- A transfer appears twice: SENT for the sender, RECEIVED for the receiver.
CREATE OR REPLACE VIEW transaction_history AS
SELECT u.username,
       t.transection_id,
       t.created_at,
       a2.account_number AS from_account,
       a3.account_number AS to_account,
       CASE
           WHEN a.account_id = t.from_acc_id THEN 'SENT'
           WHEN a.account_id = t.to_acc_id   THEN 'RECEIVED'
       END AS Direction,
       t.ammount
FROM users u
JOIN accounts a     ON u.user_id = a.user_id
JOIN transections t ON a.account_id = t.from_acc_id OR a.account_id = t.to_acc_id
JOIN accounts a2    ON a2.account_id = t.from_acc_id
JOIN accounts a3    ON a3.account_id = t.to_acc_id;

-- View: report with number of transfers and total amount sent per user.
CREATE OR REPLACE VIEW transaction_report AS
SELECT username,
       COUNT(*)     AS transfers_sent,
       SUM(ammount) AS total_sent
FROM transaction_history
WHERE Direction = 'SENT'
GROUP BY username;