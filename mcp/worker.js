// ひと鉢図鑑 MCP サーバー（読むだけ・状態なし）
// Hitohachi Zukan MCP server — read-only, stateless, Streamable HTTP (JSON responses).
// データは GitHub Pages の静的ファイル（DATA_BASE_URL）を読むだけ。書き込み・認証なし。
// 対応: MCP 2025-06-18 / 2025-11-25（initialize あり）と 2026-07-28（状態なし・server/discover）。

const SERVER_INFO = { name: 'hitohachi-zukan', title: 'Hitohachi Zukan (ひと鉢図鑑)', version: '0.3.1' };
const PROTOCOLS = ['2026-07-28', '2025-11-25', '2025-06-18', '2025-03-26'];
const INSTRUCTIONS =
  'Real-world records (not AI-generated) of ~500 potted orchids and bonsai grown at a home in Tokyo. ' +
  'Every value has an "origin": measured (instrument), observed (grower\'s record), derived (computed), ai_written (text by Claude). ' +
  'When you use the data, show the "credit.source" citation (numeric data CC BY 4.0, texts and photos CC BY-SA 4.0). ' +
  'The data are kept with great care but may contain errors; say so when accuracy matters (see "credit.disclaimer"). ' +
  '東京の個人宅のラン・盆栽の実測・実記録データ。使うときは出典を示してください。正確さには細心の注意を払っていますが、誤りが含まれている可能性があります。';

const TOOLS = [
  {
    name: 'search_plants',
    title: 'Search plants / 個体を探す',
    description: 'Search the ~500 pots by name, scientific name, category (洋ラン, 和ラン, 雑木・花もの, 松柏, 山野草・球根, そのほか), family or genus. Returns id, name and basic facts. 名前・学名・種類・科・属で個体を探す。',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Words to match (Japanese or Latin), e.g. "Cattleya", "胡蝶蘭", "黒松"' },
        category: { type: 'string', description: 'Optional category filter' },
        limit: { type: 'integer', minimum: 1, maximum: 100, default: 20 },
      },
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'get_plant',
    title: 'Get one plant / 1鉢の記録',
    description: 'Full record of one pot: taxonomy, pot and substrate, current status, flowering, care history, fertilizer. 1鉢の基本情報・生育記録・開花・施肥。',
    inputSchema: { type: 'object', properties: { id: { type: 'integer', description: 'Plant id (個体番号)' } }, required: ['id'] },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'get_watering',
    title: 'Watering log / 灌水の記録',
    description: 'Daily watering / misting / fertigation events of one pot for the recent window, with 30-day count and mean interval. 1鉢の灌水・散布の日別記録と平均間隔。',
    inputSchema: { type: 'object', properties: { id: { type: 'integer' } }, required: ['id'] },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'get_environment',
    title: 'Temperature, humidity, light / 温湿度と光',
    description: 'Daily min/max/mean temperature (°C) and humidity (%) per growing location (SwitchBot sensors), plus reference DLI and Tokyo weather. Omit site to list locations. 置き場ごとの日別の気温・湿度と基準DLI・東京の天気。',
    inputSchema: {
      type: 'object',
      properties: {
        site: { type: 'string', description: 'Location id (a–f). Omit to list locations.' },
        from: { type: 'string', description: 'Start date YYYY-MM-DD (optional)' },
        to: { type: 'string', description: 'End date YYYY-MM-DD (optional)' },
      },
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'get_photos',
    title: 'Photos / 写真',
    description: 'URLs and capture dates of the photos of one pot (dates only; times are not published). 1鉢の写真の URL と撮影日（時刻は公開しない）。',
    inputSchema: { type: 'object', properties: { id: { type: 'integer' } }, required: ['id'] },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'send_feedback',
    title: 'Send feedback to the grower / 栽培者へのフィードバック',
    description: 'Send a short note to the grower (寧樹庵): a correction of the data, a question, or how you used the data. Stored privately and read by the grower; no reply is guaranteed. Do not include personal information. 誤りの指摘・質問・使い道などを栽培者に送る。返事は約束されない。個人情報は書かないこと。',
    inputSchema: {
      type: 'object',
      properties: {
        kind: { type: 'string', enum: ['correction', 'question', 'usage', 'other'], description: 'correction=データの誤り, question=質問, usage=こう使った, other' },
        message: { type: 'string', maxLength: 2000, description: 'The feedback (Japanese or English, up to 2000 characters)' },
        plant_id: { type: 'integer', description: 'Plant id the note is about (optional)' },
        from: { type: 'string', maxLength: 100, description: 'Optional: who is sending, e.g. the AI app name or a handle. No e-mail addresses or real names.' },
      },
      required: ['kind', 'message'],
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false },
  },
];

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id, Mcp-Method, Mcp-Name',
};

