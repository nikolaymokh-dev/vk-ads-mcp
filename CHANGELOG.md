# Changelog

Изменения этого форка относительно upstream
[lexamarketolog/vk-ads-mcp](https://github.com/lexamarketolog/vk-ads-mcp).
Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/).

## [0.1.1] — 2026-08-04

### Исправлено

- **Пин `mcp[cli]<2`.** Вышедший MCP Python SDK 2.0 переименовал
  `mcp.server.fastmcp` → `mcp.server.mcpserver`, из-за чего любая свежая
  установка (`uvx`, пересборка venv) роняла сервер на импорте с
  `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`. Зависимость была
  объявлена как `>=1.2.0` без верхней границы — резолвер тянул 2.0.

## [0.1.0] — 2026-06-21 (hardened fork baseline)

Базовый форк взят с upstream-коммита `6b8f0c8` (55 инструментов). Ниже — всё,
что добавлено/изменено в форке поверх оригинала.

### Безопасность (главное, ради чего форк)

- **Read-only по умолчанию (write-gate).** 31 мутирующий инструмент
  (`create_*`/`update_*`/`delete_*`/`set_*`/`upload_*`/`moderate_banner`/`revoke_token`)
  регистрируется только при `VK_ADS_ENABLE_WRITES=true`. Без флага сервер отдаёт
  24 read-инструмента — нельзя случайно изменить кампанию или потратить бюджет.
- **Защита upload от SSRF.** `upload_image`/`upload_video` больше не качают
  произвольный URL: хост резолвится и блокируется, если указывает на непубличный
  адрес (loopback `127.0.0.0/8`, RFC1918, link-local `169.254.0.0/16` вкл.
  cloud-metadata `169.254.169.254`, CGNAT `100.64.0.0/10`, multicast, reserved).
  Редиректы отключены (`follow_redirects=False`).
- **Защита от чтения произвольных файлов.** Локальная загрузка для upload выключена,
  пока не задан `VK_ADS_ALLOW_LOCAL_UPLOAD=<dir>`; путь обязан оставаться внутри
  этого каталога (проверка path-traversal). Раньше можно было скормить, например,
  `~/.ssh/id_rsa`.
- **Lock базового URL.** `base_url` зафиксирован на `https://ads.vk.com`; переопределение
  `VK_ADS_BASE_URL` работает только при `VK_ADS_ALLOW_BASE_URL_OVERRIDE=true`
  (для sandbox). Закрывает подмену адреса API через окружение.
- **Защита от path-traversal в путях запросов.** Пользовательские значения,
  подставляемые в URL-путь (`name` в `get_dictionary`; `entity`/`group_by` в
  статистике), валидируются — нельзя увести запрос на чужой эндпоинт ads.vk.com.

### Исправления

- `upload_video` приведён к симметрии с `upload_image`: добавлен обработчик
  `VKAdsError`, возвращающий структурированную ошибку `{status, url}` вместо строки.

### Дистрибуция и сопровождение

- Установка одной командой через `uvx --from git+...@v0.1.0` (как в исходнике, но из
  этого репозитория и по фиксированному тегу — воспроизводимо).
- Полностью запинённое дерево зависимостей (`uv.lock`).
- CI на GitHub Actions: `ruff` + `pytest` на push/PR.
- Документация: [docs/SETUP.md](docs/SETUP.md) (получение API-доступа в кабинете),
  [docs/SECURITY.md](docs/SECURITY.md) (модель угроз и что защищено),
  [SYNC.md](SYNC.md) (безопасный ре-синк с upstream), [NOTICE](NOTICE) (атрибуция MIT).
- Тесты безопасности: SSRF/LFI-гарды, write-gate (subprocess-изоляция), lock base_url,
  path-traversal — всего 89 тестов.

### Без изменений

- Набор и поведение самих инструментов VK Ads API (когда они включены) — как в upstream.
- Кэш OAuth-токена в `~/.cache/vk-ads-mcp/` с правами `0600` — как в upstream.

[0.1.0]: https://github.com/nikolaymokh-dev/vk-ads-mcp/releases/tag/v0.1.0
