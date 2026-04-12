# vk-ads-mcp — Development Plan

Goal: open-source, production-ready MCP server covering **full** VK Ads (myTarget v2) API surface for campaign management, creatives, audiences, statistics, and agency workflows.

---

## Phase 0 — Foundation ✅ (v0.1.0, this commit)

- Project scaffold (`pyproject.toml`, hatchling build, uv-friendly)
- `VKAdsClient` (async httpx, OAuth 2.0 Client + Agency Client Credentials, token refresh on 401)
- `FastMCP` server with stdio transport
- Config via `.env` (token OR client credentials)
- MIT license, `.gitignore`, README with auth instructions
- MVP tools (~17):
  - `auth_check`
  - Campaigns: list/get/create/update/set_status
  - Ad groups: list/get/update
  - Banners: list/get/update
  - Statistics: day/summary
  - Dictionaries: remarketing groups, packages, region search

**Exit criteria:** server launches, `auth_check` passes against a real account, `list_campaigns` returns data.

---

## Phase 1 — Testing & hardening (v0.2)

- [ ] `respx` unit tests for `VKAdsClient` (token refresh, error mapping, retries)
- [ ] `pytest` for each tool against mocked responses
- [ ] Integration smoke test via env `VK_ADS_TEST_TOKEN` (opt-in)
- [ ] Retries with exponential backoff on 429 / 5xx
- [ ] Rate-limit honoring (`X-RateLimit-*` headers if present)
- [ ] Structured logging with request IDs
- [ ] CI: GitHub Actions (lint + test on 3.10/3.11/3.12)

---

## Phase 2 — Creatives & assets (v0.3)

- [ ] `upload_image(path_or_url)` → `/api/v2/content/static.json`
- [ ] `upload_video(path_or_url)` → `/api/v2/content/video.json`
- [ ] `list_content(type)`
- [ ] `create_html5_creative(payload)`
- [ ] Banner creation: `create_banner(ad_group_id, creative, urls, textblocks)`
- [ ] `moderate_banner(banner_id)` — submit for moderation
- [ ] Link assets to banners (carousel / multiformat)

---

## Phase 3 — Audiences & targeting (v0.4)

- [ ] Remarketing groups: create/update/delete
- [ ] Remarketing **pixels**: CRUD + snippet retrieval
- [ ] **User list** upload (phone / email hash audiences) → `/api/v2/remarketing/users_lists.json`
- [ ] **Lookalike** audiences — create from source, status polling
- [ ] Segments from Metrika counters (linked)
- [ ] Interests / behaviour / geosegments catalogs
- [ ] Keyword / context targeting helpers

---

## Phase 4 — Feeds & dynamic ads (v0.5)

- [ ] Product feeds CRUD (`/api/v2/feeds.json`)
- [ ] Feed status, last-import diagnostics
- [ ] Dynamic product ad templates
- [ ] Shopping ads / catalog ads create + bind to feed

---

## Phase 5 — Lead forms, bids, budgets (v0.6)

- [ ] Lead forms CRUD + submissions export
- [ ] Bid strategies per ad group (CPC/CPM/CPA/auto)
- [ ] Budget distributor (daily caps, pacing)
- [ ] Package catalog helpers (ad format selection)

---

## Phase 6 — Agency & multi-client workflows (v0.7)

- [ ] List of managed clients (`/api/v2/agency/clients.json`)
- [ ] Create client, transfer budget, access management
- [ ] Cross-client reporting aggregator
- [ ] Active account switching tool (in-session)

---

## Phase 7 — Reporting superpowers (v0.8)

- [ ] `get_statistics_banner_breakdown(banner_id, by=['age','gender','region','placement'])`
- [ ] Async report jobs (long-range exports)
- [ ] Export to CSV / DataFrame-friendly JSON
- [ ] Period aggregators (MoM, WoW delta)
- [ ] Anomaly prompts (cost/CTR/CR spike detection helpers as resources, not LLM calls)

---

## Phase 8 — Distribution (v1.0)

- [ ] PyPI publish (`pip install vk-ads-mcp`)
- [ ] `uvx vk-ads-mcp` one-liner
- [ ] Docker image (`ghcr.io/lexamarketolog/vk-ads-mcp`)
- [ ] Listing on awesome-mcp-servers, Smithery, Glama.ai, LobeHub
- [ ] Examples folder: Claude Desktop, Cursor, Continue, Cody configs
- [ ] Russian + English docs

---

## Non-goals (for now)

- VK social API (posts, messages) — separate scope
- Ad rendering previews
- UI dashboard (MCP is headless by design)

---

## Open questions

1. **Rate limits:** VK Ads API limits per token — need empirical calibration.
2. **Webhooks:** API doesn't expose webhooks; polling only (affects audience/moderation status).
3. **Breaking changes:** myTarget → VK Ads migration still ongoing — monitor endpoint moves.

---

## File layout

```
vk-ads-mcp/
├── pyproject.toml
├── README.md
├── LICENSE
├── .env.example
├── docs/
│   └── PLAN.md           ← this file
├── src/vk_ads_mcp/
│   ├── __init__.py
│   ├── config.py         ← env loading
│   ├── client.py         ← VKAdsClient (httpx + OAuth)
│   └── server.py         ← FastMCP tools
└── tests/                ← pytest + respx (Phase 1)
```
