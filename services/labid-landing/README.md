# ЛАБИД — сайт лаборатории

## Технологии

- [Astro 5](https://astro.build) — статическая генерация.
- Чистый JavaScript и единственный файл стилей `public/global.css`.
- Две языковые версии: русская и английская, с переключателем в шапке.

## Разработка

```sh
npm install
npm run dev        # http://localhost:4321
```

## Сборка

```sh
npm run build      # dist/
npm run preview    # предварительный просмотр собранной версии
```

## Docker

```sh
docker compose -f docker/compose.yml up -d --build    # рабочая сборка, nginx на 127.0.0.1:8080
docker compose -f docker/compose.dev.yml up         # окружение разработки с автоперезагрузкой, 127.0.0.1:4321
```

## Контент

Все тексты, метрики, проекты и контакты размещаются в `src/data/site.ru.json` (русский) и `src/data/site.en.json` (английский). Разметка секций — в `src/components/`.

## Языки

- `src/pages/[lang]/index.astro` - страницы `/ru/` и `/en/`.
- Корень `/` перенаправляется на `/ru/` через `redirects` в `astro.config.mjs`.
- Переключатель RU/EN находится в шапке; каждая страница передаёт компонентам свой словарь и код языка `lang`.

## Структура

```
src/
  pages/[lang]/index.astro # локализованная страница
  layouts/Base.astro       # каркас и JavaScript
  components/*.astro       # секции страницы
  data/site.ru.json        # контент (русский)
  data/site.en.json        # контент (английский)
public/
  global.css, media/, favicon.svg, qr.jpg
astro.config.mjs           # перенаправление корня на /ru/
```

## Проверка

После изменения поведения страницы: `docker compose -f docker/compose.yml up -d --build`, затем открыть `/ru/` и `/en/` на `127.0.0.1:8080`.
