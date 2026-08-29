# Zoom Connector — UI Component Plan

Источник: `UI_COMPONENT_VOCABULARY.md` (строго примитивы `imperal_sdk.ui`). Правила
§5 применены: без `Card` в сайдбаре, ровно одна кнопка "App settings" в самом низу
сайдбара, лейбл + контекстный placeholder на каждом инпуте, форма растянута на всю
ширину сайдбара, поля растянуты на всю ширину формы, никаких инструкций, дублирующих
модалку кнопки.

## §0. Разница с реализацией сейчас
`panels.py` уже написан ДО этого документа (нарушение процесса — правило требует
писать план раньше). План ниже описывает целевое состояние; `panels.py` должен быть
сверен и приведён в соответствие сразу после записи этого файла (см. правки ниже).

## 1. Left sidebar (`slot="left"`)
- Не подключено:
  - `ui.Stack(direction="v", gap=2, align="stretch")`
    - `ui.Text("Connect Zoom", variant="subtitle")`
    - `ui.Text("Create a Server-to-Server OAuth app...", variant="caption")`
    - `ui.Link(label="Open marketplace.zoom.us", href=...)`
    - `ui.Form(action="connect_zoom", submit_label="Verify and connect", full_width=True)`
      containing `ui.Stack(direction="v", gap=3, align="stretch")` of:
      - `ui.Text("Account ID", variant="caption")` + `ui.Input(param_name="account_id", placeholder="e.g. Ab12CdEfGhIjKlMnOp")`
      - `ui.Text("Client ID", variant="caption")` + `ui.Input(param_name="client_id", placeholder="e.g. qRsTuVwXyZ0123456789")`
      - `ui.Text("Client Secret", variant="caption")` + `ui.Password(param_name="client_secret", placeholder="Paste your Client Secret")`
- Подключено:
  - `ui.Text("Zoom", variant="subtitle")`, `ui.Text("Connected — <email>", variant="caption")`
  - `ui.Button("Disconnect", variant="danger", size="sm", on_click=ui.Call("disconnect_zoom"))`
- `ui.Divider()`
- Ровно одна `ui.Button("App settings", variant="secondary", full_width=True, on_click=ui.Call("__panel__zoom_settings"))` как ПОСЛЕДНИЙ элемент — никаких инструкций по кнопке дублирующихся тут (инструкция живёт в модалке `__panel__zoom_settings`, не в сайдбаре).

## 2. Center slot (`slot="center"`) — post-connect dashboard
- Подключено: `ui.Stack` с `ui.Stat`/`ui.Stats` (ближайшие встречи сегодня, активные
  пользователи, записи за последние 7 дней) + `ui.List` из ближайших встреч
  (`ui.ListItem(title=topic, subtitle=start_time, on_click=ui.Call("__panel__meeting_detail", meeting_id=...))`).
- Не подключено: `ui.Empty(message="Connect your Zoom account to see upcoming meetings.", action=ui.Call("__panel__connect"))`.

## 3. App settings modal (`__panel__zoom_settings`)
- `ui.Dialog` или center overlay с полным объяснением Server-to-Server OAuth,
  ссылкой на marketplace.zoom.us, кнопкой Disconnect (с `ui.Dialog` confirm перед
  реальным disconnect — деструктивное действие).
