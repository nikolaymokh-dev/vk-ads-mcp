# Синхронизация с upstream

Этот форк хранит собственный хардениг поверх [lexamarketolog/vk-ads-mcp](https://github.com/lexamarketolog/vk-ads-mcp). При появлении новых коммитов в upstream необходимо их проверить и вмержить вручную — **никогда не вслепую**.

## Процедура re-sync

```bash
# Добавить upstream один раз (если ещё не добавлен)
git remote add upstream https://github.com/lexamarketolog/vk-ads-mcp.git

# Получить свежие коммиты
git fetch upstream

# Посмотреть, что изменилось — ЧИТАТЬ КАЖДЫЙ КОММИТ
# Это сторонний код с прямым доступом к рекламному бюджету.
git log --oneline HEAD..upstream/main

# Мержим после ревью
git merge upstream/main
# При конфликте — переприменить хардениг:
#   security.py, config.py (VK_ADS_ALLOW_BASE_URL_OVERRIDE), server.py (write_tool)
# Убедитесь, что ваши защитные изменения не затёрты.

# Прогнать тесты — всё должно быть зелёным, включая security и write-gate
uv run pytest -q

# Поднять тег; партнёры подтянут @vX.Y.Z
git tag v<новая_версия>
```

## Что проверять в каждом upstream-коммите

- Новые `os.getenv` / `open()` / `subprocess` / сетевые вызовы — потенциально небезопасные операции.
- Изменения в `server.py` — не появился ли новый инструмент, который должен быть за `@write_tool`, но зарегистрирован напрямую через `@mcp.tool()`.
- Изменения в `client.py` — проверить, что `follow_redirects` не включён, base_url не подменяется.
- Обновления зависимостей (`pyproject.toml`, `uv.lock`) — проверить changelog зависимостей на уязвимости.

## Правило

**Никогда не мерджить upstream вслепую.** Код из upstream выполняется с теми же привилегиями, что и ваш, и имеет доступ к токенам и рекламному бюджету всех партнёров, использующих этот сервер.