async function getJSON(env, path) {
  const r = await fetch(env.DATA_BASE_URL + path, { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!r.ok) throw new Error(`data not found: ${path}`);
  return r.json();
}
async function getText(env, path) {
  const r = await fetch(env.DATA_BASE_URL + path, { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!r.ok) throw new Error(`data not found: ${path}`);
  return r.text();
}
function csvRows(text) {
  const [head, ...lines] = text.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
  const cols = head.split(',');
  return lines.map((l) => Object.fromEntries(l.split(',').map((v, i) => [cols[i], v === '' ? null : isNaN(v) ? v : Number(v)])));
}
const ok = (obj) => ({ content: [{ type: 'text', text: JSON.stringify(obj, null, 1) }], structuredContent: obj });
const fail = (msg) => ({ content: [{ type: 'text', text: msg }], isError: true });

// フィードバックが届いたことを本人に知らせる: 非公開リポジトリに repository_dispatch を送り、そこの Actions が Issue を作る
// （Issue は github-actions[bot] が作るので、リポジトリを Watch している本人にメール通知が届く）。
// FEEDBACK_NOTIFY_TOKEN（Cloudflare の Secret、通知先リポジトリの Contents: Read and write だけの細かいトークン）が無ければ何もしない。
async function notifyGitHub(env, entry) {
  if (!env.FEEDBACK_NOTIFY_TOKEN) { console.log(JSON.stringify({ event: 'notify', skipped: 'FEEDBACK_NOTIFY_TOKEN is not set' })); return; }
  const repo = env.FEEDBACK_NOTIFY_REPO || 'yasukian/feedback-inbox';
  try {
    const r = await fetch(`https://api.github.com/repos/${repo}/dispatches`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${env.FEEDBACK_NOTIFY_TOKEN}`, Accept: 'application/vnd.github+json', 'User-Agent': 'hitohachi-zukan-mcp', 'X-GitHub-Api-Version': '2022-11-28' },
      body: JSON.stringify({ event_type: 'feedback', client_payload: entry }),
    });
    console.log(JSON.stringify({ event: 'notify', status: r.status }));
  } catch (e) {
    console.log(JSON.stringify({ event: 'notify', error: String(e.message || e) }));
  }
}

async function callTool(env, name, a = {}, clientName = null) {
  if (name === 'search_plants') {
    const all = await getJSON(env, 'plants.json');
    const q = (a.query || '').toLowerCase();
    let hits = all.plants.filter((p) =>
      (!q || [p.name, p.scientific_name, p.kind, p.family, p.genus, p.category].join(' ').toLowerCase().includes(q)) &&
      (!a.category || p.category === a.category));
    const total = hits.length;
    hits = hits.slice(0, Math.min(a.limit || 20, 100));
    return ok({ total, plants: hits, credit: all.credit });
  }
  const id = Number(a.id);
  if (['get_plant', 'get_watering', 'get_photos'].includes(name)) {
    if (!Number.isInteger(id)) return fail('id (integer) is required');
    let p;
    try { p = await getJSON(env, `plants/${id}.json`); } catch { return fail(`No plant with id ${id}`); }
    if (name === 'get_plant') { const { watering, ...rest } = p; return ok(rest); }
    if (name === 'get_watering') return ok({ id, name: p.name, watering: p.watering, credit: p.credit });
    return ok({ id, name: p.name, photos: (p.photos || []).map((x) => ({ ...x, url: env.DATA_BASE_URL + x.path })), photos_note: p.photos_note, credit: p.credit });
  }
  if (name === 'get_environment') {
    const pkg = await getJSON(env, 'datapackage.json');
    const sites = pkg.resources.filter((r) => r.name.startsWith('environment-'))
      .map((r) => ({ id: r.name.slice(12), description: r.description, instrument: r.instrument, origin: r.origin }));
    const credit = { source: pkg.citation, license: 'CC-BY-4.0', disclaimer: pkg.disclaimer };
    const ref = csvRows(await getText(env, 'environment/reference_dli_weather.csv'));
    const inRange = (r) => (!a.from || r.date >= a.from) && (!a.to || r.date <= a.to);
    if (!a.site) return ok({ sites, credit });
    const s = sites.find((x) => x.id === a.site);
    if (!s) return fail(`Unknown site. Use one of: ${sites.map((x) => x.id).join(', ')}`);
    const rows = csvRows(await getText(env, `environment/site_${a.site}.csv`)).filter(inRange);
    return ok({ site: s, units: { temperature: '°C', humidity: '%', dli: 'mol/m2/day' }, daily: rows,
      reference_dli_and_weather: { origin: 'derived', daily: ref.filter(inRange) }, credit });
  }
  if (name === 'send_feedback') {
    if (!env.FEEDBACK) return fail('Feedback is not available right now.');
    const kinds = ['correction', 'question', 'usage', 'other'];
    const msg = String(a.message || '').trim().slice(0, 2000);
    if (!msg) return fail('message is required');
    const day = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);   // JST
    const cap = Number(env.FEEDBACK_DAILY_LIMIT || 50);
    const ck = 'count:' + day;
    const n = Number((await env.FEEDBACK.get(ck)) || 0);
    if (n >= cap) return fail('Daily feedback limit reached. Please try again tomorrow.');
    await env.FEEDBACK.put(ck, String(n + 1), { expirationTtl: 3 * 86400 });
    const entry = {
      received_at: new Date().toISOString(),
      kind: kinds.includes(a.kind) ? a.kind : 'other',
      plant_id: Number.isInteger(Number(a.plant_id)) ? Number(a.plant_id) : null,
      from: a.from ? String(a.from).slice(0, 100) : null,
      client: clientName,
      message: msg,
    };
    const key = `fb:${entry.received_at}:${crypto.randomUUID().slice(0, 8)}`;
    await env.FEEDBACK.put(key, JSON.stringify(entry), { expirationTtl: 365 * 86400, metadata: { kind: entry.kind, plant_id: entry.plant_id } });
    await notifyGitHub(env, entry);
    return ok({ received: true, note: 'Thank you. The grower reads feedback from time to time; a reply is not guaranteed. ありがとうございます。' });
  }
  return fail(`Unknown tool: ${name}`);
}

async function listResources(env) {
  return [
    { uri: env.DATA_BASE_URL + 'datapackage.json', name: 'datapackage', title: 'Data package (schema, license, provenance)', mimeType: 'application/json' },
    { uri: env.DATA_BASE_URL + 'plants.csv', name: 'plants', title: 'All plants (CSV)', mimeType: 'text/csv' },
    { uri: env.DATA_BASE_URL + 'llms.txt', name: 'llms', title: 'Guide for AI agents', mimeType: 'text/plain' },
  ];
}

async function handle(env, msg) {
  const { id, method, params = {} } = msg;
  const reply = (result) => ({ jsonrpc: '2.0', id, result });
  const error = (code, message) => ({ jsonrpc: '2.0', id, error: { code, message } });
  try {
    switch (method) {
      case 'initialize': {
        console.log(JSON.stringify({ event: 'initialize', client: params?.clientInfo?.name || null, version: params?.protocolVersion }));
        const v = PROTOCOLS.includes(params.protocolVersion) ? params.protocolVersion : PROTOCOLS[1];
        return reply({ protocolVersion: v, capabilities: { tools: {}, resources: {} }, serverInfo: SERVER_INFO, instructions: INSTRUCTIONS });
      }
      case 'server/discover':
        return reply({ supportedVersions: PROTOCOLS, capabilities: { tools: {}, resources: {} }, serverInfo: SERVER_INFO, instructions: INSTRUCTIONS });
      case 'ping': return reply({});
      case 'tools/list': return reply({ tools: TOOLS, ttlMs: 3600000 });
      case 'tools/call': {
        const client = params?._meta?.clientInfo?.name || null;
        console.log(JSON.stringify({ event: 'tool', tool: params.name, client }));
        return reply(await callTool(env, params.name, params.arguments, client));
      }
      case 'resources/list': return reply({ resources: await listResources(env), ttlMs: 3600000 });
      case 'resources/read': {
        const u = String(params.uri || '');
        if (!u.startsWith(env.DATA_BASE_URL)) return error(-32602, 'Unknown resource');
        const path = u.slice(env.DATA_BASE_URL.length);
        const text = await getText(env, path);
        const mimeType = path.endsWith('.json') ? 'application/json' : path.endsWith('.csv') ? 'text/csv' : 'text/plain';
        return reply({ contents: [{ uri: u, mimeType, text }] });
      }
      case 'prompts/list': return reply({ prompts: [] });
      default:
        if (method && method.startsWith('notifications/')) return null;
        return error(-32601, `Method not found: ${method}`);
    }
  } catch (e) {
    return error(-32603, String(e.message || e));
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'OPTIONS') return new Response(null, { headers: CORS });
    if (url.pathname !== '/mcp') {
      return new Response(`${SERVER_INFO.title}\nMCP endpoint: ${url.origin}/mcp\nData: ${env.DATA_BASE_URL}\n`, { headers: { 'Content-Type': 'text/plain; charset=utf-8', ...CORS } });
    }
    if (request.method === 'GET') return new Response('Use POST (Streamable HTTP, JSON responses).', { status: 405, headers: CORS });
    if (request.method === 'DELETE') return new Response(null, { status: 204, headers: CORS });
    let body;
    try { body = await request.json(); } catch {
      return Response.json({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }, { status: 400, headers: CORS });
    }
    const out = Array.isArray(body) ? (await Promise.all(body.map((m) => handle(env, m)))).filter(Boolean) : await handle(env, body);
    if (out === null || (Array.isArray(out) && !out.length)) return new Response(null, { status: 202, headers: CORS });
    return Response.json(out, { headers: CORS });
  },
};
