SELECT * FROM users WHERE email = 'alice@example.com';
SELECT * FROM users WHERE country = 'DE';
SELECT * FROM orders WHERE status = 'paid' AND user_id = 42;
SELECT * FROM orders JOIN users ON orders.user_id = users.id WHERE orders.status = 'new';
SELECT country, COUNT(*) FROM users GROUP BY country ORDER BY country;
SELECT * FROM products WHERE category = 'books' ORDER BY price;