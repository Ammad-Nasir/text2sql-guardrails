"""
Benchmark Dataset: 50 realistic questions across Chinook schema with gold SQL.
Distributed across Easy (18), Medium (18), and Hard (14).
"""

BENCHMARK_QUESTIONS = [
    # ================= EASY QUESTIONS (1-18) =================
    {
        "id": 1,
        "difficulty": "easy",
        "category": "Basic Selection",
        "question": "List all genre names in alphabetical order.",
        "gold_sql": "SELECT name FROM genres ORDER BY name ASC;"
    },
    {
        "id": 2,
        "difficulty": "easy",
        "category": "Count",
        "question": "How many total tracks are there in the database?",
        "gold_sql": "SELECT COUNT(*) AS total_tracks FROM tracks;"
    },
    {
        "id": 3,
        "difficulty": "easy",
        "category": "Filter",
        "question": "Find all customers living in Brazil.",
        "gold_sql": "SELECT customer_id, first_name, last_name, city, country FROM customers WHERE country = 'Brazil' ORDER BY customer_id;"
    },
    {
        "id": 4,
        "difficulty": "easy",
        "category": "Sort & Limit",
        "question": "What are the 5 longest tracks by duration?",
        "gold_sql": "SELECT name, milliseconds FROM tracks ORDER BY milliseconds DESC LIMIT 5;"
    },
    {
        "id": 5,
        "difficulty": "easy",
        "category": "Aggregation",
        "question": "What is the average price of all tracks?",
        "gold_sql": "SELECT ROUND(CAST(AVG(unit_price) AS NUMERIC), 2) AS avg_price FROM tracks;"
    },
    {
        "id": 6,
        "difficulty": "easy",
        "category": "Filter",
        "question": "List all albums by artist ID 1.",
        "gold_sql": "SELECT album_id, title FROM albums WHERE artist_id = 1 ORDER BY album_id;"
    },
    {
        "id": 7,
        "difficulty": "easy",
        "category": "Basic Selection",
        "question": "List the names and titles of all employees.",
        "gold_sql": "SELECT first_name, last_name, title FROM employees ORDER BY employee_id;"
    },
    {
        "id": 8,
        "difficulty": "easy",
        "category": "Count",
        "question": "How many customers are there from the USA?",
        "gold_sql": "SELECT COUNT(*) AS usa_customers FROM customers WHERE country = 'USA';"
    },
    {
        "id": 9,
        "difficulty": "easy",
        "category": "Filter",
        "question": "Find all playlists that contain the word 'Music'.",
        "gold_sql": "SELECT playlist_id, name FROM playlists WHERE name LIKE '%Music%';"
    },
    {
        "id": 10,
        "difficulty": "easy",
        "category": "Aggregation",
        "question": "What is the total revenue across all invoices?",
        "gold_sql": "SELECT ROUND(CAST(SUM(total) AS NUMERIC), 2) AS total_revenue FROM invoices;"
    },
    {
        "id": 11,
        "difficulty": "easy",
        "category": "Sort & Limit",
        "question": "What are the 3 most expensive invoices?",
        "gold_sql": "SELECT invoice_id, customer_id, total FROM invoices ORDER BY total DESC LIMIT 3;"
    },
    {
        "id": 12,
        "difficulty": "easy",
        "category": "Filter",
        "question": "List all customers who have a company registered.",
        "gold_sql": "SELECT customer_id, first_name, last_name, company FROM customers WHERE company IS NOT NULL ORDER BY customer_id;"
    },
    {
        "id": 13,
        "difficulty": "easy",
        "category": "Distinct",
        "question": "What distinct countries do customers come from?",
        "gold_sql": "SELECT DISTINCT country FROM customers ORDER BY country;"
    },
    {
        "id": 14,
        "difficulty": "easy",
        "category": "Filter",
        "question": "List all tracks where composer is unknown or null.",
        "gold_sql": "SELECT track_id, name FROM tracks WHERE composer IS NULL ORDER BY track_id;"
    },
    {
        "id": 15,
        "difficulty": "easy",
        "category": "Aggregation",
        "question": "What is the minimum, maximum, and average invoice total?",
        "gold_sql": "SELECT MIN(total) AS min_total, MAX(total) AS max_total, ROUND(CAST(AVG(total) AS NUMERIC), 2) AS avg_total FROM invoices;"
    },
    {
        "id": 16,
        "difficulty": "easy",
        "category": "Filter",
        "question": "Show all employees hired after 2016-12-31.",
        "gold_sql": "SELECT employee_id, first_name, last_name, hire_date FROM employees WHERE hire_date > '2016-12-31' ORDER BY employee_id;"
    },
    {
        "id": 17,
        "difficulty": "easy",
        "category": "Filter",
        "question": "Find all tracks longer than 5 minutes (300,000 milliseconds).",
        "gold_sql": "SELECT track_id, name, milliseconds FROM tracks WHERE milliseconds > 300000 ORDER BY milliseconds ASC;"
    },
    {
        "id": 18,
        "difficulty": "easy",
        "category": "Sort",
        "question": "List all media types sorted by media type ID.",
        "gold_sql": "SELECT media_type_id, name FROM media_types ORDER BY media_type_id;"
    },

    # ================= MEDIUM QUESTIONS (19-36) =================
    {
        "id": 19,
        "difficulty": "medium",
        "category": "Join & Filter",
        "question": "List all track names and their album title for albums by artist 'Accept'.",
        "gold_sql": """SELECT t.name AS track_name, al.title AS album_title
FROM tracks t
JOIN albums al ON t.album_id = al.album_id
JOIN artists ar ON al.artist_id = ar.artist_id
WHERE ar.name = 'Accept'
ORDER BY t.name;"""
    },
    {
        "id": 20,
        "difficulty": "medium",
        "category": "Group By & Count",
        "question": "How many customers are there in each country?",
        "gold_sql": """SELECT country, COUNT(*) AS customer_count
FROM customers
GROUP BY country
ORDER BY customer_count DESC, country ASC;"""
    },
    {
        "id": 21,
        "difficulty": "medium",
        "category": "Join & Group By",
        "question": "What is the total number of tracks in each genre?",
        "gold_sql": """SELECT g.name AS genre_name, COUNT(t.track_id) AS track_count
FROM genres g
LEFT JOIN tracks t ON g.genre_id = t.genre_id
GROUP BY g.name
ORDER BY track_count DESC;"""
    },
    {
        "id": 22,
        "difficulty": "medium",
        "category": "Join & Aggregation",
        "question": "What is the total dollar amount spent by each customer?",
        "gold_sql": """SELECT c.customer_id, c.first_name, c.last_name, ROUND(CAST(SUM(i.total) AS NUMERIC), 2) AS total_spent
FROM customers c
JOIN invoices i ON c.customer_id = i.customer_id
GROUP BY c.customer_id, c.first_name, c.last_name
ORDER BY total_spent DESC;"""
    },
    {
        "id": 23,
        "difficulty": "medium",
        "category": "Join & Filter",
        "question": "Find all tracks belonging to the 'Rock' genre.",
        "gold_sql": """SELECT t.track_id, t.name, g.name AS genre
FROM tracks t
JOIN genres g ON t.genre_id = g.genre_id
WHERE g.name = 'Rock'
ORDER BY t.name;"""
    },
    {
        "id": 24,
        "difficulty": "medium",
        "category": "Group By & Having",
        "question": "Which artists have released more than 1 album?",
        "gold_sql": """SELECT ar.name, COUNT(al.album_id) AS album_count
FROM artists ar
JOIN albums al ON ar.artist_id = al.artist_id
GROUP BY ar.artist_id, ar.name
HAVING COUNT(al.album_id) > 1
ORDER BY album_count DESC;"""
    },
    {
        "id": 25,
        "difficulty": "medium",
        "category": "Join & Count",
        "question": "How many tracks are in each playlist?",
        "gold_sql": """SELECT p.name AS playlist_name, COUNT(pt.track_id) AS track_count
FROM playlists p
LEFT JOIN playlist_track pt ON p.playlist_id = pt.playlist_id
GROUP BY p.playlist_id, p.name
ORDER BY track_count DESC;"""
    },
    {
        "id": 26,
        "difficulty": "medium",
        "category": "Self-Join",
        "question": "List each employee and the full name of their manager.",
        "gold_sql": """SELECT e.first_name || ' ' || e.last_name AS employee,
       m.first_name || ' ' || m.last_name AS manager
FROM employees e
LEFT JOIN employees m ON e.reports_to = m.employee_id
ORDER BY e.employee_id;"""
    },
    {
        "id": 27,
        "difficulty": "medium",
        "category": "Join & Group By",
        "question": "How many customers does each sales support agent support?",
        "gold_sql": """SELECT e.first_name, e.last_name, COUNT(c.customer_id) AS customer_count
FROM employees e
JOIN customers c ON e.employee_id = c.support_rep_id
GROUP BY e.employee_id, e.first_name, e.last_name
ORDER BY customer_count DESC;"""
    },
    {
        "id": 28,
        "difficulty": "medium",
        "category": "Aggregation & Group By",
        "question": "Calculate the average track length in seconds for each genre.",
        "gold_sql": """SELECT g.name AS genre, ROUND(CAST(AVG(t.milliseconds) / 1000.0 AS NUMERIC), 1) AS avg_seconds
FROM genres g
JOIN tracks t ON g.genre_id = t.genre_id
GROUP BY g.genre_id, g.name
ORDER BY avg_seconds DESC;"""
    },
    {
        "id": 29,
        "difficulty": "medium",
        "category": "Join & Filter",
        "question": "List all invoice line items along with their track names for invoice ID 1.",
        "gold_sql": """SELECT il.invoice_line_id, t.name, il.unit_price, il.quantity
FROM invoice_lines il
JOIN tracks t ON il.track_id = t.track_id
WHERE il.invoice_id = 1
ORDER BY il.invoice_line_id;"""
    },
    {
        "id": 30,
        "difficulty": "medium",
        "category": "Join & Aggregation",
        "question": "Total sales revenue generated in each country.",
        "gold_sql": """SELECT billing_country, ROUND(CAST(SUM(total) AS NUMERIC), 2) AS total_sales
FROM invoices
GROUP BY billing_country
ORDER BY total_sales DESC;"""
    },
    {
        "id": 31,
        "difficulty": "medium",
        "category": "Join & Aggregation",
        "question": "Find the total number of items purchased in invoice ID 4.",
        "gold_sql": """SELECT SUM(quantity) AS total_items FROM invoice_lines WHERE invoice_id = 4;"""
    },
    {
        "id": 32,
        "difficulty": "medium",
        "category": "Join & Distinct",
        "question": "Which artists have tracks in the 'Heavy Metal Classics' playlist?",
        "gold_sql": """SELECT DISTINCT ar.name AS artist_name
FROM playlists p
JOIN playlist_track pt ON p.playlist_id = pt.playlist_id
JOIN tracks t ON pt.track_id = t.track_id
JOIN albums al ON t.album_id = al.album_id
JOIN artists ar ON al.artist_id = ar.artist_id
WHERE p.name = 'Heavy Metal Classics'
ORDER BY ar.name;"""
    },
    {
        "id": 33,
        "difficulty": "medium",
        "category": "Group By & Having",
        "question": "Which cities have generated more than $10 in total invoice sales?",
        "gold_sql": """SELECT billing_city, ROUND(CAST(SUM(total) AS NUMERIC), 2) AS city_sales
FROM invoices
GROUP BY billing_city
HAVING SUM(total) > 10.0
ORDER BY city_sales DESC;"""
    },
    {
        "id": 34,
        "difficulty": "medium",
        "category": "Join & Count",
        "question": "List media types and how many tracks use each media type.",
        "gold_sql": """SELECT m.name AS media_type, COUNT(t.track_id) AS track_count
FROM media_types m
LEFT JOIN tracks t ON m.media_type_id = t.media_type_id
GROUP BY m.media_type_id, m.name
ORDER BY track_count DESC;"""
    },
    {
        "id": 35,
        "difficulty": "medium",
        "category": "Filter & Aggregation",
        "question": "What is the total file size in megabytes of all tracks combined?",
        "gold_sql": """SELECT ROUND(CAST(SUM(bytes) / (1024.0 * 1024.0) AS NUMERIC), 2) AS total_mb FROM tracks;"""
    },
    {
        "id": 36,
        "difficulty": "medium",
        "category": "Join & Filter",
        "question": "Which customers were supported by Jane Peacock?",
        "gold_sql": """SELECT c.customer_id, c.first_name, c.last_name, c.email
FROM customers c
JOIN employees e ON c.support_rep_id = e.employee_id
WHERE e.first_name = 'Jane' AND e.last_name = 'Peacock'
ORDER BY c.customer_id;"""
    },

    # ================= HARD QUESTIONS (37-50) =================
    {
        "id": 37,
        "difficulty": "hard",
        "category": "Multi-Join & Aggregation",
        "question": "What are the top 5 best-selling artists by total track units sold?",
        "gold_sql": """SELECT ar.name AS artist_name, SUM(il.quantity) AS total_sold
FROM artists ar
JOIN albums al ON ar.artist_id = al.artist_id
JOIN tracks t ON al.album_id = t.album_id
JOIN invoice_lines il ON t.track_id = il.track_id
GROUP BY ar.artist_id, ar.name
ORDER BY total_sold DESC
LIMIT 5;"""
    },
    {
        "id": 38,
        "difficulty": "hard",
        "category": "Subquery & Join",
        "question": "Find all tracks that have never been purchased in any invoice.",
        "gold_sql": """SELECT t.track_id, t.name
FROM tracks t
LEFT JOIN invoice_lines il ON t.track_id = il.track_id
WHERE il.invoice_line_id IS NULL
ORDER BY t.track_id;"""
    },
    {
        "id": 39,
        "difficulty": "hard",
        "category": "Window Function / Ranking",
        "question": "Find the highest spending customer in each country.",
        "gold_sql": """WITH customer_spending AS (
    SELECT c.country, c.first_name, c.last_name, SUM(i.total) AS spent,
           ROW_NUMBER() OVER (PARTITION BY c.country ORDER BY SUM(i.total) DESC) AS rank
    FROM customers c
    JOIN invoices i ON c.customer_id = i.customer_id
    GROUP BY c.country, c.customer_id, c.first_name, c.last_name
)
SELECT country, first_name, last_name, ROUND(CAST(spent AS NUMERIC), 2) AS spent
FROM customer_spending
WHERE rank = 1
ORDER BY country;"""
    },
    {
        "id": 40,
        "difficulty": "hard",
        "category": "CTE & Aggregation",
        "question": "What is the average number of tracks per album for each artist?",
        "gold_sql": """WITH album_track_counts AS (
    SELECT al.artist_id, al.album_id, COUNT(t.track_id) AS track_count
    FROM albums al
    JOIN tracks t ON al.album_id = t.album_id
    GROUP BY al.artist_id, al.album_id
)
SELECT ar.name AS artist_name, ROUND(CAST(AVG(atc.track_count) AS NUMERIC), 1) AS avg_tracks_per_album
FROM artists ar
JOIN album_track_counts atc ON ar.artist_id = atc.artist_id
GROUP BY ar.artist_id, ar.name
ORDER BY avg_tracks_per_album DESC;"""
    },
    {
        "id": 41,
        "difficulty": "hard",
        "category": "Multi-Join & Aggregation",
        "question": "Which genre has generated the highest total dollar sales?",
        "gold_sql": """SELECT g.name AS genre_name, ROUND(CAST(SUM(il.unit_price * il.quantity) AS NUMERIC), 2) AS total_revenue
FROM genres g
JOIN tracks t ON g.genre_id = t.genre_id
JOIN invoice_lines il ON t.track_id = il.track_id
GROUP BY g.genre_id, g.name
ORDER BY total_revenue DESC
LIMIT 1;"""
    },
    {
        "id": 42,
        "difficulty": "hard",
        "category": "Subquery Comparison",
        "question": "Find all tracks whose duration is greater than the average track duration in their genre.",
        "gold_sql": """SELECT t.name AS track_name, t.milliseconds, g.name AS genre
FROM tracks t
JOIN genres g ON t.genre_id = g.genre_id
WHERE t.milliseconds > (
    SELECT AVG(t2.milliseconds)
    FROM tracks t2
    WHERE t2.genre_id = t.genre_id
)
ORDER BY t.milliseconds DESC;"""
    },
    {
        "id": 43,
        "difficulty": "hard",
        "category": "CTE & Multi-Join",
        "question": "Calculate each employee's total sales and percentage contribution to overall company revenue.",
        "gold_sql": """WITH rep_sales AS (
    SELECT e.employee_id, e.first_name, e.last_name, SUM(i.total) AS rep_total
    FROM employees e
    JOIN customers c ON e.employee_id = c.support_rep_id
    JOIN invoices i ON c.customer_id = i.customer_id
    GROUP BY e.employee_id, e.first_name, e.last_name
),
total_company_sales AS (
    SELECT SUM(total) AS grand_total FROM invoices
)
SELECT rs.first_name, rs.last_name,
       ROUND(CAST(rs.rep_total AS NUMERIC), 2) AS sales,
       ROUND(CAST((rs.rep_total / ts.grand_total) * 100.0 AS NUMERIC), 1) AS pct_of_total
FROM rep_sales rs, total_company_sales ts
ORDER BY sales DESC;"""
    },
    {
        "id": 44,
        "difficulty": "hard",
        "category": "Set Operations / Subquery",
        "question": "List all customers who have purchased tracks from both AC/DC and Led Zeppelin.",
        "gold_sql": """SELECT DISTINCT c.customer_id, c.first_name, c.last_name
FROM customers c
JOIN invoices i ON c.customer_id = i.customer_id
JOIN invoice_lines il ON i.invoice_id = il.invoice_id
JOIN tracks t ON il.track_id = t.track_id
JOIN albums al ON t.album_id = al.album_id
JOIN artists ar ON al.artist_id = ar.artist_id
WHERE ar.name = 'AC/DC'
INTERSECT
SELECT DISTINCT c.customer_id, c.first_name, c.last_name
FROM customers c
JOIN invoices i ON c.customer_id = i.customer_id
JOIN invoice_lines il ON i.invoice_id = il.invoice_id
JOIN tracks t ON il.track_id = t.track_id
JOIN albums al ON t.album_id = al.album_id
JOIN artists ar ON al.artist_id = ar.artist_id
WHERE ar.name = 'Led Zeppelin';"""
    },
    {
        "id": 45,
        "difficulty": "hard",
        "category": "Multi-Join & Aggregation",
        "question": "Identify playlists that contain tracks from more than 2 distinct genres.",
        "gold_sql": """SELECT p.name AS playlist_name, COUNT(DISTINCT t.genre_id) AS distinct_genres
FROM playlists p
JOIN playlist_track pt ON p.playlist_id = pt.playlist_id
JOIN tracks t ON pt.track_id = t.track_id
GROUP BY p.playlist_id, p.name
HAVING COUNT(DISTINCT t.genre_id) > 2
ORDER BY distinct_genres DESC;"""
    },
    {
        "id": 46,
        "difficulty": "hard",
        "category": "Customer Metric / RFM",
        "question": "For each customer, find their first invoice date, latest invoice date, and total number of invoices.",
        "gold_sql": """SELECT c.customer_id, c.first_name, c.last_name,
       MIN(i.invoice_date) AS first_purchase,
       MAX(i.invoice_date) AS latest_purchase,
       COUNT(i.invoice_id) AS invoice_count
FROM customers c
JOIN invoices i ON c.customer_id = i.customer_id
GROUP BY c.customer_id, c.first_name, c.last_name
ORDER BY invoice_count DESC, c.customer_id;"""
    },
    {
        "id": 47,
        "difficulty": "hard",
        "category": "Multi-Join & Having",
        "question": "Find the top 3 best-selling tracks of all time along with their artist and album title.",
        "gold_sql": """SELECT t.name AS track_name, al.title AS album_title, ar.name AS artist_name, SUM(il.quantity) AS units_sold
FROM tracks t
JOIN albums al ON t.album_id = al.album_id
JOIN artists ar ON al.artist_id = ar.artist_id
JOIN invoice_lines il ON t.track_id = il.track_id
GROUP BY t.track_id, t.name, al.title, ar.name
ORDER BY units_sold DESC
LIMIT 3;"""
    },
    {
        "id": 48,
        "difficulty": "hard",
        "category": "CTE & Window Ranking",
        "question": "Find the top selling track in each genre by total revenue.",
        "gold_sql": """WITH track_rev AS (
    SELECT g.name AS genre, t.name AS track_name,
           SUM(il.unit_price * il.quantity) AS revenue,
           ROW_NUMBER() OVER (PARTITION BY g.name ORDER BY SUM(il.unit_price * il.quantity) DESC) AS rank
    FROM genres g
    JOIN tracks t ON g.genre_id = t.genre_id
    JOIN invoice_lines il ON t.track_id = il.track_id
    GROUP BY g.name, t.track_id, t.name
)
SELECT genre, track_name, ROUND(CAST(revenue AS NUMERIC), 2) AS revenue
FROM track_rev
WHERE rank = 1
ORDER BY revenue DESC;"""
    },
    {
        "id": 49,
        "difficulty": "hard",
        "category": "Customer Retention / Basket Size",
        "question": "Calculate the average basket size (number of tracks per invoice) for each country.",
        "gold_sql": """WITH invoice_track_counts AS (
    SELECT i.invoice_id, i.billing_country, SUM(il.quantity) AS track_count
    FROM invoices i
    JOIN invoice_lines il ON i.invoice_id = il.invoice_id
    GROUP BY i.invoice_id, i.billing_country
)
SELECT billing_country, ROUND(CAST(AVG(track_count) AS NUMERIC), 2) AS avg_tracks_per_invoice
FROM invoice_track_counts
GROUP BY billing_country
ORDER BY avg_tracks_per_invoice DESC;"""
    },
    {
        "id": 50,
        "difficulty": "hard",
        "category": "Comprehensive Business Metric",
        "question": "Show annual sales breakdown including total revenue, invoice count, and unique customers per year.",
        "gold_sql": """SELECT SUBSTR(invoice_date, 1, 4) AS sales_year,
       ROUND(CAST(SUM(total) AS NUMERIC), 2) AS total_revenue,
       COUNT(invoice_id) AS total_invoices,
       COUNT(DISTINCT customer_id) AS unique_customers
FROM invoices
GROUP BY SUBSTR(invoice_date, 1, 4)
ORDER BY sales_year ASC;"""
    }
]
