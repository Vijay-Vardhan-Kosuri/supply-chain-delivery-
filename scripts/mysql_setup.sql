-- LogiSense Intelligence MySQL 8.0 Database Initialization Script
-- Run as MySQL root/admin before migrating Django with DB_ENGINE=mysql

CREATE DATABASE IF NOT EXISTS logisense_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'logisense_user'@'localhost' IDENTIFIED BY 'change_this_db_password';
CREATE USER IF NOT EXISTS 'logisense_user'@'127.0.0.1' IDENTIFIED BY 'change_this_db_password';

GRANT ALL PRIVILEGES ON logisense_db.* TO 'logisense_user'@'localhost';
GRANT ALL PRIVILEGES ON logisense_db.* TO 'logisense_user'@'127.0.0.1';

FLUSH PRIVILEGES;
