# vk-ads-mcp

MCP (Model Context Protocol) server for **VK Ads** (ads.vk.com / myTarget API v2).

Manage campaigns, ad groups, banners and fetch statistics directly from Claude Desktop, Claude Code, Cursor, or any MCP-compatible client.

> **Status:** v0.4-dev — **55 tools**, 56 tests. Covers ad plans (UI top-level), campaigns, ad groups, banners, content upload, statistics (daily / summary / breakdown / async), remarketing (groups / pixels / users lists / lookalikes), product feeds, agency, token management (revoke + on-disk cache). Verified live against a real account. Roadmap in [`docs/PLAN.md`](docs/PLAN.md).

## VK Ads API terminology (important!)

The API uses legacy myTarget names. In the **new VK Ads UI** at `ads.vk.com`:

| UI term | API term | MCP tools |
|---|---|---|
| **Кампания** (top-level) | `ad_plan` | `list_ad_plans`, `create_ad_plan`, ... |
| **Группа объявлений** | `campaign` | `list_campaigns`, `create_campaign`, ... |
| **Объявление** | `banner` | `list_banners`, `create_banner`, ... |

**⚠ Gotcha:** a `campaign` without `ad_plan_id` is created successfully but becomes an **orphan** — invisible in the new UI. Always create via `create_ad_plan` with a nested `campaigns: [...]` array (the API requires this atomically) or attach via `ad_plan_id` on existing plans.

---

## Features (49 tools)

- **Auth / account** — `auth_check`, `get_account_info`
- **Campaigns** — list / get / create / update / set_status / delete
- **Ad groups** — list / get / create / update / delete
- **Banners** — list / get / create / update / moderate / delete
- **Content** — `upload_image`, `upload_video`, `list_content`
- **Statistics** — `get_statistics_day`, `get_statistics_summary`, `get_statistics_breakdown` (by age/gender/region/placement/os/device_type), `create_async_report`, `get_async_report`
- **Remarketing groups** — list / create / update / delete
- **Pixels** — `list_remarketing_pixels`, `create_remarketing_pixel`, `delete_remarketing_pixel`
- **Custom audiences** (hashed emails/phones) — `list_users_lists`, `create_users_list`, `upload_users_list_items`, `delete_users_list`
- **Lookalikes** — `create_lookalike`, `get_lookalike`
- **Product feeds** (dynamic ads) — list / create / update / delete
- **Agency** — `list_agency_clients`, `create_agency_client`
- **Dictionaries** — `list_packages`, `search_regions`, `get_dictionary` (generic)

---

## Install

```bash
# Clone
git clone https://github.com/lexamarketolog/vk-ads-mcp.git
cd vk-ads-mcp

# With uv (recommended)
uv sync

# Or with pip
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e .
```

---

## Getting VK Ads API access

VK Ads uses the **myTarget API v2** under the hood. You need an **access token**. Three auth options are supported:

### Option A — Existing access token (easiest)

1. Go to <https://ads.vk.com/> → **Настройки профиля** → **Получить токен / API**.
2. Copy the token.
3. Put it into `.env`:

   ```env
   VK_ADS_ACCESS_TOKEN=eyJ0...
   ```

### Option B — OAuth 2.0 Client Credentials (server fetches tokens itself)

Use this if your app is registered at VK for App-to-API access.

1. Register an app at <https://target.vk.ru/> → **API** → **Приложения** → **Создать**.
2. Wait for moderation approval.
3. Copy `client_id` and `client_secret`:

   ```env
   VK_ADS_CLIENT_ID=12345
   VK_ADS_CLIENT_SECRET=abcdef...
   ```

The server will POST `/api/v2/oauth2/token.json` with `grant_type=client_credentials` automatically (and refresh on `401`).

### Option C — Agency access to a client account

Extend Option B with the client's username:

```env
VK_ADS_AGENCY_CLIENT_NAME=client_login
```

The server switches to `grant_type=agency_client_credentials`.

**Token lifetime:** default 24h. Pass `scope=offline` in manual token requests for a long-lived token. (Official docs: <https://target.vk.ru/help/advertisers/api_authorization/en>.)

---

## Usage

### Claude Desktop / Claude Code

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (Claude Desktop) or your MCP settings:

```json
{
  "mcpServers": {
    "vk-ads": {
      "command": "uvx",
      "args": ["--from", "/absolute/path/to/vk-ads-mcp", "vk-ads-mcp"],
      "env": {
        "VK_ADS_ACCESS_TOKEN": "eyJ0..."
      }
    }
  }
}
```

Or, if installed into the active venv:

```json
{
  "mcpServers": {
    "vk-ads": {
      "command": "vk-ads-mcp",
      "env": { "VK_ADS_ACCESS_TOKEN": "eyJ0..." }
    }
  }
}
```

### Dev / stdio test

```bash
uv run vk-ads-mcp            # runs stdio MCP server
uv run mcp dev src/vk_ads_mcp/server.py  # MCP inspector
```

---

## Environment variables

See [`.env.example`](.env.example) for the full list.

| Var | Required | Default | Purpose |
|-----|----------|---------|---------|
| `VK_ADS_ACCESS_TOKEN` | one of A/B | — | Ready-made bearer token |
| `VK_ADS_CLIENT_ID` / `_SECRET` | one of A/B | — | OAuth client creds |
| `VK_ADS_AGENCY_CLIENT_NAME` | optional | — | Agency-on-behalf-of flag |
| `VK_ADS_BASE_URL` | no | `https://ads.vk.com` | API base |
| `VK_ADS_TIMEOUT` | no | `30` | HTTP timeout (s) |
| `VK_ADS_LOG_LEVEL` | no | `INFO` | Log level |

---

## Roadmap

See [`docs/PLAN.md`](docs/PLAN.md). Upcoming: retargeting audiences (create / lookalike), creatives upload, moderation, pixels, feeds, lead forms, bid management.

## Contributing

PRs welcome. Open an issue to discuss larger changes first.

## License

MIT — see [`LICENSE`](LICENSE).

## Disclaimer

Not affiliated with VK or myTarget. Use at your own risk; respect API rate limits and platform policies.
