# Фронтенд файлообменника

Next.js App Router, React, TypeScript и React Bootstrap.

## Запуск и проверка

```bash
npm ci
npm run dev
```

Страница: http://localhost:3000/test. Бэкенд должен быть доступен браузеру по адресу из `src/shared/api/config.ts` (по умолчанию `http://localhost:8000`).

```bash
npx tsc --noEmit --incremental false
npm run build
```

Для запуска всего приложения используйте Docker Compose из корня репозитория:

```bash
docker compose -f docker-compose.dev.yml up --build
```

## Структура

- `src/app` — маршруты и общий layout Next.js. `page.tsx` подключает экран.
- `src/screens/files` — экран файлов и алертов; `model/useFilesPage.ts` управляет загрузкой списков, ошибками, модальным окном и обновлением после загрузки файла. Название `screens` позволяет не занимать служебный каталог Next.js `pages`.
- `src/widgets` — таблицы файлов и алертов. Получают данные и состояние загрузки через props.
- `src/features/upload-file` — сценарий загрузки: HTTP-запрос в `api`, состояние формы и отправки в `model`, модальное окно в `ui`.
- `src/entities/file` и `src/entities/alert` — типы сущностей, запросы чтения и компоненты значков статуса/уровня.
- `src/shared/api` — общий адрес API и HTTP-клиент. Клиент сохраняет `FormData` без JSON-сериализации и не задаёт multipart boundary вручную; ошибки HTTP представлены `ApiError`.
- `src/shared/lib` — форматирование дат и размеров.

Импорты `@/…` ссылаются на `src`. Направление зависимостей: `app → screens → widgets/features → entities → shared`; верхний слой может обращаться к любому нижнему. Общие модули не импортируют экран или конкретные сценарии.

Списки загружаются при открытии страницы, по кнопке «Обновить» и после успешной загрузки файла. Polling и серверные уведомления пока не реализованы.

Типы TypeScript описывают контракт API, но не валидируют JSON во время выполнения. Неизвестные уровни и статусы отображаются нейтральным значком.
