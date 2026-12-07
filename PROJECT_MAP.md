# Doctor E – карта проекта

Действующий клиентский проект Doctor E: интернет-магазин верхней одежды.
Боевой сайт doctor-e.ru на Тильде (project id 13075503).

## Репозиторий

- `export/` – выгрузка боевого сайта с Тильды от 07.12.2026
  (33 страницы HTML, каталог 242 товара, CSS/JS/графика, скрипты выгрузки)
- `media/` – фото товаров 1200px, в git не хранятся
- `docs/01-plan-perenosa.md` – план переноса на код
- README.md – состав сайта и чек-лист переноса

GitHub: `Deford2027/doctor-e-site` (публичный – по решению владельца 07.12.2026,
чтобы работал GitHub Pages).
Предпросмотр выгрузки: https://deford2027.github.io/doctor-e-site/ (ветка `gh-pages`, noindex).

## Инфраструктура

- Тильда – боевой сайт и магазин (корзина, Robokassa, Яндекс Доставка)
- Tilda Members + Nodul + NocoDB (`ncdb.doctor-e.ru`) + `api.doctor-e.ru/lk` – личный кабинет
- FirstVDS 141.133.189.146 – NocoDB и api
- Логика ЛК переработана в `tema-mail/shop-modules`

Технические сведения также сохранены в памяти Claude:
doctor-e-nocodb-migration.md, doctor-e-lk-logic.md
