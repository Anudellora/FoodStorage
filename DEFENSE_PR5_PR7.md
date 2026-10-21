# FoodStorage: демонстрация ПР5–ПР7

## Перед защитой

Активировать `.venv`, выполнить `python manage.py check`, `pytest -v`,
`flake8 . --extend-exclude=venv`. Запустить `python manage.py runserver`.
Рабочая база уже импортирована. Не заменять её демонстрационными данными
без необходимости. Отдельный пример: `FOODSTORAGE_DB=data/example.sqlite
python manage.py runserver` (команда вводится одной строкой).

## ПР5: HTTP и маршруты

1. Показать `foodstorage/settings.py`: INSTALLED_APPS, язык и часовой пояс,
   DEBUG и ALLOWED_HOSTS. Объяснить отличие проекта от приложения.
2. Показать `foodstorage/urls.py`, `catalog/urls.py`, `pantry/urls.py`:
   include распределяет URL, int-конвертер передаёт ID в представление.
3. Открыть `/`, `/products/`, `/products/1/`, `/stocks/`, `/stocks/1/`.
   Использовать существующие ID из базы, если личные данные отличаются.
4. Для реализации именно ПР5 показать
   `git show 30ec342:homepage/views.py`: page() формирует каркас,
   HttpResponse возвращает HTML. Данные загружаются через webdata.py
   в объекты Product и Stock. Текущий код уже прошёл ПР6–ПР7.
5. Сравнить `/products/abc/` и `/products/999999/`: в первом случае
   маршрут не найден, во втором маршрут найден, но объекта нет.
   В Network показать HTTP 404. Общий handler404 работает при DEBUG=False.
6. Показать исходные products.py, stocks.py, storage.py: консольная версия
   и предметные классы не удалены. Веб-слой не использует input()/print().

## ПР6: шаблоны

1. Показать `templates/base.html`: title/content, static-файлы, навигацию.
2. Показать `catalog/templates/catalog/product_list.html`: extends,
   цикл for, empty и include карточки. Объяснить контекст products.
3. Показать `catalog/includes/product_card.html`: default, floatformat,
   именованный URL `catalog:detail` с ID. Физический файл находится
   в `catalog/templates/catalog/includes/`.
4. Показать `pantry/includes/stock_status.html`: if/elif/else.
   Файл находится в `pantry/templates/pantry/includes/`.
5. Показать обработку product=None и HTTP 404 в представлении и шаблоне.
6. Объяснить namespace/app_name. Изменение адреса в urls.py не требует
   переписывать каждую ссылку в шаблонах, если имя маршрута сохранено.
7. Показать собственные CSS, SVG и JS в homepage/static/homepage/.
   JS выводит год. Команда `python manage.py findstatic
   homepage/img/logo.svg` находит логотип (вводится одной строкой).
8. Объяснить автоэкранирование и отличие отсутствующей переменной
   от неправильного имени шаблона. Код HTML во view отсутствует.

## ПР7: SQLite и SQL

1. Открыть data/example.sqlite в SQLite Viewer и sql/schema.sql.
   Показать products/stocks, PRIMARY KEY, FOREIGN KEY, CHECK и индексы.
2. Показать db/database.py: подключение, PRAGMA, row_factory, закрытие.
3. Показать db/import_json.py: проверка JSON, порядок продуктов/партий,
   executemany, транзакция. Ошибка откатывает замену целиком.
4. Показать sql/queries.sql: по два запроса каждого требуемого вида.
   WHERE отбирает записи, HAVING отбирает уже сформированные группы.
5. В браузере показать `/products/?q=МОЛ`, `/stocks/available/`,
   `/stocks/expiring/`, `/shopping/`, `/statistics/` на подходящих данных.
   Поиск по дате принимает данные через request.GET и параметры SQL.
6. На `/statistics/` изменить порог числа партий: результат HAVING меняется.
   LEFT JOIN сохраняет продукты без партий. Количества группируются
   по единицам измерения и не суммируются без разбора.
7. Проследить один запрос: URL → view → select(name, params) → SQL из файла
   → sqlite3.Row/объект → context → шаблон → HTML.
8. Объяснить, почему 0 строк — нормальный результат, а неправильное имя
   SQL-поля — ошибка. При неверном ключе контекста шаблон может вывести
   пустую строку, поэтому SQL и передачу контекста проверяют отдельно.
9. Показать git log с префиксами PR5:, PR6:, PR7: и обновлённый README.

## Примеры запросов в SQLite CLI

```sql
.open data/example.sqlite
.headers on
.mode column
SELECT id, name, unit, minimum_quantity FROM products ORDER BY name;
SELECT p.name, s.quantity, s.expiry_date
FROM stocks s JOIN products p ON p.id = s.product_id
WHERE s.expiry_date >= '2026-09-24';
SELECT p.name, COUNT(s.id) AS batches
FROM products p LEFT JOIN stocks s ON s.product_id = p.id
GROUP BY p.id, p.name HAVING COUNT(s.id) >= 2;
.parameter init
.parameter set ?1 "'2026-09-24'"
SELECT COUNT(*) FROM stocks WHERE expiry_date >= ?1;
PRAGMA foreign_key_check;
```

Даты примера фиксированы, поэтому используйте осмысленную дату проверки.
Пустой результат HAVING при большом пороге корректен. Для демонстрации
изменений работайте с копией example.sqlite, сохраняя личную базу.

## Материалы для сдачи

Отчёты REPORT_PR5.md, REPORT_PR6.md, REPORT_PR7.md; README; исходники;
sql/schema.sql и sql/queries.sql; db/; SQLite-база; Git-история.
Для общедоступного примера используется data/example.sqlite. Личная
data/foodstorage.sqlite находится на диске и исключена из Git.
Материалы Яндекс Практикума подтверждаются отдельно в личном аккаунте.
