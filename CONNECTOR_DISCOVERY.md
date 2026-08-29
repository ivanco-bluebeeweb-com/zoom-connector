# Zoom Connector — Connector Discovery

## 1. Целевой сервис и источники
Zoom — видеоконференции/вебинары/чат/телефония. REST API v2, база `https://api.zoom.us/v2/`.

Источники (прочитаны 2026-08-29):
- developers.zoom.us/docs/api/ — обзор API, аутентификация, rate limits, pagination, webhooks
- developers.zoom.us/docs/internal-apps/s2s-oauth/ — Server-to-Server OAuth (account_credentials grant)
- developers.zoom.us/docs/integrations/oauth-scopes-overview/ — модель scopes (granular + classic)
- developers.zoom.us/docs/integrations/create/ — типы приложений (Server-to-Server vs General OAuth)

## 2. Карта возможностей
| Возможность | Ingress/Egress/Both | Комментарий |
|---|---|---|
| Meetings CRUD | Both | create/get/update/delete/list, recurring, occurrences |
| Meeting registrants | Both | для meetings с registration |
| Meeting polls | Both | |
| Webinars CRUD | Both | create/get/update/delete/list |
| Webinar registrants/panelists | Both | |
| Users management | Both | list/get/create/update/deactivate, license assignment |
| Cloud Recordings | Ingress (+ delete=Egress) | list/get/delete recordings, download URLs, settings |
| Reports (meeting/webinar/usage/telephone) | Ingress | участники, длительность, использование |
| Groups & Roles | Both | list groups/members, roles |
| Webhooks (event subscriptions) | Ingress | meeting.started/ended, recording.completed и т.д. |
| Dashboard metrics | Ingress | активные встречи (Business+ план) |
| Account settings | Both | |

## 3. Ярус 1 — Ключевые функции (P0)
- connect_zoom (S2S OAuth: account_id + client_id + client_secret → validate via /users/me)
- create/get/update/delete/list meetings
- list/get users
- list cloud recordings, get recording, delete recording
- create webhook subscription + signature verification
- get meeting/webinar participant report

## 4. Ярус 2 — Полное покрытие
| Возможность | Статус | Причина |
|---|---|---|
| Meetings CRUD + recurring + occurrences + registrants + polls | included | core P0/P1 |
| Webinars CRUD + registrants + panelists | included | явный запрос «максимум» |
| Users CRUD + licenses + settings | included | |
| Cloud recordings (list/get/delete/settings) | included | |
| Reports (meeting/webinar/usage/telephone) | included | |
| Groups & Roles | included | |
| Webhooks (create/list/delete + verify) | included | |
| Dashboard metrics | included | graceful degradation если план не Business+ |
| Chat channels/messages (Zoom Team Chat API) | deferred | отдельная API-поверхность, требует доп. scopes; следующий заход |
| Phone (Zoom Phone) | deferred | отдельный продукт/лицензия, не относится к video conferencing core |
| Rooms | not applicable | требует физическое оборудование, вне скоупа MCP-инструментов |

## 5. Ярус 3 — Value-add (наша сторона)
- audit_account: value-add отчёт — лицензии без использования 30+ дней, встречи без записи, вебинары с низкой явкой
- bulk_cancel_meetings / bulk_deactivate_users — обёртки над одиночными операциями
- get_meeting_attendance_report — объединяет participant report + registrant report в одну сводку

## 6. Решение по объёму
Пользователь прямым текстом сказал «делаю приложения ... максимальный функционал» применительно к этой волне разработки (см. серию прямых указаний «максимальный функционал, полный максимум» по другим коннекторам этой сессии — тот же стандарт применяется по инерции ко всей пачке Productivity & Collaboration). Выбран объём: Ярус 1 + Ярус 2 + Ярус 3 (максимум), без повторного вопроса, согласно исключению в CONNECTOR_DISCOVERY_STANDARD.md.

Авторизация: Server-to-Server OAuth (account_credentials grant) — account-level интеграция без user interaction, соответствует модели BYOK-коннекторов портфеля (аналог DataForSEO/Klaviyo, но с 3 полями: account_id + client_id + client_secret вместо одного API-ключа).
