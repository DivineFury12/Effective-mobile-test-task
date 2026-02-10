## Backend-сервис аутентификации и авторизации

Проект реализует собственную систему аутентификации и разграничения прав доступа на базе `FastAPI` и `PostgreSQL`.  
Приложение не использует встроенные механизмы авторизации «из коробки», а реализует свою модель ролей, ресурсов и правил доступа.

### Основные возможности

- **Регистрация пользователя**: имя, фамилия, email, пароль (с повтором).
- **Обновление профиля**: изменение ФИО и email.
- **Мягкое удаление пользователя**: выставление `is_active = False`, после чего пользователь не может залогиниться.
- **Login / Logout**:
  - вход по email + пароль;
  - выдача `JWT`‑токена и сохранение его в cookie `access_token` или использование в заголовке `Authorization: Bearer <token>`;
  - выход из системы с инвалидацией токена на клиенте.
- **Идентификация пользователя на каждом запросе** через кастомный middleware.
- **Система ролей и прав доступа**:
  - роли пользователей (админ, менеджер, пользователь, гость и т.п.);
  - бизнес‑объекты (ресурсы), к которым осуществляется доступ;
  - таблица правил, описывающая, какие действия может выполнять та или иная роль над конкретным ресурсом.
- **Админ‑API** для управления правами доступа и ресурсами.
- **Mock‑эндпоинты бизнес‑логики**, демонстрирующие работу системы прав.

---

## Технологии

- **Язык**: Python (см. требование в `pyproject.toml`, по умолчанию `>=3.13`).
- **Фреймворк**: `FastAPI`.
- **БД**: `PostgreSQL` (async доступ через `SQLAlchemy` + `asyncpg`).
- **Миграции/инициализация**: кастомный `setup` в `src.core.db.SetupDB` + заполнение тестовыми данными в `src.core.populate_db`.
- **Аутентификация**:
  - хеширование паролей через `bcrypt` / `passlib[bcrypt]`;
  - `JWT` через `python-jose`.
- **Тестирование**: `pytest`, `pytest-asyncio`, `pytest-cov`.

---

## Запуск проекта

### 1. Локальный запуск через Docker

Требования:

- установлен Docker и Docker Compose.

Шаги:

