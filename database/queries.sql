#pyhtonsql query 
Queries
 · SQL
-- =====================================================
-- queries.sql: the queries used by the app (main.py) + views
-- Run after schema.sql and data.sql, from top to bottom.
-- In main.py the example values below are %s parameters.
-- =====================================================
 
USE Payment_app_cloud_DB;
 
-- =====================================================
-- PART 1: VIEWS
-- =====================================================
 
-- All transfers seen from each user's side (used by /transactions)
CREATE OR REPLACE VIEW transaction_history AS
SELECT u.username,
       t.transection_id,
       t.created_at,
       a2.account_number AS from_account,
       a3.account_number AS to_account,
       CASE
           WHEN a.account_id = t.from_acc_id THEN 'SENT'
           WHEN a.account_id = t.to_acc_id THEN 'RECEIVED'
       END AS Direction,
       t.ammount
FROM users u
JOIN accounts a ON u.user_id = a.user_id
JOIN transections t ON a.account_id = t.from_acc_id OR a.account_id = t.to_acc_id
JOIN accounts a2 ON a2.account_id = t.from_acc_id
JOIN accounts a3 ON a3.account_id = t.to_acc_id;
 
-- Report: number of transfers and total amount sent per user (GROUP BY)
CREATE OR REPLACE VIEW transaction_report AS
SELECT username,
       COUNT(*)     AS transfers_sent,
       SUM(ammount) AS total_sent
FROM transaction_history
WHERE Direction = 'SENT'
GROUP BY username;
 
-- =====================================================
-- PART 2: QUERIES FROM main.py
-- =====================================================
 
-- ---------- POST /register ----------
 
-- Get all usernames, to check if the name is already taken
SELECT username FROM users;
 
-- Add the new user (the app saves a bcrypt hash as password)
INSERT INTO users (username,password) VALUES ('demo_user','demo-value-not-a-real-hash');
 
-- Get the new user's id
SELECT user_id FROM users WHERE username = 'demo_user';
 
-- Python keeps the id in a variable. Here we do the same in SQL.
SET @user_id = (SELECT user_id FROM users WHERE username = 'demo_user');
 
-- Create an account with a 1000 kr bonus
INSERT INTO accounts(account_number,balance, user_id) VALUES(CONCAT('SE', 1000 + @user_id), 1000, @user_id);
 
-- ---------- POST /login ----------
 
-- Get all users, to check that the username exists
SELECT * FROM users;
 
-- Get the password hash, which the app compares using bcrypt
SELECT u.password FROM users as u WHERE u.username = 'anna';
 
-- ---------- GET /home and GET /transfer ----------
 
-- Get the user's account numbers and balances
SELECT a.account_number,a.balance
FROM users as u
JOIN accounts a ON u.user_id = a.user_id
WHERE u.username = 'anna';
 
-- ---------- POST /transfer ----------
-- Example: anna sends 100 kr from SE1001 to SE1002.
-- All steps are one transaction: the app does COMMIT, or ROLLBACK on errors.
 
START TRANSACTION;
 
-- Get the sender's balance and account id, and lock the rows
SELECT a.balance, a.account_id
FROM users as u
JOIN accounts a ON u.user_id = a.user_id
WHERE u.username = 'anna' and a.account_number = 'SE1001'
FOR UPDATE;
 
-- Get the receiver's account id, and lock the row
SELECT a.account_id
FROM accounts a
WHERE a.account_number = 'SE1002'
FOR UPDATE;
 
-- Move the money
UPDATE accounts SET balance = balance - 100 WHERE account_number = 'SE1001';
UPDATE accounts SET balance = balance + 100 WHERE account_number = 'SE1002';
 
-- Save the transfer. 1 and 2 are the account ids found above.
INSERT INTO transections (created_at, from_acc_id, to_acc_id,ammount)
VALUES (NOW(), 1, 2, 100);
 
COMMIT;
 
-- ---------- GET /transactions ----------
 
-- Get the user's sent and received transfers, newest first (uses the view)
SELECT created_at, from_account, to_account, Direction, ammount
FROM transaction_history
WHERE username = 'anna'
ORDER BY created_at DESC, transection_id DESC;
 
-- =====================================================
-- PART 3: QUERIES THAT ARE NOT IN main.py
-- =====================================================
 
-- Delete the demo user. The account must go first, because the
-- foreign key blocks deleting a user who still has accounts.
DELETE FROM accounts WHERE user_id = @user_id;
DELETE FROM users WHERE user_id = @user_id;
 
-- Search: transfers sent from accounts starting with SE10, newest first.
-- Page 1 with 5 rows per page. Page 2 would be OFFSET 5.
SELECT * FROM transaction_history
WHERE from_account LIKE 'SE10%' AND Direction = 'SENT'
ORDER BY created_at DESC, transection_id DESC
LIMIT 5 OFFSET 0;
 
-- Show the report, highest total first
SELECT * FROM transaction_report ORDER BY total_sent DESC;