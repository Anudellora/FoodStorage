-- Все запросы выполняются приложением. Параметры ? передаются отдельно.
-- Для SQLite CLI: .parameter init, затем .parameter set ?1 значение.

-- name: products
-- Q01. Список продуктов: основа каталога.
SELECT id, name, unit, minimum_quantity
FROM products
ORDER BY name, id;

-- name: stocks
-- Q02. Список партий с JOIN: пользователю видно название вместо product_id.
SELECT s.id, s.product_id, s.quantity, s.expiry_date, p.name, p.unit,
       p.minimum_quantity
FROM stocks AS s
JOIN products AS p ON p.id = s.product_id
ORDER BY s.expiry_date, s.id;

-- name: product_detail
-- Q03. WHERE: продукт по ID. ?1 = product_id.
SELECT id, name, unit, minimum_quantity
FROM products
WHERE id = ?;

-- name: product_stocks
-- Q04. WHERE и JOIN: партии выбранного продукта. ?1 = product_id.
SELECT s.id, s.product_id, s.quantity, s.expiry_date, p.name, p.unit,
       p.minimum_quantity
FROM stocks AS s
JOIN products AS p ON p.id = s.product_id
WHERE s.product_id = ?
ORDER BY s.expiry_date, s.id;

-- name: stock_detail
-- Q05. JOIN: полная информация об одной партии. ?1 = stock_id.
SELECT s.id, s.product_id, s.quantity, s.expiry_date, p.name, p.unit,
       p.minimum_quantity
FROM stocks AS s
JOIN products AS p ON p.id = s.product_id
WHERE s.id = ?;

-- name: search_products
-- Q06. WHERE: буквальный поиск подстроки без SQL-подстановки.
-- ?1 = поисковая строка. Регистр нормализуется в Python, включая кириллицу.
SELECT id, name, unit, minimum_quantity
FROM products
WHERE instr(search_name, ?) > 0
ORDER BY name, id;

-- name: available
-- Q07. WHERE: пригодные партии на выбранную дату (сам день ещё пригоден).
-- ?1 = дата YYYY-MM-DD.
SELECT s.id, s.product_id, s.quantity, s.expiry_date, p.name, p.unit,
       p.minimum_quantity
FROM stocks AS s
JOIN products AS p ON p.id = s.product_id
WHERE s.expiry_date >= ?
ORDER BY s.expiry_date, s.id;

-- name: urgent
-- Q08. WHERE: просроченные и истекающие до указанной даты включительно.
-- ?1 = верхняя граница YYYY-MM-DD.
SELECT s.id, s.product_id, s.quantity, s.expiry_date, p.name, p.unit,
       p.minimum_quantity
FROM stocks AS s
JOIN products AS p ON p.id = s.product_id
WHERE s.expiry_date <= ?
ORDER BY s.expiry_date, s.id;

-- name: summary
-- Q09. Агрегаты: число продуктов, партий, просроченных и пригодных партий.
-- ?1 и ?2 = текущая дата.
SELECT (SELECT COUNT(*) FROM products) AS products,
       COUNT(*) AS stocks,
       COALESCE(SUM(CASE WHEN expiry_date < ? THEN 1 ELSE 0 END), 0)
           AS expired,
       COALESCE(SUM(CASE WHEN expiry_date >= ? THEN 1 ELSE 0 END), 0)
           AS fresh
FROM stocks;

-- name: expiry_range
-- Q10. Агрегаты MIN/MAX: ближайший и самый дальний срок, число партий.
SELECT MIN(expiry_date) AS nearest, MAX(expiry_date) AS latest,
       COUNT(*) AS total
FROM stocks;

-- name: product_totals
-- Q11. GROUP BY и LEFT JOIN: остатки отдельно для каждого продукта.
-- ?1 = текущая дата; продукты без партий сохраняются в результате.
SELECT p.id, p.name, p.unit, p.minimum_quantity, COUNT(s.id) AS batch_count,
       COALESCE(SUM(CASE WHEN s.expiry_date >= ? THEN s.quantity
                        ELSE 0 END), 0) AS available_quantity
FROM products AS p
LEFT JOIN stocks AS s ON s.product_id = p.id
GROUP BY p.id, p.name, p.unit, p.minimum_quantity
ORDER BY p.name, p.id;

-- name: unit_totals
-- Q12. GROUP BY: пригодное количество по единицам, л и кг не смешиваются.
-- ?1 = текущая дата.
SELECT p.unit, COUNT(s.id) AS batch_count, SUM(s.quantity) AS quantity
FROM stocks AS s
JOIN products AS p ON p.id = s.product_id
WHERE s.expiry_date >= ?
GROUP BY p.unit
ORDER BY p.unit;

-- name: shopping
-- Q13. GROUP BY и HAVING: кандидаты в список покупок, включая нулевой запас.
-- ?1 = текущая дата. <= сохраняет граничные случаи десятичной арифметики;
-- точный дефицит рассчитывается из этих партий через Decimal в Python.
SELECT p.id, p.name, p.unit, p.minimum_quantity,
       COALESCE(SUM(CASE WHEN s.expiry_date >= ? THEN s.quantity
                        ELSE 0 END), 0) AS available_quantity
FROM products AS p
LEFT JOIN stocks AS s ON s.product_id = p.id
GROUP BY p.id, p.name, p.unit, p.minimum_quantity
HAVING available_quantity <= p.minimum_quantity
ORDER BY p.name, p.id;

-- name: batch_groups
-- Q14. GROUP BY, HAVING: продукты минимум с N партиями. ?1 = N.
SELECT p.id, p.name, COUNT(s.id) AS batch_count
FROM products AS p
LEFT JOIN stocks AS s ON s.product_id = p.id
GROUP BY p.id, p.name
HAVING COUNT(s.id) >= ?
ORDER BY batch_count DESC, p.name, p.id;

-- name: without_stocks
-- Q15. WHERE и подзапрос NOT EXISTS: продукты без единой партии.
SELECT p.id, p.name, p.unit, p.minimum_quantity
FROM products AS p
WHERE NOT EXISTS (SELECT 1 FROM stocks AS s WHERE s.product_id = p.id)
ORDER BY p.name, p.id;
