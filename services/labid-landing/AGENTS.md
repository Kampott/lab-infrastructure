# AGENTS.md

Руководство для разработчиков и ИИ-агентов, работающих с репозиторием.

## Проект

Сайт лаборатории ЛАБИД (СПбПУ) — Laboratory of Biomedical Imaging and Data Analysis. Статический сайт на Astro 5, без TypeScript и библиотек интерфейса. Русская и английская версии: страницы `/ru/` и `/en/`, переключатель языка в шапке.

## Структура

- `src/pages/[lang]/index.astro` - русская и английская страницы; корень `/` перенаправляется на `/ru/`.
- `src/layouts/Base.astro` — HTML-каркас и весь клиентский код: анимации прокрутки, состояние шапки, эффекты появления.
- `src/components/*.astro` — секции страницы и подвал: SiteHeader, Hero, Metrics, ResearchAreas, Projects, LabStory, Contacts, SiteFooter.
- `src/data/site.ru.json` и `src/data/site.en.json` — весь контент по языкам: тексты, метрики, проекты, контакты. Изменения вносятся только здесь, не в компонентах.
- `public/` — статические файлы: `global.css`, изображения (`media/`), favicon, QR-код.
- `docker/` - Dockerfile, dev.Dockerfile, playwright.Dockerfile, compose-файлы и nginx.conf.
- `scripts/zip_project_respecting_gitignore.py` - сборка архива проекта по правилам `git`.

## Команды

```sh
npm install        # установка зависимостей
npm run dev        # сервер разработки (http://localhost:4321)
npm run build      # сборка в dist/
npm run preview    # предварительный просмотр собранной версии
```

## Docker

- Рабочая сборка: `docker compose -f docker/compose.yml up -d --build` - nginx на `127.0.0.1:8080`.
- Окружение разработки: `docker compose -f docker/compose.dev.yml up` - автоматическая перезагрузка на `127.0.0.1:4321`, `node_modules` в отдельном томе Docker.
- Браузерные тесты Playwright: `docker compose -f docker/compose.dev.yml run --rm playwright npx playwright test` - конфигурация в `playwright.config.cjs`, тесты в `tests/`.

## Правила

- Контент размещается только в `site.ru.json` и `site.en.json`; в компонентах текстов сайта нет. Компоненты получают словарь и код языка через пропсы, прямых импортов данных в них нет.
- Все стили находятся в `public/global.css`; новые правила добавляются в этот же файл, без библиотек стилей.
- Клиентский код пишется на чистом JavaScript и подключается непосредственно в `Base.astro`; для анимаций сторонние зависимости не используются.
- После изменения поведения страницы обязательна проверка: `npm run build` и `npm run preview`.
- Зависимости не добавляются без необходимости: Astro предоставляет всё необходимое через npm-модули.
- Файлы данных хранятся в UTF-8; после правки `site.ru.json` необходимо убедиться, что кириллица не повреждена.

## Коммиты

Формат — `type: description`. Тип и описание разделяются двоеточием и пробелом; скобки и область (scope) не используются.

```sh
fix: restore project focus and reveal animations
feat: add contacts section
chore: update astro
```

## Соглашения

- `.astro`-компоненты используют frontmatter на ES-модулях; интерфейсы Props, когда требуется, объявляются вручную.
- Анимации появления (`.reveal`) и прокрутки построены на CSS-переменной `--reveal-progress`, которую обновляет `Base.astro`; при правке стилей этот контракт сохраняется.
- В конце каждого файла — завершающий перевод строки: после последней строки стоит перенос. Сгенерированные каталоги `.astro/` и `dist/` исключены из репозитория через `.gitignore`.
- Форматирование кода: отступ — два пробела, одинарные кавычки, точки с запятой в конце выражений, как принято в Astro и JavaScript.
