CREATE DATABASE IF NOT EXISTS `nutriguide_ai`;
USE `nutriguide_ai`;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Default demo account
-- Username: admin
-- Email: admin@nutriguide.local
-- Password: admin1234
INSERT INTO users (full_name, username, email, password_hash)
SELECT
    'NutriGuide Admin',
    'admin',
    'admin@nutriguide.local',
    'scrypt:32768:8:1$Wr5pIg39xKgbFEBb$b318ee15756cc947503844a7c33a3a28769e1c7d73ee10a9cd6b33ce496881814576fbf018fcf80143460e9e0b8141dbe5073a7a97b43d0fbc30c33c635f0799'
WHERE NOT EXISTS (
    SELECT 1 FROM users WHERE username = 'admin' OR email = 'admin@nutriguide.local'
);