1. Скопировать `.env.template` в `.env` и при необходимости отредактировать значения:
   - `SECRET_KEY`, `ALGORITHM`, `TOKEN_EXPIRE_MINUTES`;
   - параметры доступа к БД (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`);
   - дефолтный администратор (`ADMIN_EMAIL`, `ADMIN_FULLNAME`, `ADMIN_PASSWORD`).
2. В корне проекта выполнить:

```bash
docker compose up --build
```

3. Приложение будет доступно по адресу:

```text
http://localhost:8080
```

4. Документация Swagger:

```text
http://localhost:8080/docs
```

При старте приложения выполняется `lifespan`‑хука в `src.main:lifespan`, который вызывает  
`src.core.populate_db.init_admin_and_test_data()` и создает администратора и тестовые данные (пользователи, ресурсы, права).

### 2. Запуск без Docker (опционально)

1. Поднять PostgreSQL и создать БД (значения взять из `.env.template`).
2. Установить зависимости с помощью `uv` (рекомендуется, так как в репозитории есть `uv.lock`):

```bash
uv sync
```

3. Экспортировать переменные окружения из `.env` (или использовать `pydantic-settings` по умолчанию).
4. Запустить сервер:

```bash
uvicorn src.main:app --reload
```

---

## Архитектура и структура проекта

Основные модули:

- `src/main.py` — создание экземпляра `FastAPI`, регистрация роутеров, middleware и инициализация данных.
- `src/core/db.py` — конфигурация подключения к БД, `AsyncSession`, базовая модель `Base`, вспомогательный класс `SetupDB`.
- `src/core/config.py` — чтение настроек из окружения (`SECRET_KEY`, БД и т.д.).
- `src/core/middleware.py` — middleware аутентификации по JWT и привязка пользователя к запросу.
- `src/models/user_models.py` — модель пользователя.
- `src/models/permission_models.py` — модели бизнес‑объектов, привязок эндпоинтов и правил доступа.
- `src/api/auth/router.py` — эндпоинты аутентификации (регистрация, login, logout).
- `src/api/users/router.py` — CRUD‑операции над пользователем (обновление профиля, получение информации, мягкое удаление).
- `src/api/permissions/router.py` — управление правами и ресурсами (в т.ч. через админ‑ролль).
- `src/api/admin/router.py` — административные операции.
- `src/api/businness_logic/router.py` — mock‑эндпоинты бизнес‑логики, защищенные системой прав.
- `src/services/auth_service.py` — служебная логика аутентификации (работа с паролями и токенами).
- `src/dao/*` — слой доступа к данным (пользователи, права, mock‑данные).
- `src/schemas/*` — Pydantic‑схемы запросов/ответов и перечисления (в т.ч. `Role`).

---

## Модель данных для аутентификации

### Пользователь (`User`)

Модель описана в `src.models.user_models.User` и содержит:

- `id: UUID` — первичный ключ.
- `email: str` — уникальный email, логин пользователя.
- `password: str` — хеш пароля (хранится в БД только в зашифрованном виде).
- `name: str` — имя.
- `surname: str` — фамилия.
- `role: Role` — роль пользователя (`ADMIN`, `MANAGER`, `USER`, `GUEST` и т.п. — перечисление в `src.schemas.auth_schemas.Role`).
- `is_active: bool` — флаг активности учётной записи (для мягкого удаления).

При регистрации:

- пароль шифруется через `bcrypt` (`passlib[bcrypt]`);
- создается запись в таблице `users`;
- по email обеспечивается уникальность.

При удалении пользователя:

- не выполняется физическое удаление записи;
- выставляется `is_active = False`;
- middleware запрещает аутентификацию такого пользователя и возвращает `401`.

---

## Таблицы базы данных

В проекте используются следующие основные таблицы (часть создаётся автоматически из моделей `SQLAlchemy`):

- **`users`** (`src.models.user_models.User`):
  - id, email, password, name, surname, role, is_active;
  - служебные поля `created_at`, `updated_at` (наследуются от `src.core.db.Base`).
- **`business_elements`** (`src.models.permission_models.ProtectedResource`):
  - описывает бизнес‑ресурсы (пользователи, товары, заказы, права и т.д.);
  - поля id, name, description + связи с `endpoint_mappings` и `role_permissions`.
- **`endpointmappings`** (`src.models.permission_models.EndpointMapping`):
  - привязка HTTP‑методов и путей к бизнес‑элементам;
  - поля business_element_id, http_method, path_pattern, required_action, requires_ownership, description;
  - уникальный индекс по паре (`http_method`, `path_pattern`).
- **`rolepermissions`** (`src.models.permission_models.RolePermission`):
  - правила доступа ролей к бизнес‑элементам;
  - поля role, business_element_id и набор булевых флагов (`read_permission`, `read_all_permission`, `create_permission`, `update_permission`, `update_all_permission`, `delete_permission`, `delete_all_permission`);
  - уникальный индекс по паре (`role`, `business_element_id`).

Все таблицы наследуются от базового класса `Base` (`src.core.db.Base`), который добавляет:

- единый шаблон имени таблиц (`<имя_класса> + 's'`);
- поля аудита `created_at` и `updated_at`.

---

## Схема разграничения прав доступа

В терминах ТЗ:

- **roles** — роли пользователей;
- **business_elements** — бизнес‑объекты (ресурсы), к которым идет доступ;
- **access_roles_rules** — правила доступа ролей к объектам.

В проекте это реализовано следующими моделями (`src.models.permission_models`):

### 1. Роли пользователей

Роли описаны enum‑ом `Role` в `src.schemas.auth_schemas` и используются:

- в `src.models.user_models.User.role` — роль конкретного пользователя;
- в `src.models.permission_models.RolePermission.role` — роль, для которой задаются права.

Примеры ролей:

- администратор (`ADMIN`);
- менеджер (`MANAGER`);
- обычный пользователь (`USER`);
- гость (`GUEST`).

### 2. Бизнес‑объекты (`ProtectedResource` / `business_elements`)

Класс `ProtectedResource`:

- таблица: `business_elements`;
- поля:
  - `id: UUID` — идентификатор ресурса;
  - `name: str` — уникальное имя ресурса (например, `users`, `orders`, `products`, `permissions`);
  - `description: str | None` — человекочитаемое описание.
- связи:
  - `endpoint_mappings: list[EndpointMapping]` — список эндпоинтов, относящихся к ресурсу;
  - `role_permissions: list[RolePermission]` — список правил доступа для разных ролей.

### 3. Эндпоинты и действия (`EndpointMapping`)

Таблица для привязки HTTP‑методов и URL к бизнес‑объектам:

- поля:
  - `business_element_id` — внешний ключ на `business_elements.id`;
  - `http_method: HTTPMethodEnum` — `GET`, `POST`, `PUT`, `DELETE`, `PATCH`;
  - `path_pattern: str` — шаблон пути (например, `/users`, `/users/{id}`, `/orders`);
  - `required_action: PermissionActionEnum` — действие, требуемое для доступа:
    - `READ`, `READ_ALL`, `CREATE`, `UPDATE`, `UPDATE_ALL`, `DELETE`, `DELETE_ALL`;
  - `requires_ownership: bool` — флаг, что действие разрешено только над объектами, принадлежащими пользователю (owner‑логика);
  - `description: str | None` — опциональное описание.

Эта таблица отвечает за связь между уровнем HTTP (конкретный эндпоинт) и абстрактным бизнес‑объектом/действием.

### 4. Правила доступа ролей (`RolePermission`, аналог `access_roles_rules`)

Класс `RolePermission`:

- поля:
  - `role: Role` — роль пользователя;
  - `business_element_id` — внешний ключ на `business_elements.id`;
  - набор булевых полей:
    - `read_permission`;
    - `read_all_permission`;
    - `create_permission`;
    - `update_permission`;
    - `update_all_permission`;
    - `delete_permission`;
    - `delete_all_permission`.

Фактически это прямая реализация предлагаемой в ТЗ таблицы `access_roles_rules`:

- каждая запись описывает, что может делать определённая роль с определённым бизнес‑объектом;
- для массовых операций используются флаги `_all_permission`, для операций только со «своими» объектами — флаги без `_all`.

---

## Как работает проверка доступа (401 / 403)

Проверка прав реализована на двух уровнях:

1. **Аутентификация** — определение залогиненного пользователя.
2. **Авторизация** — проверка, есть ли у этого пользователя права на конкретный ресурс и действие.

### 1. Аутентификация (middleware)

Файл: `src.core.middleware.DBAuthMiddleware`.

Логика:

- список публичных эндпоинтов (`/auth/login`, `/auth/register`, `/auth/logout`, `/docs`, `/openapi.json`, статика Swagger) пропускается без проверки;
- для остальных запросов:
  - из запроса извлекается JWT‑токен:
    - сначала из cookie `access_token`;
    - затем из заголовка `Authorization: Bearer <token>`;
  - если токена нет — возвращается **401 Not authenticated**;
  - токен декодируется через `jose.jwt.decode` с использованием `SECRET_KEY` и `ALGORITHM` из конфигурации;
  - проверяется срок действия `exp`:
    - если токен истек — **401 Token expired**;
  - извлекается `sub` (идентификатор пользователя), приводится к `UUID`;
  - через `UsersDAO` ищется пользователь в БД:
    - если не найден или `is_active == False` — **401**;
  - найденный пользователь сохраняется в `request.state.user`, после чего запрос продолжает выполнение.

Таким образом, если по входящему запросу невозможно определить залогиненного пользователя, возвращается **401**, как указано в ТЗ.

### 2. Авторизация (право на ресурс)

Проверка прав реализуется на уровне бизнес‑логики и слоя доступа к данным для защищённых эндпоинтов:

- для каждого защищённого эндпоинта в таблице `EndpointMapping` задаются:
  - HTTP‑метод;
  - `path_pattern`;
  - требуемое действие (`required_action`);
  - флаг `requires_ownership` (если доступ разрешен только к своим объектам).
- при запросе:
  - по HTTP‑методу и реальному пути (с учётом шаблонов) находится соответствующая запись `EndpointMapping`;
  - по `business_element_id` и `role` пользователя находятся правила `RolePermission`;
  - проверяется нужный флаг разрешения (`read_permission`, `create_permission` и т.п.);
  - если установлен `_all_permission`, доступ ко всем объектам данного ресурса;
  - если установлен флаг без `_all`, проверяется, принадлежит ли объект текущему пользователю (owner‑логика).

Если подходящего правила нет или нужный флаг равен `False`, возвращается **403 Forbidden**, как требуется в ТЗ.

---

## Эндпоинты и их назначение (кратко)

Ниже приведено краткое описание основных групп эндпоинтов (точные схемы и модели можно посмотреть в Swagger `/docs`).

### Auth (`/auth`)

- `POST /auth/register` — регистрация нового пользователя.
- `POST /auth/login` — вход в систему, выдача JWT‑токена.
- `POST /auth/logout` — выход из системы (очистка cookie, деактивация сессии на клиенте).

### Пользователи (`/users`)

- `GET /users/me` — получить текущего пользователя.
- `PUT /users/me` — обновить профиль (ФИО, email).
- `DELETE /users/me` — мягкое удаление: `is_active=False`, после чего login невозможен.

Доступ к этим эндпоинтам регулируется через `RolePermission` и `EndpointMapping`, что позволяет, например, администратору управлять другими пользователями.

### Права и ресурсы (`/permissions`, `/admin`)

- CRUD над `business_elements` (ресурсами).
- CRUD над `endpoint_mappings` (привязка эндпоинтов к ресурсам и действиям).
- CRUD над `role_permissions` (установка прав ролей к ресурсам).

Доступ к этим эндпоинтам ограничен ролями с административными правами (например, `ADMIN`).

### Mock‑бизнес‑логика (`/api/v1/mock`)

В проекте mock‑эндпоинты сгруппированы в роутере `src.api.businness_logic.router` с префиксом:

- `prefix="/api/v1/mock"`

Основные группы эндпоинтов:

- **Продукты**:
  - `POST /api/v1/mock/products` — создать продукт (требуется аутентификация);
  - `GET /api/v1/mock/products` — получить все продукты;
  - `GET /api/v1/mock/products/my` — получить продукты текущего пользователя (по `owner_id`);
  - `GET /api/v1/mock/products/{product_id}` — получить продукт по ID;
  - `PUT /api/v1/mock/products/{product_id}` — обновить продукт (может только владелец или админ);
  - `DELETE /api/v1/mock/products/{product_id}` — удалить продукт (может только владелец).
- **Заказы**:
  - `POST /api/v1/mock/orders` — создать заказ на продукт;
  - `GET /api/v1/mock/orders` — получить все заказы;
  - `GET /api/v1/mock/orders/my` — получить заказы текущего пользователя;
  - `GET /api/v1/mock/orders/{order_id}` — получить заказ по ID;
  - `PUT /api/v1/mock/orders/{order_id}` — обновить заказ (только владелец);
  - `DELETE /api/v1/mock/orders/{order_id}` — удалить заказ (только владелец).

Все mock‑данные берутся из `src.dao.mock_data`.  
Если пользователь не аутентифицирован или не обладает достаточными правами (например, пытается изменить чужой объект), эндпоинты возвращают ошибки **401** или **403**.

---

## Тестирование

В проекте присутствует набор тестов в каталоге `tests`:

- `test_auth.py` — сценарии регистрации, логина, логаута и работы JWT.
- `test_permissions.py` — проверка правил доступа и статусов `403`.
- `test_middleware.py` — проверка работы middleware (получение токена, 401/403).
- `test_mock_products.py`, `test_mock_orders.py` — проверки mock‑эндпоинтов бизнес‑логики.
- `test_integration.py`, `test_isolation.py`, `test_debug.py`, `test_logout_simple.py` — дополнительные интеграционные и изолированные проверки.

Запуск тестов:

```bash
pytest
```

При необходимости можно добавить `-vv` и `--cov` для более подробного вывода и покрытия.

---


