#!/usr/bin/env python3
"""lab-platform Phase-2 generator: W1..W4 (self-contained, real provisioning).

Requires (already in compose/.env per plan):
  .env: vaultwarden__api_client_id / vaultwarden__api_client_secret  (UI -> Settings > Security > Keys)
  n8n svc env: VAULTWARDEN_API_CLIENT_ID, VAULTWARDEN_API_CLIENT_SECRET,
               AUTHENTIK_API_TOKEN, PACHCA_API_TOKEN
  Postgres credential named "Postgres account" (exists).
"""
import json, uuid, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "workflows"
OUT.mkdir(parents=True, exist_ok=True)
CAT_PATH = "/data/catalog.json"   # mounted into n8n container

W1_ID = "b3f1a0c0-0001-4000-8000-000000000001"
W2_ID = "b3f1a0c0-0002-4000-8000-000000000002"
W3_ID = "b3f1a0c0-0003-4000-8000-000000000003"
W4_ID = "b3f1a0c0-0004-4000-8000-000000000004"
W5_ID = "b3f1a0c0-0005-4000-8000-000000000005"
W6_ID = "b3f1a0c0-0006-4000-8000-000000000006"
W7_ID = "b3f1a0c0-0007-4000-8000-000000000007"
W4_NAME = "W4-Provision"
AUTHENTIK_URL = "http://authentik-server:9000"

def N(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "lab-n8n/" + name))


# ------------------------------------------------------------------ node fns
def wb(name, path, methods="POST", pos=(0, 0)):
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.webhook",
            "typeVersion": 2.1, "position": pos, "_branches": {0: []},
            "parameters": {"httpMethod": methods,
                           "responseMode": "responseNode", "options": {}}}

def merge(name, combinationMode="mergeByPosition", numberInputs=2, pos=(0, 0)):
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.merge",
            "typeVersion": 2.1, "position": pos,
            "parameters": {"mode": "combine", "combinationMode": combinationMode, "numberInputs": numberInputs, "options": {}}}

def code(name, js, pos=(0, 0), for_all=False):
    p = {"jsCode": js}
    if for_all:
        p["mode"] = "runOnceForAllItems"
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.code",
            "typeVersion": 2, "position": pos, "_branches": {0: []}, "parameters": p}


def http(name, url, method, pos=(0, 0), bearer=None, content_type=None,
         body=None, headers=None):
    p = {"method": method, "url": url, "authentication": "none",
         "sendHeaders": True, "options": {}}
    hdrs = list(headers or [])
    if bearer == "authentik":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $env.AUTHENTIK_API_TOKEN }}"))
    elif bearer == "pachca":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $env.PACHCA_API_TOKEN }}"))
    elif bearer == "vw":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $('VWTokenOut').first().json.vwToken }}"))
    p["headerParameters"] = {"parameters": [{"name": k, "value": v} for k, v in hdrs]}
    if content_type:
        p["contentType"] = content_type
    if body:
        p.update(body)
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.5, "position": pos, "_branches": {0: []}, "parameters": p}

def httpx(name, url, method, pos=(0, 0), bearer=None, content_type=None,
         body=None, headers=None):
    p = {"method": method, "url": url, "authentication": "none",
         "sendHeaders": True, "options": {}}
    hdrs = list(headers or [])
    if bearer == "authentik":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $env.AUTHENTIK_API_TOKEN }}"))
    elif bearer == "pachca":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $env.PACHCA_API_TOKEN }}"))
    elif bearer == "vw":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $('VWTokenOutAct').first().json.vwToken }}"))
    p["headerParameters"] = {"parameters": [{"name": k, "value": v} for k, v in hdrs]}
    if content_type:
        p["contentType"] = content_type
    if body:
        p.update(body)
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.5, "position": pos, "_branches": {0: []}, "parameters": p}

def https(name, url, method, pos=(0, 0), bearer=None, content_type=None,
         body=None, headers=None):
    p = {"method": method, "url": url, "authentication": "none",
         "sendHeaders": True, "options": {}}
    hdrs = list(headers or [])
    if bearer == "authentik":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $env.AUTHENTIK_API_TOKEN }}"))
    elif bearer == "pachca":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $env.PACHCA_API_TOKEN }}"))
    elif bearer == "vw":
        hdrs.insert(0, ("Authorization", "={{ 'Bearer ' + $('VWTokenOutActCol').first().json.vwToken }}"))
    p["headerParameters"] = {"parameters": [{"name": k, "value": v} for k, v in hdrs]}
    if content_type:
        p["contentType"] = content_type
    if body:
        p.update(body)
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.5, "position": pos, "_branches": {0: []}, "parameters": p}


def pg(name, query, pos=(0, 0)):
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.postgres",
            "typeVersion": 2.7, "position": pos, "_branches": {0: []}, "parameters":
                {"operation": "executeQuery", "query": query,
                 "options": {"replaceEmptyStrings": True}},
            "credentials": {"postgres": {"id": "1", "name": "Postgres account"}}}


def ifn(name, left, right, pos=(0, 0), op=("boolean", "true")):
    cid = N(name + "cond")
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.if",
            "typeVersion": 2.3, "position": pos, "_branches": {0: [], 1: []},
            "parameters": {
                "conditions": {
                    "options": {"caseSensitive": True, "leftValue": "",
                                "typeValidation": "loose", "version": 3},
                    "combinator": "and",
                    "conditions": [{"id": cid, "leftValue": left, "rightValue": right,
                                    "operator": {"type": op[0], "operation": op[1]}}]},
                "looseTypeValidation": True,
                "options": {}}}


def respond(name, mode, body, pos=(0, 0), code=200, content_type=None):
    p = {"respondWith": mode, "responseCode": code}
    if content_type:
        p["options"] = {"responseHeaders": {"parameters": [
            {"name": "Content-Type", "value": content_type}]}}
    p["responseBody"] = "={{ JSON.stringify(" + body + ") }}" if mode == "json" else body
    return {"id": N(name), "name": name, "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1, "position": pos, "_branches": {0: []}, "parameters": p}


def execwf(name, wid, pos=(0, 0), cached="W4-Provision"):
    return {"id": N(name), "name": name,
            "type": "n8n-nodes-base.executeWorkflow",
            "typeVersion": 1.3, "position": pos, "_branches": {0: []},
            "parameters": {"source": "database",
                           "workflowId": {"__rl": True, "value": wid,
                                          "mode": "list",
                                          "cachedResultName": cached}}}

def w1page(name, kind, pos=(0, 0), code=200):
    js = W1_RESULT_JS.replace("@@KIND@@", kind).replace("@@CODE@@", str(code))
    c = {"id": N(name + "Page"), "name": name + "Page", "type": "n8n-nodes-base.code",
         "typeVersion": 2, "position": pos, "_branches": {0: []},
         "parameters": {"jsCode": js}}
    r = respond(name, "text", "={{ $json.html }}",
                (pos[0] + 180, pos[1]), code, content_type="text/html; charset=utf-8")
    return c, r


def trigger():
    return {"id": N("Trigger"), "name": "Trigger",
            "type": "n8n-nodes-base.executeWorkflowTrigger", "typeVersion": 1,
            "position": (0, 0), "_branches": {0: []}, "parameters": {}}


def wire(src, dst, out=0):
    src["_branches"][out].append(dst["name"])


def wf(name, wid, nodes):
    conns = {}
    for n in nodes:
        branches = n.pop("_branches", {0: []})
        if not branches:
            branches = {0: []}
        max_out = max(branches.keys()) if branches else 0
        arr = []
        for i in range(max_out + 1):
            arr.append([{"node": t, "type": "main", "index": 0}
                        for t in branches.get(i, [])])
        conns[n["name"]] = {"main": arr}
    return {"id": wid, "name": name, "active": True, "nodes": nodes,
            "connections": conns, "settings": {"executionOrder": "v1"},
            "pinData": {}, "staticData": None, "tags": [],
            "meta": {"generated_by": "gen_workflows.py"}}


# ------------------------------------------------------------------ JS blocks
SSO_JS = """const h = $json.headers || {};
const fixMojibake = (s) => {
  if (!s) return '';
  try {
    const bytes = Buffer.from(String(s), 'latin1');
    const decoded = bytes.toString('utf8');
    // если после декодирования появились "кракозябры-заменители" - вернуть оригинал
    if (decoded.includes('\uFFFD')) return String(s);
    return decoded;
  } catch (e) {
    return String(s);
  }
};
const email = String(h['x-authentik-email'] || '').toLowerCase();
const uid = h['x-authentik-uid'] || '';
const username = h['x-authentik-username'] || '';
const display_name = fixMojibake(h['x-authentik-name']) || username || '';
let groups = h['x-authentik-groups'];
groups = Array.isArray(groups) ? groups
  : typeof groups === 'string' ? groups.split(/[|,]/).map(s=>s.trim()).filter(Boolean) : [];
const role = groups.find(g=>g.startsWith('role-')) || '';
if (!email || !uid) throw new Error('Missing SSO headers');
return { json: { ...$json, email, uid, username, display_name, groups, role, ts: new Date().toISOString() } };"""

CATALOG_JS = ("const fs = require('fs');\n"
              "const cat = JSON.parse(fs.readFileSync('%s','utf8'));\n"
              "return { json: { ...$json, ...cat } };" % CAT_PATH)

# ---------- W1
W1_PLAN_JS = """const cat = $('Catalog').first().json;
const sso = $('SSO').first().json;
const reg = $('Register').first().json;
const granted = String($('Grants').first().json.granted || '').split(',')
  .map(s => s.trim()).filter(Boolean);
const items = [];
for (const r of cat.resources) {
  if (!r.in_pipeline) continue;
  if (r.record_only) continue;
  const roleMode = (r.roles || {})[sso.role] || 'deny';
  if (roleMode !== 'auto') continue;
  if (r.activation_mode === 'needs-approval') continue;
  if (granted.includes(String(r.name))) continue;
  items.push({
    email: sso.email, uid: sso.uid, username: sso.username, role: sso.role,
    groups: sso.groups, request_id: reg.id,
    resource: { id: r.id, name: r.name, category: r.category,
      record_only: !!r.record_only,
      credential_collection: r.credential_collection || null,
      vaultwarden_collection_uuid: r.vaultwarden_collection_uuid || null,
      authentik_group: r.authentik_group || null }
  });
}
if (items.length === 0) items.push({ empty: true });
return items;"""

W1_PROV_PAYLOAD_JS = """const it = $json;
return { json: { ...it, request_id: $('Register').first().json.id } };"""

W1_ROLE_MSG_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const sso = $('SSO').first().json;
const r = $('RegisterRole').first().json;
const list = $input.first().json.targets || [];
if (!list.length) return [{ json: { empty: true } }];
const who = sso.display_name || r.requester_display_name || r.requester_name || '';
const content = `🧑 Заявка на роль\nЗаявитель: ${who}`;
const buttons = [
  [ { text: 'Студент',   url: `${base}/webhook/decision?id=${r.id}&action=approve_role&role=student` },
    { text: 'Сотрудник', url: `${base}/webhook/decision?id=${r.id}&action=approve_role&role=staff` },
    { text: 'Лид',       url: `${base}/webhook/decision?id=${r.id}&action=approve_role&role=lead` } ],
  [ { text: 'Отклонить', url: `${base}/webhook/decision?id=${r.id}&action=deny_role` } ]
];
return list.map(t => ({ json: {
  request_id: r.id, target_id: t.id, entity_type: t.entity_type, entity_id: t.entity_id,
  message: { entity_type: t.entity_type, entity_id: Number(t.entity_id), content, buttons }
} }));"""
W1_RESULT_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const KIND = '@@KIND@@', CODE = @@CODE@@;
let sso = {};
try { sso = $('SSO').first().json || {}; } catch (e) { sso = {}; }
const who = sso.display_name || sso.username || sso.email || '';
const admin = (sso.groups || []).includes('role-admin');
const MAP = {
  role_sent:   ['Заявка на роль отправлена', 'Администратор получил уведомление и назначит вам роль. Зайдите снова после назначения — доступы подтянутся автоматически.'],
  role_exists: ['Заявка уже на рассмотрении', 'Ваша заявка на роль уже отправлена администратору. Дождитесь назначения роли.'],
  role_none:   ['Заявка создана', 'Заявка на роль создана, но получатели уведомлений не настроены. Попросите админа открыть /webhook/settings.'],
  granted:     ['Доступы выданы', 'Автоматические доступы подключены к вашему аккаунту.'],
  empty:       ['Доступы уже актуальны', 'Все положенные вам доступы уже выданы.']
};
const m = MAP[KIND] || ['Готово', ''];
const ok = CODE < 400;
const html = `<html lang="ru"><head><meta charset="utf-8"><title>${m[0]}</title>
<style>
body{font-family:system-ui;background:#f4f4f5;display:flex;justify-content:center;padding:60px 20px;margin:0}
.card{background:#fff;padding:40px;border-radius:12px;box-shadow:0 2px 8px rgba(0,0,0,.06);max-width:520px;width:100%;text-align:center}
h1{font-size:20px;margin:0 0 10px;color:${ok ? '#166534' : '#991b1b'}}
p{color:#374151;margin:0 0 8px}.who{color:#6b7280;font-size:13px}
a{display:inline-block;margin:16px 10px 0;color:#1e3a8a}
</style></head><body><div class="card">
<h1>${ok ? '✅ ' : '⚠️ '}${m[0]}</h1>
<p>${m[1]}</p>
<p class="who">${who}</p>
<a href="${base}/webhook/form">← К форме доступов</a>
${admin ? `<a href="${base}/webhook/settings">Настройки уведомлений</a>` : ''}
</div></body></html>`;
return { json: { ...$json, html, code: CODE } };"""
# ---------- W2
W2_FORM_HTML_JS = """const cat = $('Catalog').first().json;
const ssoBase = $('SSO').first().json;
let sso = ssoBase;
try { sso = $('AKUserMerge').first().json || ssoBase; } catch(e) { sso = ssoBase; }
if (!sso.role) sso.role = (sso.groups || []).find(g => String(g).startsWith('role-')) || '';
const st  = $('FormState').first().json || {};
const pending = (st.pending || []).map(String);

let groups = [];
let vwHas = [];
let vwAccessAll = false;
try {
  const ca = $('CurrentAccess').first()?.json?.current_access || {};
  groups = Array.isArray(ca.groups) ? ca.groups : (Array.isArray(sso.groups) ? sso.groups : []);
  vwHas = Array.isArray(ca.vw_has) ? ca.vw_has.map(x => String(x).toLowerCase()) : [];
  vwAccessAll = ca.vw_access_all === true;
} catch(e) {
  groups = Array.isArray(sso.groups) ? sso.groups : [];
  vwHas = [];
  vwAccessAll = false;
}

const opts = [];
for (const r of cat.resources) {
  if (!r.in_pipeline) continue;
  if (r.record_only) continue;
  const roleMode = (r.roles || {})[sso.role] || 'deny';
  if (roleMode === 'deny') continue;

  let isG = false;
  let isP = pending.includes(String(r.id));

  if (r.category === 'A' && r.authentik_group) {
    isG = groups.includes(r.authentik_group);
  } else if (r.category === 'B' && r.vaultwarden_collection_uuid) {
    const cu = String(r.vaultwarden_collection_uuid).toLowerCase();
    isG = vwAccessAll || vwHas.includes(cu);
  } else if (r.authentik_group) {
    isG = groups.includes(r.authentik_group);
  }

  const tag = isG ? ' — уже выдан' : isP ? ' — на рассмотрении' : '';
  const dis = (isG || isP) ? ' disabled' : '';
  opts.push('<option value="' + r.id + '"' + dis + '>' + r.name + ' (' + r.category + ')' + tag + '</option>');
}
const base = (function (s) { return s.endsWith('/') ? s.slice(0, -1) : s; })(
  $env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || '')));
const who = sso.display_name || sso.username || sso.email || '';
const isAdmin = (sso.groups || []).includes('role-admin');
const html = `<html lang="ru"><head><meta charset="utf-8"><title>Доступы</title>
<style>
body{font-family:system-ui;background:#f4f4f5;display:flex;justify-content:center;padding:40px 20px;margin:0}
.card{background:#fff;padding:40px;border-radius:12px;box-shadow:0 2px 8px rgba(0,0,0,.06);max-width:520px;width:100%}
h1{font-size:20px;margin:0 0 16px}select{width:100%;padding:10px;margin-bottom:14px}
button{width:100%;padding:12px;background:#1e3a8a;color:#fff;border:0;border-radius:8px;font-size:15px}
.note{color:#6b7280;font-size:13px;margin-top:14px}
</style></head><body><div class="card">
<h1>Запросить доступ</h1>
<p class="note">Вы вошли как ${who} (${sso.role})</p>
<form method="GET" action="${base}/webhook/form">
<select name="resource" required><option value="" disabled selected>Выберите ресурс</option>
${opts.join(String.fromCharCode(10))}</select>
<button type="submit">Отправить заявку</button></form>
<p class="note">Автоматические ресурсы выдаются сразу, остальные - после одобрения.</p>
${isAdmin ? `<p class="note"><a href="${base}/webhook/settings">Настройки уведомлений</a></p>` : ''}
</div></body></html>`;
return { json: { ...$json, html } };"""


W2_RESULT_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const KIND = '@@KIND@@', CODE = @@CODE@@;
const sso = $('SSO').first().json || {};
const sel = $('Select').first().json || {};
const who = sso.display_name || sso.username || sso.email || '';
const res = sel.resource_name || '';
const MAP = {
  deny:    ['Доступ отклонён политикой', 'Ресурс «' + res + '» недоступен для вашей роли.'],
  granted: ['Доступ уже выдан', 'Ресурс «' + res + '» уже подключён к аккаунту.'],
  pending: ['Заявка уже на рассмотрении', 'Заявка на «' + res + '» уже отправлена согласующим.'],
  running: ['Заявка уже обрабатывается', 'Ресурс «' + res + '» выдаётся прямо сейчас — обновите страницу через минуту.'],
  auto:    ['Доступ выдан', 'Ресурс «' + res + '» подключён автоматически.'],
  none:    ['Заявка создана', 'Ресурс «' + res + '» ждёт согласования, но получатели уведомлений не настроены. Попросите админа открыть /webhook/settings.'],
  sent:    ['Заявка отправлена', 'Согласующие получили уведомление по ресурсу «' + res + '».']
};
const m = MAP[KIND] || ['Готово', ''];
const ok = CODE < 400;
const admin = (sso.groups || []).includes('role-admin');
const html = `<html lang="ru"><head><meta charset="utf-8"><title>${m[0]}</title>
<style>
body{font-family:system-ui;background:#f4f4f5;display:flex;justify-content:center;padding:60px 20px;margin:0}
.card{background:#fff;padding:40px;border-radius:12px;box-shadow:0 2px 8px rgba(0,0,0,.06);max-width:520px;width:100%;text-align:center}
h1{font-size:20px;margin:0 0 10px;color:${ok ? '#166534' : '#991b1b'}}
p{color:#374151;margin:0 0 8px}.who{color:#6b7280;font-size:13px}
a{display:inline-block;margin:16px 10px 0;color:#1e3a8a}
</style></head><body><div class="card">
<h1>${ok ? '✅ ' : '⚠️ '}${m[0]}</h1>
<p>${m[1]}</p>
<p class="who">${who}</p>
<a href="${base}/webhook/form">← К форме доступов</a>
${admin ? `<a href="${base}/webhook/settings">Настройки уведомлений</a>` : ''}
</div></body></html>`;
return { json: { ...$json, html, code: CODE } };"""

W2_SELECT_JS = """const cat = $('Catalog').first().json;
const ssoBase = $('SSO').first().json;
let sso = ssoBase;
try { sso = $('AKUserMerge').first().json || ssoBase; } catch(e) { sso = ssoBase; }
if (!sso.role) sso.role = (sso.groups || []).find(g => String(g).startsWith('role-')) || '';
const resource = String($json.r_resource || '')
  || ($json.body && $json.body.resource)
  || $json.query?.resource || $json.params?.resource || null;
if (!resource) throw new Error('Не выбран ресурс');
const r = (cat.resources || []).find(x => x.id === resource);
if (!r) throw new Error('Ресурс не найден: ' + resource);
let decision = (r.roles || {})[sso.role] || 'deny';
if (r.activation_mode === 'admin-only' && sso.role !== 'role-admin') decision = 'deny';
if (decision === 'auto' && r.activation_mode === 'needs-approval') decision = 'approve';
const approver_group = decision === 'approve' ? ((r.approvers||[])[0] || 'role-admin') : null;
return { json: {
  email: sso.email, uid: sso.uid, username: sso.username, display_name: sso.display_name,
  role: sso.role, groups: sso.groups,
  resource_id: r.id, resource_name: r.name, category: r.category, decision,
  status: decision === 'auto' ? 'auto' : (decision === 'approve' ? 'pending_approval' : 'deny'),
  approver_group, record_only: !!r.record_only,
  credential_collection: r.credential_collection || null,
  vaultwarden_collection_uuid: r.vaultwarden_collection_uuid || null,
  authentik_group: r.authentik_group || null } };"""


W2_PROV_PAYLOAD_JS = """const s = $('Select').first().json;
const rid = $json.id || '';
return { json: { request_id: rid, email: s.email, uid: s.uid, username: s.username,
  role: s.role, groups: s.groups, actor: s.email,
  resource: { id: s.resource_id, name: s.resource_name, category: s.category,
    record_only: !!s.record_only,
    credential_collection: s.credential_collection || null,
    vaultwarden_collection_uuid: s.vaultwarden_collection_uuid || null,
    authentik_group: s.authentik_group || null } } };"""


W2_PARSE_JS = """const b = $json.body;
let resource = '';
if (b && typeof b === 'object') resource = b.resource || '';
else if (typeof b === 'string') {
  const m = /(?:^|[?&])resource=([^&]*)/.exec(b);
  if (m) { try { resource = decodeURIComponent(m[1]); } catch (e) { resource = m[1]; } }
}
if (!resource) resource = $json.query?.resource || $json.params?.resource || $json.resource || '';
return { json: { ...$json, r_resource: resource } };"""

FORM_STATE_SQL = """SELECT
  COALESCE((SELECT json_agg(DISTINCT detail->>'res')
            FROM access_audit
            WHERE lower(detail->>'by') = lower('{{ $('SSO').first().json.email }}')
              AND detail->>'res' IS NOT NULL), '[]'::json) AS granted,
  COALESCE((SELECT json_agg(DISTINCT resource_id)
            FROM access_requests
            WHERE requester_authentik_id = '{{ $('SSO').first().json.uid }}'
              AND status IN ('pending','pending_approval','pending_role')), '[]'::json) AS pending;"""

W2_INSERT_AUTO_SQL = """WITH ins AS (
  INSERT INTO access_requests
    (requester_email, requester_authentik_id, requester_name, requester_display_name,
     request_type, resource_id, resource_type, resource_name, category, status,
     requester_authentik_groups)
  SELECT '{{ $('Select').first().json.email }}',
     '{{ $('Select').first().json.uid }}',
     '{{ $('Select').first().json.username }}',
     '{{ $('Select').first().json.display_name }}',
     'access',
     '{{ $('Select').first().json.resource_id }}',
     'resource',
     '{{ $('Select').first().json.resource_name }}',
     '{{ $('Select').first().json.category }}',
     'auto',
     '{{ JSON.stringify($('Select').first().json.groups || []) }}'::jsonb
  WHERE NOT EXISTS (
    SELECT 1 FROM access_requests ar
    WHERE ar.requester_authentik_id = '{{ $('Select').first().json.uid }}'
      AND ar.resource_id = '{{ $('Select').first().json.resource_id }}'
      AND ar.status IN ('pending','pending_approval','pending_role','auto'))
  ON CONFLICT (requester_authentik_id, resource_id) WHERE status = 'auto' DO NOTHING
  RETURNING id, requester_email, requester_name, resource_name, true AS created
)
SELECT * FROM ins
UNION ALL
SELECT ar.id, ar.requester_email, ar.requester_name, ar.resource_name, false
FROM access_requests ar
WHERE ar.requester_authentik_id = '{{ $('Select').first().json.uid }}'
  AND ar.resource_id = '{{ $('Select').first().json.resource_id }}'
  AND ar.status IN ('pending','pending_approval','pending_role','auto')
  AND NOT EXISTS (SELECT 1 FROM ins)
LIMIT 1;"""

W2_INSERT_PENDING_SQL = """WITH ins AS (
  INSERT INTO access_requests
    (requester_email, requester_authentik_id, requester_name, requester_display_name,
     request_type, resource_id, resource_type, resource_name, category, status,
     approver_group, requester_authentik_groups)
  SELECT '{{ $('Select').first().json.email }}',
     '{{ $('Select').first().json.uid }}',
     '{{ $('Select').first().json.username }}',
     '{{ $('Select').first().json.display_name }}',
     'access',
     '{{ $('Select').first().json.resource_id }}',
     'resource',
     '{{ $('Select').first().json.resource_name }}',
     '{{ $('Select').first().json.category }}',
     'pending_approval',
     '{{ $('Select').first().json.approver_group }}',
     '{{ JSON.stringify($('Select').first().json.groups || []) }}'::jsonb
  WHERE NOT EXISTS (
    SELECT 1 FROM access_requests ar
    WHERE ar.requester_authentik_id = '{{ $('Select').first().json.uid }}'
      AND ar.resource_id = '{{ $('Select').first().json.resource_id }}'
      AND ar.status IN ('pending','pending_approval','pending_role','auto'))
  ON CONFLICT (requester_authentik_id, resource_id)
    WHERE status IN ('pending','pending_approval','pending_role') DO NOTHING
  RETURNING id, requester_email, requester_name, requester_display_name, resource_name, true AS created
)
SELECT * FROM ins
UNION ALL
SELECT ar.id, ar.requester_email, ar.requester_name, ar.requester_display_name, ar.resource_name, false
FROM access_requests ar
WHERE ar.requester_authentik_id = '{{ $('Select').first().json.uid }}'
  AND ar.resource_id = '{{ $('Select').first().json.resource_id }}'
  AND ar.status IN ('pending','pending_approval','pending_role','auto')
  AND NOT EXISTS (SELECT 1 FROM ins)
LIMIT 1;"""

W2_CHECK_CP_USER_SQL = """SELECT id FROM users WHERE lower(email)=lower('{{ $('SSO').first().json.email }}') LIMIT 1;"""

PACHCA_MSG_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const sso = $('SSO').first().json;
const r = $('InsertPending').first().json;
const list = $input.first().json.targets || [];
if (!list.length) return [{ json: { empty: true } }];
const who = r.requester_display_name || r.requester_name || sso.display_name || '';
const content = `🔐 Заявка на доступ\nЗаявитель: ${who}\nРесурс: ${r.resource_name}`;
const buttons = [[
  { text: 'Одобрить',  url: `${base}/webhook/decision?id=${r.id}&action=approve` },
  { text: 'Отклонить', url: `${base}/webhook/decision?id=${r.id}&action=deny` }
]];
return list.map(t => ({ json: {
  request_id: r.id, target_id: t.id, entity_type: t.entity_type, entity_id: t.entity_id,
  message: { entity_type: t.entity_type, entity_id: Number(t.entity_id), content, buttons }
} }));"""

PACHCA_MSG_JS_W6 = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const sso = $('SSO').first().json;
const r = $('InsertPending').first().json;
const list = $input.first().json.targets || [];
if (!list.length) return [{ json: { empty: true } }];
const who = r.requester_display_name || r.requester_name || sso.display_name || '';
const content = `🔐 Заявка на доступ к папке obsidian-relay\nЗаявитель: ${who}\nРесурс: ${r.resource_name}`;
const buttons = [[
  { text: 'Одобрить',  url: `${base}/webhook/decision?id=${r.id}&action=approve` },
  { text: 'Отклонить', url: `${base}/webhook/decision?id=${r.id}&action=deny` }
]];
return list.map(t => ({ json: {
  request_id: r.id, target_id: t.id, entity_type: t.entity_type, entity_id: t.entity_id,
  message: { entity_type: t.entity_type, entity_id: Number(t.entity_id), content, buttons }
} }));"""

# ---------- W3
W3_VERIFY_JS = """const row = $('LoadReq').first().json || {};
const sso = $('SSO').first().json;
const action = ($('Webhook').first().json.query && $('Webhook').first().json.query.action) || $json.query?.action || '';
const role = ($('Webhook').first().json.query && $('Webhook').first().json.query.role) || $json.query?.role || '';
if (!row.id) return { json: { verdict: 'not_found' } };
if (['approved','denied','role_granted','role_denied'].includes(row.status))
  return { json: { verdict: 'done_already', row } };
if (row.request_type === 'account') {
  if (!['approve_role','deny_role'].includes(action)) return { json: { verdict: 'bad_action', row } };
  if (action === 'approve_role' && !['student','staff','lead'].includes(role))
    return { json: { verdict: 'bad_action', row } };
  if (sso.email === row.requester_email) return { json: { verdict: 'self_approval', row } };
  const isApprover = (sso.groups || []).includes('role-admin') || (sso.groups || []).includes('role-lead');
  if (!isApprover) return { json: { verdict: 'forbidden', row } };
  return { json: { verdict: 'ok_role', action, role, row, approver_email: sso.email,
    approver_group: 'role-admin' } };
}
if (!['approve','deny'].includes(action)) return { json: { verdict: 'bad_action', row } };
if (sso.email === row.requester_email && !(sso.groups || []).includes('role-admin')) return { json: { verdict: 'self_approval', row } };
const isApprover = (sso.groups || []).includes(row.approver_group) || (sso.groups || []).includes('role-admin');
if (!isApprover) return { json: { verdict: 'forbidden', row } };
return { json: { verdict: 'ok', action, row, approver_email: sso.email,
  approver_group: row.approver_group } };"""

W3_PROV_JS = """const cat = $('Catalog').first().json;
const v = $('Verify').first().json || {};
const row = v.row || {};
const status = $json.status || row.status;
const r = (cat.resources || []).find(x => x.id === row.resource_id) || {};
return { json: {
  request_id: row.id,
  email: row.requester_email,
  uid: row.requester_authentik_id || '',
  username: row.requester_name || (row.requester_email || '').split('@')[0],
  role: v.approver_group || 'role-student',
  groups: [], actor: v.approver_email || '',
  resource_type: row.resource_type || 'resource',
  resource: { id: r.id || row.resource_id, name: r.name || row.resource_name,
    category: r.category || row.category, record_only: !!r.record_only,
    credential_collection: r.credential_collection || null,
    vaultwarden_collection_uuid: r.vaultwarden_collection_uuid || null,
    authentik_group: r.authentik_group || null } } };"""

W3_PACHCA_UPDATE_JS = """const v = $('Verify').first().json || {};
const row = v.row || {};
const sso = $('SSO').first().json || {};
const action = v.action || '';
const status = action === 'approve_role' ? 'role_granted'
             : action === 'deny_role'    ? 'role_denied'
             : action === 'approve'      ? 'approved' : 'denied';
const who = row.requester_display_name || row.requester_name || (row.requester_email ? row.requester_email.split('@')[0] : '') || sso.display_name || '';
const approver = sso.display_name || sso.username || sso.email || v.approver_email || '';
const roleMap = { student: 'студент', staff: 'сотрудник', lead: 'лид' };
const roleRu = roleMap[v.role] || v.role || '';
const resName = row.resource_name || '';
const isRole = (status === 'role_granted' || status === 'role_denied');
const ok = (status === 'role_granted' || status === 'approved');
const mark = ok ? '✅' : '❌';
const verdict = ok ? 'одобрена' : 'отклонена';
let line1;
if (isRole) {
  line1 = `${mark} Заявка ${who} на получение роли ${roleRu} ${verdict}.`;
} else {
  line1 = `${mark} Заявка ${who} на получение доступа к ${resName} ${verdict}.`;
}
const isVw = (!isRole && String(row.category) === 'B' && ok && String(row.resource_type) !== 'share');
const vwHint = isVw ? "\\nЕсли участник ещё не подтверждён в Vaultwarden — подтвердите его, иначе коллекция не появится." : '';
const txt = line1 + "\\nРассмотрел: " + approver + vwHint;
const msgs = $input.all().map(i => i.json).filter(m => m && m.message_id);
if (!msgs.length) return [{ json: { skipped: true, request_id: row.id } }];
return msgs.map(m => ({ json: { msgId: m.message_id, request_id: row.id, content: txt, buttons: [] } }));"""

W3_GRANT_JS = """const v = $('Verify').first().json || {};
const row = v.row || {};
return { json: { headers: {
  'x-authentik-email': row.requester_email,
  'x-authentik-uid': row.requester_authentik_id || '',
  'x-authentik-username': row.requester_name || (row.requester_email || '').split('@')[0],
  'x-authentik-groups': ['role-' + v.role]
} } };"""

# ---------- W4
W4_ROUTE_JS = """const res = $json.resource || {};
let kind;
if ($json.resource_type === 'share' || res.kind === 'folder') kind = 'C';
else if (res.category === 'B' && res.vaultwarden_collection_uuid) kind = 'B';
else if (res.authentik_group && !res.record_only) kind = 'A';
else kind = 'record_only';
return { json: { ...$json, kind, res } };"""

VW_TOKEN_OUT_JS = "return { json: { vwToken: $json.access_token || '' } };"

W7_VW_TOKEN_OUT_JS = """const r = $json || {};
const token = r.access_token || r.accessToken || '';
if (!token) throw new Error('vw: no access_token');
return { json: { vwToken: token } };"""

W7_VW_GET_ORG_JS = """const sync = $json || {};
let orgId = null;

// 1) profile.organizations (чаще всего у client_credentials)
if (Array.isArray(sync.profile?.organizations) && sync.profile.organizations.length) {
  const o = sync.profile.organizations[0];
  orgId = o.id || o.organizationId;
}

// 2) корневой organizations (на всякий случай)
if (!orgId && Array.isArray(sync.organizations) && sync.organizations.length) {
  const o = sync.organizations[0];
  orgId = o.id || o.organizationId;
}

// 3) из collections
if (!orgId && Array.isArray(sync.collections)) {
  const c = sync.collections.find(x => x && x.organizationId);
  if (c) orgId = c.organizationId;
}

// 4) из ciphers
if (!orgId && Array.isArray(sync.ciphers)) {
  const c = sync.ciphers.find(x => x && x.organizationId);
  if (c) orgId = c.organizationId;
}

if (!orgId) throw new Error('vw: no orgId found in /api/sync');
return { json: { orgId } };"""

VW_BODY_JS = """const sync = $('VWSync').first().json || {}N6V1;
const route = $('Route').first().json || {};
const cols = sync.collections || [];
const orgs = sync.organizations || [];
const orgId = (cols[0] && cols[0].organizationId) || (orgs[0] && orgs[0].id) || null;
const colId = route.res.vaultwarden_collection_uuid;
if (!orgId || !colId) throw new Error('Vaultwarden: orgId/colId недоступны');
return { json: { orgId, colId,
  vwBody: { emails: [route.email], type: 2, groups: [],
    collections: [{ id: colId, readOnly: false, hidePasswords: false, manage: false }] } } };"""

VW_CHECK_JS = """const route = $('Route').first().json || {};
const rows = $json.data || [];
const email = (route.email || '').toLowerCase();
const hit = rows.find(u => (u.email || '').toLowerCase() === email) || null;
return { json: {
  exists: !!hit,
  memberId: hit ? hit.id : null,
  atype: hit ? (hit.type || 2) : null,
  status: hit ? (hit.status || null) : null,
  collections: hit ? (hit.collections || []) : []
} };"""

VW_AUDIT_JS = """const route = $('Route').first().json || {};
const existed = ($('VWCheck').first().json || {}).exists;
return { json: { audit: {
  action: existed ? 'grant_vw' : 'invite_vw',
  target: route.res.credential_collection || route.res.name,
  detail: { req: route.request_id, res: route.res.name, kind: route.kind, by: route.email } } } };"""

VW_MEMBER_BODY_JS = """const col = $('VWBody').first().json.colId;
const check = $('VWCheck').first().json || {};
if (!check.memberId) throw new Error('Vaultwarden: memberId недоступен');
const cur = Array.isArray(check.collections) ? check.collections : [];
const atype = check.atype || 2;
const confirmed = check.status === 2;
const out = cur.map(c => (typeof c === 'string')
  ? { id: c, readOnly: false, hidePasswords: false, manage: false }
  : { id: c.id, readOnly: !!c.readOnly, hidePasswords: !!c.hidePasswords, manage: !!c.manage });
const ids = new Set(out.map(c => c.id));
if (col && !ids.has(col)) out.push({ id: col, readOnly: false, hidePasswords: false, manage: false });
return { json: { vwMemberBody: { type: atype, collections: out }, vwConfirmed: confirmed } };"""

VW_CONFIRM_NOTIFY_JS = """const route = $('Route').first().json || {};
const check = $('VWCheck').first().json || {};
const t = $input.first().json;
if (!t || !t.id) return [{ json: { empty: true } }];
const vwUrl = 'https://vw.neuroai-lab.ru/#/organizations/984d6cd3-4e9e-4dbe-a7c1-b7e7537a3717/members';
const content = '⚠️ Требуется подтверждение в Vaultwarden\\n'
  + 'Пользователь: ' + (route.email || '') + '\\n'
  + 'Ресурс: ' + ((route.res || {}).name || '') + '\\n'
  + 'Статус: ' + (check.status === 1 ? 'Accepted (ждёт подтверждения)' : 'Invited') + '\\n'
  + 'Подтвердите участника в Vaultwarden, затем одобрите заявку повторно: ' + vwUrl;
return [{ json: {
  request_id: route.request_id,
  target_id: t.id, entity_type: t.entity_type, entity_id: t.entity_id,
  message: { entity_type: t.entity_type, entity_id: Number(t.entity_id), content, buttons: [] }
} }];"""

VW_MEMBER_FIX_JS = """const q = $json.query || {};
const orgId = String(q.org || '');
const memberId = String(q.member || '');
return { json: { orgId, memberId } };"""

VW_CONFIRM_PAGE_JS = """const memberId = $('ConfirmRoute').first().json.memberId || '';
const existed = ($('VWCheck').first().json || {}).exists;
const html = '<html lang="ru"><head><meta charset="utf-8"><title>Vaultwarden confirm</title>'
  + '<style>body{font-family:system-ui;background:#f4f4f5;padding:40px}'
  + '.card{background:#fff;padding:32px;border-radius:12px;max-width:640px;margin:0 auto}'
  + 'code{background:#f3f4f6;padding:2px 6px;border-radius:4px}</style></head><body><div class="card">'
  + '<h1>Подтверждение доступа Vaultwarden</h1>'
  + '<p>Участник: <code>' + memberId + '</code></p>'
  + '<p>Статус: ' + (existed ? 'уже в организации' : 'приглашён') + '</p>'
  + '<p>Подтверждение возможно <b>только из веб-клиента Vaultwarden</b> под владельцем организации '
  + '(zero-knowledge: ключ организации не покидает браузер).</p>'
  + '<p><a href="https://vw.neuroai-lab.ru/#/organizations/984d6cd3-4e9e-4dbe-a7c1-b7e7537a3717/members" '
  + 'target="_blank">Открыть список участников →</a></p>'
  + '<p>После подтверждения нажмите кнопку ниже, чтобы выдать коллекцию.</p>'
  + '<form method="GET" action="/webhook/vw-confirm-grant">'
  + '<input type="hidden" name="org" value="' + ($('ConfirmRoute').first().json.orgId || '') + '">'
  + '<input type="hidden" name="member" value="' + memberId + '">'
  + '<input type="hidden" name="email" value="">'
  + '<button>Выдать коллекцию после подтверждения</button></form>'
  + '</div></body></html>';
return { json: { html } };"""

AUTH_ROLE_GROUP_OUT_JS = """const v = $('Verify').first().json || {};
const target = 'role-' + (v.role || '');
const out = $('AuthRoleGroup').first().json || $json || {};
let results = [];
if (Array.isArray(out.results)) results = out.results;
else if (out.results && Array.isArray(out.results.results)) results = out.results.results;
else if (Array.isArray(out)) results = out;
const g = results.find(x => x && x.name === target);
if (!g || !g.pk) throw new Error('Authentik: группа ' + target + ' не найдена');
return { json: { groupUuid: g.pk, groupName: g.name } };"""

RELAY_PW_JS = """const crypto = require('crypto');
const email = String($('InsertAuto').first().json.requester_email || '').toLowerCase();
const password = 'evc-' + crypto.createHmac('sha256', $env.RELAY_PW_SECRET).update(email).digest('hex').slice(0, 24);
return { json: { email, password, is_active: true, is_admin: false } };"""

AUTH_GROUP_OUT_JS = """const out = $('AuthGroup').first().json || $json || {};
let results = [];
if (Array.isArray(out.results)) results = out.results;
else if (out.results && Array.isArray(out.results.results)) results = out.results.results;
else if (Array.isArray(out)) results = out;
const target = ($('Route').first().json || {}).res?.authentik_group || '';
const g = target ? (results.find(x => x && x.name === target) || results[0]) : results[0];
if (!g || !g.pk) throw new Error('Authentik: группа не найдена' + (target ? ': ' + target : ''));
return { json: { groupUuid: g.pk, groupName: g.name } };"""

AUTH_USER_OUT_JS = """const u = (($json.results || [])[0]) || null;
if (!u) throw new Error('Authentik: пользователь не найден');
return { json: { userPk: u.pk } };"""

AUTH_ADD_JS = """const u = $('AuthUserOut').first().json || {};
return { json: { authBody: { pk: u.userPk } } };"""

AUTH_AUDIT_JS = """const route = $('Route').first().json || {};
return { json: { audit: { action: 'add_user', target: route.res.authentik_group || route.res.name,
  detail: { req: route.request_id, res: route.res.name, kind: route.kind, by: route.email } } } };"""

RECORD_AUDIT_JS = """const route = $('Route').first().json || {};
return { json: { audit: { action: 'record_only', target: route.res.name,
  detail: { req: route.request_id, res: route.res.name, kind: route.kind, by: route.email } } } };"""

COLLECT_IDS_JS = """const pickId = v => v && (v.id ? v : (v.data ? pickId(v.data) : (v.message ? pickId(v.message) : null)));
const ctx = $('BuildMsgs').all().map(i => i.json);
return $input.all().map((s, i) => {
  const c = ctx[i] || {};
  const message_id = pickId(s.json)?.id;
  if (!message_id) throw new Error('Pachca: сообщение не создано');
  return { json: { request_id: c.request_id, target_id: c.target_id,
                   entity_type: c.entity_type, entity_id: c.entity_id, message_id } };
});"""

LOAD_TARGETS_SQL = """SELECT COALESCE(json_agg(json_build_object(
    'id', id, 'entity_type', entity_type, 'entity_id', entity_id, 'title', title
  ) ORDER BY id), '[]'::json) AS targets
FROM notify_targets
WHERE active = true;"""

STORE_MSG_SQL = """INSERT INTO notify_messages (request_id, target_id, entity_type, entity_id, message_id)
VALUES ('{{ $json.request_id }}'::uuid, {{ $json.target_id }},
        '{{ $json.entity_type }}', {{ $json.entity_id }}, {{ $json.message_id }})
ON CONFLICT (request_id, entity_type, entity_id) DO UPDATE
   SET message_id = EXCLUDED.message_id, resolved = false, resolved_at = NULL;"""

REGISTER_ROLE_SQL = """WITH ins AS (
  INSERT INTO access_requests
    (requester_email, requester_authentik_id, requester_name, requester_display_name,
     request_type, resource_id, resource_type, resource_name, category, status,
     approver_group, requester_authentik_groups)
  VALUES ('{{ $('SSO').first().json.email }}',
          '{{ $('SSO').first().json.uid }}',
          '{{ $('SSO').first().json.username }}',
          '{{ $('SSO').first().json.display_name }}',
          'account', 'labid', 'account', 'LabID', 'A', 'pending_role', 'role-admin',
          '{{ JSON.stringify($('SSO').first().json.groups) }}'::jsonb)
  ON CONFLICT (requester_authentik_id, resource_id)
    WHERE status IN ('pending','pending_approval','pending_role') DO NOTHING
  RETURNING id, requester_email, requester_name, requester_display_name, resource_name,
            true AS created
)
SELECT * FROM ins
UNION ALL
SELECT ar.id, ar.requester_email, ar.requester_name, ar.requester_display_name,
       ar.resource_name, false
FROM access_requests ar
WHERE ar.requester_authentik_id = '{{ $('SSO').first().json.uid }}'
  AND ar.request_type = 'account' AND ar.resource_id = 'labid'
  AND ar.status IN ('pending','pending_approval','pending_role')
  AND NOT EXISTS (SELECT 1 FROM ins)
LIMIT 1;"""

CHECK_ACCESS_SQL = """SELECT
  EXISTS (SELECT 1 FROM access_audit
          WHERE lower(detail->>'by') = lower('{{ $json.email }}')
            AND detail->>'res' = '{{ $json.resource_name }}') AS granted,
  EXISTS (SELECT 1 FROM access_requests
          WHERE requester_authentik_id = '{{ $json.uid }}'
            AND resource_id = '{{ $json.resource_id }}'
            AND status IN ('pending','pending_approval')) AS pending,
  EXISTS (SELECT 1 FROM access_requests
          WHERE requester_authentik_id = '{{ $json.uid }}'
            AND resource_id = '{{ $json.resource_id }}'
            AND status = 'auto') AS running;"""

W5_ROUTE_JS = """const q = $json.query || {};
const raw = String(q.target || '');
const parts = raw.split(':');
const entity_type = parts[0] === 'user' ? 'user' : 'discussion';
const entity_id = Number(parts[1] || 0);
const actor = String(($('SSO').first().json.email) || '').replace(/'/g, '');
const id = Number(q.id || 0);
const title = String(q.title || '').replace(/'/g, '');
return { json: { action: String(q.action || ''), entity_type, entity_id, actor, id, title } };"""

W5_MUTATE_SQL = """WITH ins AS (
  INSERT INTO notify_targets (entity_type, entity_id, title, active, created_by)
  SELECT '{{ $json.entity_type }}', {{ $json.entity_id }}, '{{ $json.title }}', true, '{{ $json.actor }}'
  WHERE '{{ $json.action }}' = 'add'
  ON CONFLICT (entity_type, entity_id) DO UPDATE SET active = true, title = EXCLUDED.title
  RETURNING id
), del AS (
  DELETE FROM notify_targets WHERE '{{ $json.action }}' = 'delete' AND id = {{ $json.id }}
  RETURNING id
), tog AS (
  UPDATE notify_targets SET active = NOT active
   WHERE '{{ $json.action }}' = 'toggle' AND id = {{ $json.id }}
  RETURNING id
)
SELECT (SELECT count(*) FROM ins) AS added,
       (SELECT count(*) FROM del) AS deleted,
       (SELECT count(*) FROM tog) AS toggled;"""

W5_RENDER_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const pick = (o, keys) => { for (const k of keys) { if (o && Array.isArray(o[k])) return o[k]; } return []; };
const chats = pick($('FetchChats').first()?.json || {}, ['data','chats','results']);
const users = pick($('FetchUsers').first()?.json || {}, ['data','users','results']);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const chatOpts = chats.filter(c => c && c.id).map(c =>
  `<option value="discussion:${c.id}" data-t="${esc(c.name || c.id)}">${esc(c.name || ('чат ' + c.id))}</option>`).join('');
const userOpts = users.filter(u => u && u.id).map(u => {
  const nm = [u.first_name, u.last_name].filter(Boolean).join(' ') || u.nickname || u.email || ('user ' + u.id);
  return `<option value="user:${u.id}" data-t="${esc(nm)}">${esc(nm)}</option>`;
}).join('');
const rows = ($('LoadTargets').first().json.targets || []).filter(r => r && r.id);
const trs = rows.map(r => `<tr>
  <td>${r.entity_type === 'user' ? 'личка' : 'чат'}</td>
  <td>${r.entity_id}</td>
  <td>${esc(r.title)}</td>
  <td>${r.active ? 'вкл' : 'выкл'}</td>
  <td>
    <form method="GET" action="${base}/webhook/settings" style="display:inline">
      <input type="hidden" name="do" value="1">
      <input type="hidden" name="action" value="toggle"><input type="hidden" name="id" value="${r.id}">
      <button>${r.active ? 'Отключить' : 'Включить'}</button></form>
    <form method="GET" action="${base}/webhook/settings" style="display:inline" onsubmit="return confirm('Удалить?')">
      <input type="hidden" name="do" value="1">
      <input type="hidden" name="action" value="delete"><input type="hidden" name="id" value="${r.id}">
      <button>Удалить</button></form>
  </td></tr>`).join('');
const html = `<html lang="ru"><head><meta charset="utf-8"><title>Уведомления</title>
<style>
body{font-family:system-ui;padding:40px;background:#f4f4f5}
.card{background:#fff;padding:32px;border-radius:12px;max-width:760px;margin:0 auto}
table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border:1px solid #e5e7eb;padding:6px 10px;text-align:left}
select{display:block;margin:8px 0;padding:8px;width:100%}button{padding:8px 12px}
.note{color:#6b7280;font-size:13px}
</style></head><body><div class="card">
<h1>Получатели уведомлений</h1>
<p class="note">Сюда уходят заявки на роль и на доступ. Пустой список = уведомления не отправляются.</p>
<table><tr><th>Тип</th><th>ID</th><th>Метка</th><th>Статус</th><th></th></tr>
${trs || '<tr><td colspan="5">пусто</td></tr>'}</table>
<h2>Добавить</h2>
<form method="GET" action="${base}/webhook/settings">
  <input type="hidden" name="do" value="1">
  <input type="hidden" name="action" value="add"><input type="hidden" name="title" id="w5title">
  <select name="target" required onchange="document.getElementById('w5title').value=this.options[this.selectedIndex].getAttribute('data-t')||''">
    <option value="" disabled selected>Выберите чат или пользователя</option>
    <optgroup label="Чаты">${chatOpts}</optgroup>
    <optgroup label="Личные сообщения">${userOpts}</optgroup>
  </select>
  <button type="submit">Добавить</button>
</form>
<p class="note"><a href="${base}/webhook/form">← К форме доступов</a></p>
</div></body></html>`;
return { json: { html } };"""


W6_LOAD_SHARES_SQL = """WITH me AS (
  SELECT id FROM users WHERE lower(email) = lower('{{ $('SSO').first().json.email }}') LIMIT 1
)
SELECT s.id, s.path, s.vault_name, s.vault_id, s.visibility, u.email AS owner_email,
       EXISTS (SELECT 1 FROM share_members m
                 WHERE m.share_id = s.id AND m.user_id = (SELECT id FROM me)) AS is_member,
       EXISTS (SELECT 1 FROM access_requests ar
                 WHERE ar.requester_authentik_id = '{{ $('SSO').first().json.uid }}'
                   AND ar.resource_id = s.id::text
                   AND ar.status IN ('pending','pending_approval','pending_role')) AS is_pending
FROM shares s
JOIN users u ON u.id = s.owner_user_id
WHERE s.kind = 'folder'
  AND s.visibility IN ('public','protected','private')
ORDER BY s.vault_name NULLS LAST, s.path;"""

W6_SELECT_JS = """const wh = $('Webhook').first().json || {};
const share_id = String(
  wh.share_id ||
  wh.body?.share_id ||
  wh.query?.share_id ||
  $json.share_id ||
  $json.body?.share_id ||
  $json.query?.share_id ||
  ''
).trim();
if (!/^[0-9a-f-]{36}$/i.test(share_id)) throw new Error('W6: bad share_id');
return { json: { share_id } };"""

W6_CHECK_USER_SQL = """SELECT EXISTS (SELECT 1 FROM users WHERE lower(email) = lower('{{ $('SSO').first().json.email }}')) AS has_user;"""

W6_INSERT_PENDING_SQL = """WITH ins AS (
  INSERT INTO access_requests
    (requester_email, requester_authentik_id, requester_name, requester_display_name,
     request_type, resource_id, resource_type, resource_name, category, status,
     approver_group, requester_authentik_groups)
  SELECT
    '{{ $('SSO').first().json.email }}',
    '{{ $('SSO').first().json.uid }}',
    '{{ $('SSO').first().json.username }}',
    '{{ $('SSO').first().json.display_name }}',
    'access', s.id::text, 'share', s.path, 'B', 'pending_approval', 'role-admin',
    '{{ JSON.stringify($('SSO').first().json.groups || []) }}'::jsonb
  FROM shares s
  WHERE s.id = '{{ $('Select').first().json.share_id }}'::uuid
    AND s.kind = 'folder'
    AND s.visibility IN ('public','protected','private')
    AND NOT EXISTS (
      SELECT 1 FROM share_members m
      JOIN users u2 ON u2.id = m.user_id
      WHERE m.share_id = s.id AND lower(u2.email) = lower('{{ $('SSO').first().json.email }}'))
    AND NOT EXISTS (
      SELECT 1 FROM access_requests ar
      WHERE ar.requester_authentik_id = '{{ $('SSO').first().json.uid }}'
        AND ar.resource_id = s.id::text
        AND ar.status IN ('pending','pending_approval','pending_role'))
  ON CONFLICT (requester_authentik_id, resource_id)
    WHERE status IN ('pending','pending_approval','pending_role') DO NOTHING
  RETURNING id, requester_email, requester_name, requester_display_name, resource_name, true AS created
)
SELECT * FROM ins
UNION ALL
SELECT ar.id, ar.requester_email, ar.requester_name, ar.requester_display_name, ar.resource_name, false
FROM access_requests ar
WHERE ar.requester_authentik_id = '{{ $('SSO').first().json.uid }}'
  AND ar.resource_id = lower('{{ $('Select').first().json.share_id }}')
  AND ar.status IN ('pending','pending_approval','pending_role')
  AND NOT EXISTS (SELECT 1 FROM ins)
LIMIT 1;"""

W6_RENDER_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const rows = $input.all().map(i => i.json).filter(r => r && r.id);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const pw = 'evc-' + require('crypto').createHmac('sha256', $env.RELAY_PW_SECRET).update(String($('SSO').first().json.email || '').toLowerCase()).digest('hex').slice(0, 24);
const trs = rows.map(r => {
  let st;
  if (r.is_member) st = '<span class="ok">уже есть доступ</span>';
  else if (r.is_pending) st = '<span class="pending">заявка на рассмотрении</span>';
    else st = '<form method="GET" action="' + base + '/webhook/folder-catalog" style="display:inline">'
    + '<input type="hidden" name="share_id" value="' + esc(r.id) + '"><button class="btn">Запросить доступ</button></form>';
  return '<tr><td>' + esc(r.path) + '</td><td>' + esc(r.vault_name || '') + '</td><td>' + esc(r.owner_email || '') + '</td><td>' + st + '</td></tr>';
}).join('');
const html = `<html lang="ru"><head><meta charset="utf-8"><title>Relay-папки</title>
<style>
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Ubuntu,sans-serif;padding:40px;background:#f4f4f5}
.card{background:#fff;padding:32px;border-radius:12px;max-width:980px;margin:0 auto;box-shadow:0 1px 2px rgba(0,0,0,.04)}
h1{margin:0 0 8px 0;font-size:22px}
h2{margin:28px 0 12px 0;font-size:18px}
.note{color:#6b7280;font-size:13px;margin:0 0 16px 0}
.pw-box{display:flex;align-items:center;gap:10px;background:#f9fafb;border:1px solid #e5e7eb;border-radius:10px;padding:10px 12px;max-width:520px}
.pw-text{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:14px;word-break:break-all;flex:1}
.pw-hidden{filter:blur(6px);-webkit-filter:blur(6px);user-select:none}
.btn{padding:7px 12px;border:1px solid #d1d5db;background:#fff;border-radius:8px;cursor:pointer}
.btn:hover{background:#f9fafb}
.toggle{padding:7px 10px;border:1px solid #d1d5db;background:#fff;border-radius:8px;cursor:pointer;white-space:nowrap}
.toggle:hover{background:#f9fafb}
table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border:1px solid #e5e7eb;padding:8px 12px;text-align:left}
th{background:#f9fafb;font-weight:600}
.ok{color:#065f46}
.pending{color:#92400e}
a{color:#2563eb;text-decoration:none}
a:hover{text-decoration:underline}
</style></head><body><div class="card">
<h1>Relay-доступ к папкам</h1>
<p class="note">Сгенерированный пароль используется для подключения в EVC Relay.</p>
<h2>Ваш relay-пароль</h2>
<div class="pw-box">
  <span id="pw" class="pw-text pw-hidden">${esc(pw)}</span>
  <button class="toggle" type="button" onclick="togglePw()">Показать</button>
</div>
<script>
function togglePw(){
  const el = document.getElementById('pw');
  const btn = event.currentTarget || event.target;
  if(el.classList.contains('pw-hidden')){
    el.classList.remove('pw-hidden');
    btn.textContent = 'Скрыть';
  }else{
    el.classList.add('pw-hidden');
    btn.textContent = 'Показать';
  }
}
</script>
<h2>Доступные relay-папки</h2>
<table>
  <thead><tr><th>Путь</th><th>Хранилище</th><th>Владелец</th><th>Статус</th></tr></thead>
  <tbody>
    ${trs || '<tr><td colspan="4">Папок не найдено</td></tr>'}
  </tbody>
</table>
<p class="note"><a href="${base}/webhook/form">← К форме доступов</a></p>
</div></body></html>`;
return { json: { html } };"""
# ------------------------------------------------------------------ W7
W7_LOAD_SHARES_SQL = """SELECT s.id, s.path, s.vault_name, s.vault_id, s.visibility, s.owner_user_id,
       u.email AS owner_email
FROM shares s
JOIN users u ON u.id = s.owner_user_id
WHERE s.kind = 'folder'
ORDER BY s.vault_name NULLS LAST, s.path;"""

W7_LOAD_MEMBERS_SQL = """SELECT sm.share_id, sm.user_id, sm.role, sm.created_at,
       u.email, u.id AS cp_user_id
FROM share_members sm
LEFT JOIN users u ON u.id = sm.user_id
ORDER BY sm.created_at DESC;"""

W7_ROUTE_ACTION_JS = """const q = $json.query || {};
const actor = String(($('SSO').first().json.email) || '').replace(/'/g, '');
const tab = String(q.tab || 'users');
const action = String(q.action || '');
const user_pk = q.user_pk || '';
const group_id = q.group_id || '';
const share_id = q.share_id || '';
const member_user_id = q.member_user_id || '';
const vw_user_id = q.vw_user_id || '';
const vw_email = q.vw_email || '';
const org_user_id = q.org_user_id || q.vw_user_id || '';
const collection_id = q.collection_id || '';
return { json: { tab, action, user_pk, group_id, share_id, member_user_id, vw_user_id, vw_email, org_user_id, collection_id, actor } };"""

W7_MUTATE_SQL = """WITH revoke AS (
  DELETE FROM share_members
   WHERE '{{ $json.action }}' = 'revoke_member'
     AND share_id = '{{ $json.share_id }}'::uuid
     AND user_id = '{{ $json.member_user_id }}'::uuid
  RETURNING user_id
), clr_pending AS (
  DELETE FROM access_requests
   WHERE '{{ $json.action }}' = 'revoke_member'
     AND resource_type = 'share'
     AND resource_id = '{{ $json.share_id }}'
     AND lower(requester_email) IN (
       SELECT lower(email) FROM users WHERE id = '{{ $json.member_user_id }}'::uuid
     )
  RETURNING id
)
SELECT (SELECT count(*) FROM revoke) AS revoked, (SELECT count(*) FROM clr_pending) AS pending_cleared;"""

# ------------------------------------------------------------------ W7 Vaultwarden
W7_VW_TOKEN_OUT_JS = """const r = $json || {};
const token = r.access_token || r.accessToken || '';
if (!token) throw new Error('vw: no access_token');
return { json: { vwToken: token } };"""

W7_RENDER_JS = """const base = ($env.N8N_WEBHOOK_URL || ('https://' + ($env.N8N_HOST || ''))).replace(/\\/$/, '');
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const tab = ($json.tab || 'users');
const akUsers = $json.ak_users || [];
const akGroups = $json.ak_groups || [];
const shares = $json.shares || [];
const members = $json.members || [];
const vwUsers = Array.isArray($json.vw_users) ? $json.vw_users : (Array.isArray($json.vwUsers) ? $json.vwUsers : []);
const vwCollections = Array.isArray($json.vw_collections) ? $json.vw_collections : [];
const vwColMap = {};
for (const c of vwCollections) {
  if (!c) continue;
  const cid = c.id || c.uuid || c.collectionId || c.collectionUuid;
  if (cid) {
    vwColMap[String(cid)] = c;
    // иногда совпадение может быть по другим ключам
    if (c.externalId) vwColMap[String(c.externalId)] = c;
  }
}
const isEnc = (n) => {
  if (typeof n !== 'string') return true;
  const s = n.trim();
  if (!s) return true;
  if (s.startsWith('2.')) return true;
  if (s.includes('|')) return true;
  if (s.length > 60 && /^[A-Za-z0-9+/=_-]+$/.test(s)) return true;
  return false;
};
const sso = $('SSO').first().json || {};
const groupOpts = akGroups.map(g => `<option value="${esc(g.pk)}">${esc(g.name)}</option>`).join('');
const userRows = akUsers.map(u => {
  const groups = (u.groups_obj || []).map(g=>g.name).join(', ');
  const userGroups = u.groups_obj || [];
  let groupsBlock = '';
  if (userGroups.length) {
    const opts = userGroups.map(g => {
      const isVw = /vaultwarden/i.test(g.name);
      return `<option value="${esc(g.pk)}">${esc(g.name)}${isVw ? ' [Vaultwarden]' : ''}</option>`;
    }).join('');
    groupsBlock = `<form method="GET" action="${base}/webhook/admin-users" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap" onsubmit="return confirm('Удалить пользователя из выбранной группы?')">
      <input type="hidden" name="tab" value="users">
      <input type="hidden" name="do" value="1">
      <input type="hidden" name="action" value="remove_from_group">
      <input type="hidden" name="user_pk" value="${esc(u.pk)}">
      <select name="group_id" required style="padding:6px 10px;border:1px solid #d1d5db;border-radius:8px">${opts}</select>
      <button class="btn">Удалить из группы</button>
    </form>`;
  } else {
    groupsBlock = `<span class="note">Не состоит ни в одной управляемой группе</span>`;
  }

  return `<tr>
    <td>${esc(u.email || '-')}</td>
    <td>${esc(u.username||'-')}</td>
    <td>${esc(groups||'-')}</td>
    <td>${u.is_active ? 'вкл' : 'выкл'}</td>
    <td>
      <details>
        <summary>Управление</summary>
        <div style="margin-top:10px;display:flex;flex-direction:column;gap:12px">
          <div>
            <div style="font-size:13px;color:#4b5563;margin-bottom:6px">Группы пользователя</div>
            ${groupsBlock}
          </div>
          <div style="padding-top:10px;border-top:1px solid #f3f4f6">
            <form method="GET" action="${base}/webhook/admin-users" style="display:inline" onsubmit="return confirm('ВНИМАНИЕ: удалить пользователя ${esc(u.username||u.email)} из Authentik БЕЗВОЗВРАТНО?')">
              <input type="hidden" name="tab" value="users">
              <input type="hidden" name="do" value="1">
              <input type="hidden" name="action" value="delete_user">
              <input type="hidden" name="user_pk" value="${esc(u.pk)}">
              <button class="btn danger">Удалить пользователя</button>
            </form>
          </div>
        </div>
      </details>
    </td>
  </tr>`;
}).join('');

const shareRows = shares.map(s => {
  const list = members.filter(m => m.share_id === s.id).map(m => `<li>${esc(m.email||m.user_id)} [${esc(m.role)}] 
    <form method="GET" action="${base}/webhook/admin-users" style="display:inline" onsubmit="return confirm('Отозвать доступ?')">
      <input type="hidden" name="tab" value="shares">
      <input type="hidden" name="do" value="1">
      <input type="hidden" name="action" value="revoke_member">
      <input type="hidden" name="share_id" value="${esc(s.id)}">
      <input type="hidden" name="member_user_id" value="${esc(m.user_id)}">
      <button class="btn small">Отозвать</button>
    </form></li>`).join('') || '<li>нет участников</li>';
  return `<tr><td>${esc(s.path)}</td><td>${esc(s.vault_name||'')}</td><td>${esc(s.owner_email)}</td><td>${esc(s.visibility)}</td><td><ul class="list">${list}</ul></td></tr>`;
}).join('');

const html = `<html lang="ru"><head><meta charset="utf-8"><title>Админка - пользователи и доступы</title>
<style>
body{font-family:system-ui;padding:40px;background:#f4f4f5}
.card{background:#fff;padding:32px;border-radius:12px;max-width:1180px;margin:0 auto}
.tabs{display:flex;gap:8px;margin:16px 0}
.tab{padding:8px 14px;border:1px solid #d1d5db;border-radius:999px;text-decoration:none;color:#111}
.tab.active{background:#111;color:#fff;border-color:#111}
table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border:1px solid #e5e7eb;padding:8px 12px;text-align:left}
th{background:#f9fafb}
.btn{padding:6px 10px;border:1px solid #d1d5db;background:#fff;border-radius:8px;cursor:pointer;transition:all .15s ease}
.btn:hover{background:#f9fafb}
.btn.small{padding:4px 8px;font-size:12px}
.btn.danger{background:#dc2626;color:#fff;border-color:#dc2626;font-weight:500}
.btn.danger:hover{background:#b91c1c;border-color:#b91c1c}
.list{margin:6px 0;padding-left:18px;display:flex;flex-direction:column;gap:6px}
.note{color:#6b7280;font-size:13px}
</style></head><body><div class="card">
<h1>Управление пользователями и доступом к папкам</h1>
<p class="note">Текущий админ: ${esc(sso.email)} (${esc(sso.role)})</p>
<div class="tabs">
  <a class="tab ${tab==='users'?'active':''}" href="${base}/webhook/admin-users?tab=users">Пользователи Authentik</a>
  <a class="tab ${tab==='shares'?'active':''}" href="${base}/webhook/admin-users?tab=shares">Доступ к папкам</a>
  <a class="tab ${tab==='vaultwarden'?'active':''}" href="${base}/webhook/admin-users?tab=vaultwarden">Vaultwarden</a>
</div>
${tab==='users'? `<table><thead><tr><th>Email</th><th>Username</th><th>Группы</th><th>Статус</th><th>Действия</th></tr></thead><tbody>${userRows||'<tr><td colspan="5">пусто</td></tr>'}</tbody></table>`:''}
${tab==='shares'? `<table><thead><tr><th>Путь</th><th>Хранилище</th><th>Владелец</th><th>Видимость</th><th>Участники</th></tr></thead><tbody>${shareRows||'<tr><td colspan="5">пусто</td></tr>'}</tbody></table>`:''}
${tab==='vaultwarden'? `<table><thead><tr><th>Email</th><th>Имя</th><th>Доступ ко всем</th><th>Коллекции</th><th>Действия</th></tr></thead><tbody>${
  vwUsers.length ? vwUsers.map(v => {
    const email = v.email || v.userEmail || '';
    const name  = v.name  || v.userName  || '';
    const id    = v.id || v.organizationUserId || v.userId;
    const accessAll = v.accessAll === true;
    const userCols = Array.isArray(v.collections) ? v.collections : [];
    let colsHtml = '';
    if (accessAll) {
      colsHtml = '<span class="note">Все коллекции</span>';
    } else if (userCols.length === 0) {
      colsHtml = '<span class="note">Нет доступа к коллекциям</span>';
    } else {
      colsHtml = '<ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px">' + userCols.map(uc => {
        const cid = uc.id || uc.collectionId || uc.collectionUuid || uc;
        const ckey = String(cid);
        let cobj = vwColMap[ckey];
        if (!cobj && uc.organizationId && uc.id) {
          cobj = vwColMap[String(uc.id)];
        }
        let cname = ckey;
        if (cobj) {
          let nm = cobj.name || cobj.collectionName || cobj.externalId;
          if (nm && !isEnc(nm)) {
            cname = nm;
          } else {
            cname = 'Коллекция ' + ckey.slice(-6).toUpperCase();
          }
        } else {
          cname = 'Коллекция ' + ckey.slice(-6).toUpperCase();
        }
        return `<li>${esc(cname)} <form method="GET" action="${base}/webhook/admin-users" style="display:inline" onsubmit="return confirm('Убрать пользователя ${esc(email)} из коллекции ${esc(cname)}?')">
          <input type="hidden" name="tab" value="vaultwarden">
          <input type="hidden" name="do" value="1">
          <input type="hidden" name="action" value="revoke_vaultwarden_collection">
          <input type="hidden" name="org_user_id" value="${esc(id)}">
          <input type="hidden" name="collection_id" value="${esc(cid)}">
          <button class="btn small">Убрать</button>
        </form></li>`;
      }).join('') + '</ul>';
    }
    return `<tr>
      <td>${esc(email)}</td>
      <td>${esc(name)}</td>
      <td>${accessAll ? 'Да' : 'Нет'}</td>
      <td>${colsHtml}</td>
      <td>
        <form method="GET" action="${base}/webhook/admin-users" style="display:inline" onsubmit="return confirm('Отозвать доступ пользователя ${esc(email)} из организации Vaultwarden полностью? Это действие необратимо.')">
          <input type="hidden" name="tab" value="vaultwarden">
          <input type="hidden" name="do" value="1">
          <input type="hidden" name="action" value="revoke_vaultwarden">
          <input type="hidden" name="vw_user_id" value="${esc(id)}">
          <input type="hidden" name="vw_email" value="${esc(email)}">
          <button class="btn danger">Отозвать из организации</button>
        </form>
      </td>
    </tr>`;
  }).join('') : '<tr><td colspan="5">Пользователи не найдены или организация не настроена</td></tr>'
}</tbody></table>` : ''}
<p class="note"><a href="${base}/webhook/form">← К форме доступов</a></p>
</div></body></html>`;
return { json: { html } };"""
# ------------------------------------------------------------------ W1
def build_w1():
    j = []
    n1 = wb("Webhook", "folder-catalog", "GET,POST", (0, 0)); j.append(n1)
    n2 = code("SSO", SSO_JS, (240, 0)); j.append(n2)
    n3 = code("Catalog", CATALOG_JS, (480, 0)); j.append(n3)
    n2b = ifn("HasRole", "={{ Boolean($('SSO').first().json.role) }}", "true", (720, 0)); j.append(n2b)

    # --- ветка: роль есть -> авто-выдача (идемпотентно)
    n4 = pg("Register", """WITH ins AS (
  INSERT INTO access_requests
    (requester_email, requester_authentik_id, requester_name, requester_display_name,
     request_type, resource_id, resource_type, resource_name, category, status,
     approver_group, requester_authentik_groups)
  SELECT '{{ $('SSO').first().json.email }}',
         '{{ $('SSO').first().json.uid }}',
         '{{ $('SSO').first().json.username }}',
         '{{ $('SSO').first().json.display_name }}',
         'account', 'labid', 'account', 'LabID', 'A', 'auto', 'role-admin',
         '{{ JSON.stringify($('SSO').first().json.groups) }}'::jsonb
  WHERE NOT EXISTS (
    SELECT 1 FROM access_requests ar
    WHERE ar.requester_authentik_id = '{{ $('SSO').first().json.uid }}'
      AND ar.request_type = 'account' AND ar.resource_id = 'labid'
  )
  ON CONFLICT (requester_authentik_id, resource_id) WHERE status = 'auto' DO NOTHING
  RETURNING id
)
SELECT id FROM ins
UNION ALL
SELECT id FROM access_requests ar
WHERE ar.requester_authentik_id = '{{ $('SSO').first().json.uid }}'
  AND ar.request_type = 'account' AND ar.resource_id = 'labid'
  AND NOT EXISTS (SELECT 1 FROM ins)
LIMIT 1;""", (960, -200)); j.append(n4)
    nGr = pg("Grants", """SELECT COALESCE(string_agg(DISTINCT detail->>'res', ','), '') AS granted
FROM access_audit
WHERE lower(detail->>'by') = lower('{{ $('SSO').first().json.email }}');""",
             (1140, -200)); j.append(nGr)
    n5 = code("Plan", W1_PLAN_JS, (1320, -200), for_all=True); j.append(n5)
    nMA = pg("MarkAuto", """WITH upd AS (
  UPDATE access_requests
     SET status = 'auto'
   WHERE id = '{{ $('Register').first().json.id }}'::uuid
     AND status IN ('pending','pending_role','pending_approval')
   RETURNING id
)
SELECT id FROM upd
UNION ALL
SELECT id FROM access_requests
WHERE id = '{{ $('Register').first().json.id }}'::uuid
  AND NOT EXISTS (SELECT 1 FROM upd)
LIMIT 1;""", (1500, -200)); j.append(nMA)
    n6 = ifn("IsEmpty", "={{ $json.empty }}", "true", (1680, -200)); j.append(n6)
    n10 = code("ProvPayload", W1_PROV_PAYLOAD_JS, (1920, -320)); j.append(n10)
    n7 = execwf("Provision", W4_ID, (2160, -320)); j.append(n7)
    n8c, n8 = w1page("RespondOK", "granted", (2400, -320), 200)
    j.append(n8c); j.append(n8)
    n9c, n9 = w1page("RespondEmpty", "empty", (1920, -40), 200)
    j.append(n9c); j.append(n9)

    # --- ветка: роли нет -> заявка на роль (идемпотентно) + рассылка
    nR1 = pg("RegisterRole", REGISTER_ROLE_SQL, (960, 260)); j.append(nR1)
    nRC = ifn("RoleCreated", "={{ $json.created }}", "true", (1140, 260)); j.append(nRC)
    nREXc, nREX = w1page("RespondRoleExists", "role_exists", (1320, 440), 200)
    j.append(nREXc); j.append(nREX)
    nLT = pg("LoadTargets", LOAD_TARGETS_SQL, (1320, 140)); j.append(nLT)
    nBM = code("BuildMsgs", W1_ROLE_MSG_JS, (1500, 140), for_all=True); j.append(nBM)
    nHT = ifn("HasTargets", "={{ !$json.empty }}", "true", (1680, 140)); j.append(nHT)
    nRNOc, nRNO = w1page("RespondNoTargets", "role_none", (1860, 320), 200)
    j.append(nRNOc); j.append(nRNO)
    nR3 = http("PachcaRoleSend", "https://api.pachca.com/api/shared/v1/messages", "POST",
               (1860, 0), bearer="pachca",
               body={"sendBody": True, "specifyBody": "json",
                     "jsonBody": "={{ JSON.stringify({ message: $json.message }) }}"})
    nR3["parameters"]["options"] = {"retryOnFail": True, "maxTries": 6,
                                    "waitBetweenTries": 2000, "backoff": "exponential"}
    j.append(nR3)
    nR4 = code("CollectIds", COLLECT_IDS_JS, (2040, 0), for_all=True); j.append(nR4)
    nR5 = pg("StoreMsgIds", STORE_MSG_SQL, (2220, 0)); j.append(nR5)
    nR6c, nR6 = w1page("RespondRole", "role_sent", (2400, 0), 200)
    j.append(nR6c); j.append(nR6)

    wire(n1, n2); wire(n2, n3); wire(n3, n2b)
    wire(n2b, n4, 0)    # TRUE (роль есть) -> авто-выдача
    wire(n4, nGr); wire(nGr, n5); wire(n5, nMA); wire(nMA, n6)
    wire(n6, n9c, 0)
    wire(n9c, n9)
    wire(n6, n10, 1)
    wire(n10, n7); wire(n7, n8c); wire(n8c, n8)
    wire(n2b, nR1, 1)
    wire(nR1, nRC)
    wire(nRC, nLT, 0)
    wire(nRC, nREXc, 1)
    wire(nREXc, nREX)
    wire(nLT, nBM); wire(nBM, nHT)
    wire(nHT, nR3, 0)
    wire(nHT, nRNOc, 1)
    wire(nRNOc, nRNO)
    wire(nR3, nR4); wire(nR4, nR5); wire(nR5, nR6c); wire(nR6c, nR6)
    return wf("W1-Onboarding", W1_ID, j)


# ------------------------------------------------------------------ W2
def build_w2():
    def R(name, kind, status, pos):
        js = W2_RESULT_JS.replace("@@KIND@@", kind).replace("@@CODE@@", str(status))
        return code(name, js, pos)

    j = []
    n1 = wb("Webhook", "form", "GET,POST", (0, 0)); j.append(n1)
    n1b = code("ParseReq", W2_PARSE_JS, (120, 0)); j.append(n1b)
    n2 = code("SSO", SSO_JS, (240, 0)); j.append(n2)
    n3 = code("Catalog", CATALOG_JS, (480, 0)); j.append(n3)
    nAkU = http("AKUserFresh", "=" + AUTHENTIK_URL + "/api/v3/core/users/?search={{ encodeURIComponent($('SSO').first().json.email) }}", "GET", (660, 120), bearer="authentik")
    nAkM = code("AKUserMerge", """const sso = $('SSO').first().json || {};
    let groups = Array.isArray(sso.groups) ? sso.groups.slice() : [];
    try {
      const raw = $json;
      const res = raw && (raw.results || raw.data || raw);
      const arr = Array.isArray(res) ? res : (res && Array.isArray(res.results) ? res.results : []);
      const email = String(sso.email || '').toLowerCase();
      const u = arr.find(x => String(x.email || '').toLowerCase() === email) || arr[0];
      if (u) {
        if (Array.isArray(u.groups_obj) && u.groups_obj.length) {
          groups = u.groups_obj.map(g => g && g.name).filter(Boolean);
        } else if (Array.isArray(u.groups) && u.groups.length) {
          groups = u.groups.filter(g => typeof g === 'string');
        }
      }
    } catch(e) {}
    if (!groups.length && Array.isArray(sso.groups)) groups = sso.groups.slice();
    const role = groups.find(g => String(g).startsWith('role-')) || sso.role || '';
    return [{ json: { ...sso, groups, role, groups_fresh: groups.length > 0 } }];
    """, (840, 120))
    j.append(nAkU); j.append(nAkM)

    # --- ВСЕГДА собираем актуальный доступ (группы из SSO + Vaultwarden)
    nVwT1 = http("VWTokenW2", "http://vaultwarden/identity/connect/token", "POST", (660, -520),
                content_type="form-urlencoded",
                body={"sendBody": True, "specifyBody": "keypair",
                      "bodyParameters": {"parameters": [
                          {"name": "grant_type", "value": "client_credentials"},
                          {"name": "client_id", "value": "={{ $env.VAULTWARDEN_API_CLIENT_ID }}"},
                          {"name": "client_secret", "value": "={{ $env.VAULTWARDEN_API_CLIENT_SECRET }}"},
                          {"name": "scope", "value": "api"},
                          {"name": "device_identifier", "value": "9d1a2b3c-w2-check-0001"},
                          {"name": "device_name", "value": "lab-n8n-w2"},
                          {"name": "device_type", "value": "API"}]}})
    j.append(nVwT1)
    nVwT2 = code("VWTokenOut", W7_VW_TOKEN_OUT_JS, (840, -520)); j.append(nVwT2)
    nVwS1 = http("VWSyncW2", "http://vaultwarden/api/sync", "GET", (1080, -520), bearer="vw"); j.append(nVwS1)
    nVwO  = code("VWGetOrgW2", W7_VW_GET_ORG_JS, (1260, -520)); j.append(nVwO)
    nVwU  = http("VWListUsersW2", "=http://vaultwarden/api/organizations/{{ $('VWGetOrgW2').first().json.orgId }}/users?includeCollections=true", "GET", (1440, -520), bearer="vw"); j.append(nVwU)
    nVwM  = code("VWMatchW2", """const email = String($('SSO').first().json.email || '').toLowerCase();
const res = $json;
let users = [];
if (Array.isArray(res)) users = res;
else if (Array.isArray(res?.data)) users = res.data;
else if (Array.isArray(res?.users)) users = res.users;
const u = users.find(x => String(x.email || '').toLowerCase() === email);
if (u && u.accessAll === true) {
  return [{ json: { vw_access_all: true, vw_has: [] } }];
}
const out = [];
if (u && Array.isArray(u.collections)) {
  for (const c of u.collections) {
    const cid = typeof c === 'string' ? c : (c.id || c.collectionId || c.collectionUuid);
    if (cid) out.push(String(cid));
  }
}
return [{ json: { vw_access_all: false, vw_has: out } }];
""", (1620, -520)); j.append(nVwM)
    nCur  = code("CurrentAccess", """const sso = $('SSO').first().json || {};
const fresh = $('AKUserMerge').first()?.json || {};
const vm  = $('VWMatchW2').first()?.json || {};
const req = $('ParseReq').first().json || {};
const base = { ...req };
const groups = Array.isArray(fresh.groups) && fresh.groups.length ? fresh.groups : (Array.isArray(sso.groups) ? sso.groups : []);
return [{ json: {
  ...base,
  current_access: {
    groups: groups,
    vw_access_all: vm.vw_access_all === true,
    vw_has: Array.isArray(vm.vw_has) ? vm.vw_has.map(x=>String(x).toLowerCase()) : [],
    email: fresh.email || sso.email || '',
    uid: fresh.uid || sso.uid || ''
  }
} }];
""", (1800, -520)); j.append(nCur)

    n4  = ifn("IsPOST", "={{ Boolean($json.r_resource) }}", "", (1980, 0), ("boolean", "true")); j.append(n4)

    # --- GET: форма с пометками «уже выдан / на рассмотрении»
    nFS = pg("FormState", FORM_STATE_SQL, (960, -340)); j.append(nFS)
    n5  = code("RenderForm", W2_FORM_HTML_JS, (1140, -340)); j.append(n5)
    n6  = respond("RespondHTML", "text", "={{ $json.html }}", (1320, -340), 200,
                  content_type="text/html; charset=utf-8"); j.append(n6)

    # --- POST: выбор ресурса
    n7   = code("Select", W2_SELECT_JS, (960, 0)); j.append(n7)
    n8   = ifn("IsDeny", "={{ $json.decision }}", "deny", (1140, 0), ("string", "equals")); j.append(n8)
    nRd  = R("RenderDeny", "deny", 403, (1320, -60)); j.append(nRd)

    # --- проверка "уже выдан" по АКТУАЛЬНОМУ доступу
    nChkGrant = code("CheckGrantActual", """const sel = $('Select').first().json || {};
const ca  = $('CurrentAccess').first()?.json?.current_access || {};
const cat = $('Catalog').first().json || {};
const r   = (cat.resources||[]).find(x=>x.id===sel.resource_id) || sel;
const groups = Array.isArray(ca.groups) ? ca.groups : [];
let granted = false;
if (r.category === 'A' && r.authentik_group) {
  granted = groups.includes(r.authentik_group);
} else if (r.category === 'B' && r.vaultwarden_collection_uuid) {
  const cu = String(r.vaultwarden_collection_uuid).toLowerCase();
  const vwHas = Array.isArray(ca.vw_has) ? ca.vw_has : [];
  granted = ca.vw_access_all === true || vwHas.includes(cu);
} else if (r.authentik_group) {
  granted = groups.includes(r.authentik_group);
}
return [{ json: { ...sel, granted: !!granted } }];
""", (1320, 140)); j.append(nChkGrant)
    nCg  = ifn("IsGranted", "={{ $json.granted }}", "true", (1500, 140)); j.append(nCg)
    nRg  = R("RenderGranted", "granted", 200, (1680, 80)); j.append(nRg)

    # --- dedup по заявкам (pending/running) оставляем как есть
    nCA  = pg("CheckAccess", CHECK_ACCESS_SQL, (1680, 200)); j.append(nCA)
    nCAp = ifn("IsAlreadyPending", "={{ $json.pending }}", "true", (1860, 240)); j.append(nCAp)
    nRp  = R("RenderPending", "pending", 200, (2040, 180)); j.append(nRp)
    nChkRun = code("CheckRunningActual", """const ca = $('CurrentAccess').first()?.json?.current_access || {};
const sel = $('Select').first().json || {};
const groups = Array.isArray(ca.groups) ? ca.groups : [];
let hasNow = false;

if (sel.category === 'A' && sel.authentik_group) {
  hasNow = groups.includes(sel.authentik_group);
} else if (sel.category === 'B' && sel.vaultwarden_collection_uuid) {
  const cu = String(sel.vaultwarden_collection_uuid).toLowerCase();
  const vwHas = Array.isArray(ca.vw_has) ? ca.vw_has : [];
  hasNow = ca.vw_access_all === true || vwHas.includes(cu);
} else if (sel.authentik_group) {
  hasNow = groups.includes(sel.authentik_group);
}

// Если доступа сейчас НЕТ, но висит старая auto-заявка - игнорируем её
// Пользователь сможет запросить доступ заново
if ($json.running && !hasNow) {
  return [{ json: { granted: false, pending: false, running: false } }];
}

return [{ json: { granted: false, pending: false, running: false } }];
""", (2040, 340)); j.append(nChkRun)
    nCAr = ifn("IsRunning", "={{ $json.running }}", "true", (2220, 340)); j.append(nCAr)
    nRr  = R("RenderRunning", "running", 200, (2400, 280)); j.append(nRr)

    n10 = ifn("IsAuto", "={{ $('Select').first().json.decision }}", "auto", (2040, 420), ("string", "equals")); j.append(n10)
    # --- auto: создание control-plane account (email + auto password) -> provision
    n11 = pg("InsertAuto", W2_INSERT_AUTO_SQL, (2220, 360)); j.append(n11)
    n11c = ifn("IsNewAuto", "={{ $json.created }}", "true", (2400, 360)); j.append(n11c)
    n11cFix = code("IsNewAutoOrStale", """const created = $json.created === true;
if (created) return [{ json: { proceed: true } }];
// Проверяем, есть ли доступ сейчас
const ca = $('CurrentAccess').first()?.json?.current_access || {};
const sel = $('Select').first().json || {};
const groups = Array.isArray(ca.groups) ? ca.groups : [];
let hasNow = false;
if (sel.category === 'A' && sel.authentik_group) {
  hasNow = groups.includes(sel.authentik_group);
} else if (sel.category === 'B' && sel.vaultwarden_collection_uuid) {
  const cu = String(sel.vaultwarden_collection_uuid).toLowerCase();
  const vwHas = Array.isArray(ca.vw_has) ? ca.vw_has : [];
  hasNow = ca.vw_access_all === true || vwHas.includes(cu);
} else if (sel.authentik_group) {
  hasNow = groups.includes(sel.authentik_group);
}
// Если доступа нет - это старая auto-запись, можно запускать провижн заново
if (!hasNow) return [{ json: { proceed: true, stale: true } }];
return [{ json: { proceed: false } }];
""", (2580, 440)); j.append(n11cFix)
    n11cFixIf = ifn("CanProceedAuto", "={{ $json.proceed }}", "true", (2760, 440)); j.append(n11cFixIf)
    nIsObs = ifn("IsObsidian", "={{ $('Select').first().json.resource_id }}", "obsidian", (2580, 200), ("string", "equals")); j.append(nIsObs)
    n11b = code("ProvPayload", W2_PROV_PAYLOAD_JS, (2820, 320)); j.append(n11b)
    nChkCP = pg("CheckCPUser", W2_CHECK_CP_USER_SQL, (2820, 80)); nChkCP["alwaysOutputData"] = True; j.append(nChkCP)
    nCPExists = ifn("CPUserExists", "={{ Boolean($json.id) }}", "true", (3060, 80), ("boolean", "true")); j.append(nCPExists)
    nRP = code("RelayPw", RELAY_PW_JS, (3300, -40)); j.append(nRP)
    n11g = http("GetAdminJWT", "http://control_plane:8000/v1/auth/login", "POST", (3540, -40),
            body={"sendBody": True, "specifyBody": "json",
                  "jsonBody": "={{ JSON.stringify({ email: $env.CONTROL_PLANE_ADMIN_EMAIL, password: $env.CONTROL_PLANE_ADMIN_PASS }) }}"})
    j.append(n11g)
    n11u = http("CreateControlPlaneUser", "http://control_plane:8000/v1/admin/users", "POST", (3780, -40),
            headers=[("Authorization", "={{ 'Bearer ' + $('GetAdminJWT').first().json.access_token }}")],
            body={"sendBody": True, "specifyBody": "json",
                  "jsonBody": "={{ JSON.stringify($('RelayPw').first().json) }}"}); j.append(n11u)
    n12 = execwf("Provision", W4_ID, (3060, 320)); j.append(n12)
    nRa = R("RespondAuto", "auto", 200, (3300, 320)); j.append(nRa)

    # --- approve: идемпотентная заявка + рассылка
    n14 = pg("InsertPending", W2_INSERT_PENDING_SQL, (2220, 700)); j.append(n14)
    n14c = ifn("IsNewPending", "={{ $json.created }}", "true", (2400, 700)); j.append(n14c)
    nLT = pg("LoadTargets", LOAD_TARGETS_SQL, (2580, 700)); j.append(nLT)
    nBM = code("BuildMsgs", PACHCA_MSG_JS, (2760, 700), for_all=True); j.append(nBM)
    nHT = ifn("HasTargets", "={{ !$json.empty }}", "true", (2940, 700)); j.append(nHT)
    n16 = http("PachcaSend", "https://api.pachca.com/api/shared/v1/messages", "POST",
               (3120, 700), bearer="pachca",
               body={"sendBody": True, "specifyBody": "json",
                     "jsonBody": "={{ JSON.stringify({ message: $json.message }) }}"})
    n16["parameters"]["options"] = {"retryOnFail": True, "maxTries": 6,
                                    "waitBetweenTries": 2000, "backoff": "exponential"}
    j.append(n16)
    n17 = code("CollectIds", COLLECT_IDS_JS, (3300, 700), for_all=True); j.append(n17)
    n18 = pg("StoreMsgIds", STORE_MSG_SQL, (3480, 700)); j.append(n18)
    nRs = R("RenderSent", "sent", 202, (3660, 700)); j.append(nRs)
    nRn = R("RenderNoTargets", "none", 200, (3120, 900)); j.append(nRn)

    # --- единый HTML-ответ (код берётся из $json.code)
    nRR = respond("RespondResult", "text", "={{ $json.html }}", (3840, 260), 200,
                  content_type="text/html; charset=utf-8")
    nRR["parameters"]["responseCode"] = "={{ $json.code }}"
    j.append(nRR)

    wire(n1, n1b); wire(n1b, n2); wire(n2, nAkU); wire(nAkU, nAkM); wire(nAkM, n3)
    wire(n3, nVwT1)
    wire(nVwT1, nVwT2); wire(nVwT2, nVwS1); wire(nVwS1, nVwO); wire(nVwO, nVwU); wire(nVwU, nVwM)
    wire(nVwM, nCur)
    wire(nCur, n4)

    # GET
    wire(n4, nFS, 1)
    wire(nFS, n5)
    wire(n5, n6)

    # POST
    wire(n4, n7, 0)
    wire(n7, n8)
    wire(n8, nRd, 0); wire(nRd, nRR)
    wire(n8, nChkGrant, 1)
    wire(nChkGrant, nCg)
    wire(nCg, nRg, 0); wire(nRg, nRR)        # есть по актуальным группам/VW
    wire(nCg, nCA, 1)                         # нет по актуальным -> проверка pending/running
    wire(nCA, nCAp)
    wire(nCAp, nRp, 0); wire(nRp, nRR)
    wire(nCAp, nChkRun, 1)
    wire(nChkRun, nCAr)
    wire(nCAr, nRr, 0); wire(nRr, nRR)
    wire(nCAr, n10, 1)
    wire(n10, n11, 0)                                   # auto
    wire(n11, n11c)
    wire(n11c, nIsObs, 0)                 # IsNewAuto(true) -> новая заявка, идём по авто-ветке
    wire(n11c, n11cFix, 1)                # IsNewAuto(false) -> запись уже есть, проверяем устарела ли она

    wire(n11cFix, n11cFixIf)
    wire(n11cFixIf, nIsObs, 0)            # доступа нет -> старая auto-запись, запускаем провижн заново
    wire(n11cFixIf, nRr, 1)               # доступ всё ещё есть -> реальная гонка/уже выдаётся

    wire(nIsObs, nChkCP, 0)               # obsidian -> проверка наличия в users
    wire(nIsObs, n11b, 1)                 # не obsidian -> собрать ProvPayload
    wire(nChkCP, nCPExists)
    wire(nCPExists, n11b, 0)              # уже есть в users -> собрать ProvPayload
    wire(nCPExists, nRP, 1)               # нет в users -> создать CP юзера
    wire(nRP, n11g)
    wire(n11g, n11u)
    wire(n11u, n11b)                      # после создания тоже через ProvPayload
    wire(n11b, n12)                       # ProvPayload -> Provision
    wire(n12, nRa)
    wire(nRa, nRR)
    wire(n10, n14, 1)                     # approve                               # approve
    wire(n14, n14c)
    wire(n14c, nLT, 0); wire(nLT, nBM); wire(nBM, nHT)
    wire(nHT, n16, 0); wire(n16, n17); wire(n17, n18); wire(n18, nRs); wire(nRs, nRR)
    wire(nHT, nRn, 1); wire(nRn, nRR)                   # нет получателей
    wire(n14c, nRp, 1)                                  # гонка -> pending
    return wf("W2-Access", W2_ID, j)


# ------------------------------------------------------------------ W3
def build_w3():
    j = []
    n1 = wb("Webhook", "decision", "GET", (0, 0)); j.append(n1)
    n2 = code("SSO", SSO_JS, (240, 0)); j.append(n2)
    n3 = code("Catalog", CATALOG_JS, (480, 0)); j.append(n3)
    n4 = pg("LoadReq", """SELECT id, requester_email, requester_authentik_id, requester_name, requester_display_name,
       request_type, resource_id, resource_type, resource_name, category, status, approver_group
  FROM access_requests
 WHERE id = '{{ $json.query.id }}'::uuid LIMIT 1;""", (720, 0)); j.append(n4)
    n5 = code("Verify", W3_VERIFY_JS, (960, 0)); j.append(n5)
    n6b = ifn("IsRole", "={{ $json.verdict }}", "ok_role", (1200, -300), ("string", "equals")); j.append(n6b)
    nR0 = ifn("RoleAction", "={{ $json.action }}", "approve_role", (1440, -420), ("string", "equals")); j.append(nR0)
    n6  = ifn("IsOK", "={{ $json.verdict }}", "ok", (1200, -140), ("string", "equals")); j.append(n6)

    # ---------- access-ветка
    n7b = ifn("IsApprove", "={{ $json.action }}", "approve", (1440, -120), ("string","equals")); j.append(n7b)
    n9  = code("ProvCtx", W3_PROV_JS, (1680, -120)); j.append(n9)
    n10 = execwf("Provision", W4_ID, (1920, -120)); j.append(n10)
    n7  = pg("Apply", """UPDATE access_requests
   SET status = CASE WHEN '{{ $('Verify').first().json.action }}' = 'approve' THEN 'approved' ELSE 'denied' END,
       decided_by = '{{ $('Verify').first().json.approver_email }}', decided_at = now()
 WHERE id = '{{ $('Verify').first().json.row.id }}'::uuid
RETURNING id, status;""", (1920, -480)); j.append(n7)

    # ---------- role-ветка: authentik group -> авто-выдача (W1) -> статус
    rA1 = http("AuthRoleGroup",
          "=" + AUTHENTIK_URL + "/api/v3/core/groups/?name={{ encodeURIComponent('role-' + $('Verify').first().json.role) }}",
          "GET", (1680, -520), bearer="authentik"); j.append(rA1)
    rA2 = code("AuthGroupOut", AUTH_ROLE_GROUP_OUT_JS, (1800, -520)); j.append(rA2)
    rA3 = http("AuthUser",
          "=" + AUTHENTIK_URL + "/api/v3/core/users/?search={{ encodeURIComponent($('Verify').first().json.row.requester_email) }}",
          "GET", (1920, -620), bearer="authentik"); j.append(rA3)
    rA4 = code("AuthUserOut", AUTH_USER_OUT_JS, (2040, -620)); j.append(rA4)
    rA5 = code("AuthAddBody", AUTH_ADD_JS, (2160, -620)); j.append(rA5)
    rA6 = http("AuthAdd",
          "=" + AUTHENTIK_URL + "/api/v3/core/groups/{{ $('AuthGroupOut').first().json.groupUuid }}/add_user/",
          "POST", (2280, -620), bearer="authentik",
          body={"sendBody": True, "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify($('AuthAddBody').first().json.authBody) }}"})
    j.append(rA6)
    rA7 = code("GrantSso", W3_GRANT_JS, (2400, -520)); j.append(rA7)
    rA8 = http("AutoGrant", "http://n8n:5678/webhook/onboarding", "POST", (2520, -520),
               headers=[("X-Authentik-Email", "={{ $('GrantSso').first().json.headers['x-authentik-email'] }}"),
                        ("X-Authentik-Uid", "={{ $('GrantSso').first().json.headers['x-authentik-uid'] }}"),
                        ("X-Authentik-Username", "={{ $('GrantSso').first().json.headers['x-authentik-username'] }}"),
                        ("X-Authentik-Groups", "={{ $('GrantSso').first().json.headers['x-authentik-groups'].join('|') }}")],
               body={"sendBody": False}); j.append(rA8)
    rA9 = pg("ApplyRole", """UPDATE access_requests
   SET status = CASE WHEN '{{ $('Verify').first().json.action }}' = 'approve_role' THEN 'role_granted' ELSE 'role_denied' END,
       decided_by = '{{ $('Verify').first().json.approver_email }}', decided_at = now()
 WHERE id = '{{ $('Verify').first().json.row.id }}'::uuid
RETURNING id, status;""", (2040, -480)); j.append(rA9)

    # ---------- правка всех сообщений заявки (side-branch) + финальный вердикт
    nLM = pg("LoadMsgs", """SELECT message_id, entity_type, entity_id
  FROM notify_messages
 WHERE request_id = '{{ $('LoadReq').first().json.id }}'::uuid
   AND resolved = false
 ORDER BY id;""", (2160, -260)); j.append(nLM)
    n22 = code("PachcaUpdate", W3_PACHCA_UPDATE_JS, (2340, -260), for_all=True); j.append(n22)
    n23 = http("PachcaEdit", "=https://api.pachca.com/api/shared/v1/messages/{{ $json.msgId }}", "PUT",
               (2520, -260), bearer="pachca",
               body={"sendBody": True, "specifyBody": "json",
                     "jsonBody": "={{ JSON.stringify({ message: { content: $json.content, buttons: $json.buttons } }) }}"})
    j.append(n23)
    nMN = code("MarkNotify", """return { json: { request_id: $('LoadReq').first().json.id } };""",
               (2700, -260), for_all=True); j.append(nMN)
    nMM = pg("MarkMsgs", """UPDATE notify_messages
   SET resolved = true, resolved_at = now()
 WHERE request_id = '{{ $json.request_id }}'::uuid;""", (2880, -260)); j.append(nMM)

    n24 = code("PassApply", """const v = $('Verify').first().json || {};
const status = v.action === 'approve_role' ? 'role_granted'
             : v.action === 'deny_role'    ? 'role_denied'
             : v.action === 'approve'      ? 'approved' : 'denied';
return { json: { id: (v.row || {}).id, status } };""", (2160, -520)); j.append(n24)
    n8  = ifn("IsApprovedOrRole", "={{ ['approved','role_granted'].includes($json.status) }}", "true",
              (2340, -520), ("boolean", "true")); j.append(n8)
    n11 = respond("RespondDone", "text", "Заявка одобрена.", (2520, -520), 200); j.append(n11)
    n12 = respond("RespondDenied", "text", "Заявка отклонена", (2520, -440), 200); j.append(n12)

    # ---------- негативы
    n13 = ifn("IsNotFound", "={{ $json.verdict }}", "not_found", (1440, -40), ("string","equals")); j.append(n13)
    n14 = respond("RespondNotFound", "text", "Заявка не найдена", (1680, -40), 404); j.append(n14)
    n15 = ifn("IsDone", "={{ $json.verdict }}", "done_already", (1440, 60), ("string","equals")); j.append(n15)
    n16 = respond("RespondDoneAlready", "text",
              "={{ 'Заявка уже рассмотрена (статус: ' + $json.row.status + ')' }}", (1680, 60), 409); j.append(n16)
    n17 = ifn("IsBad", "={{ $json.verdict }}", "bad_action", (1440, 160), ("string","equals")); j.append(n17)
    n18 = respond("RespondBadAction", "text", "Некорректное действие", (1680, 160), 400); j.append(n18)
    n19 = ifn("IsSelf", "={{ $json.verdict }}", "self_approval", (1440, 260), ("string","equals")); j.append(n19)
    n20 = respond("RespondSelf", "text", "Нельзя подтверждать собственную заявку.", (1680, 260), 403); j.append(n20)
    n21 = respond("RespondForbidden", "text",
              "={{ 'Недостаточно прав: требуется группа ' + $json.row.approver_group }}", (1680, 360), 403); j.append(n21)

    wire(n1, n2); wire(n2, n3); wire(n3, n4); wire(n4, n5); wire(n5, n6b)

    # ok -> role или access
    wire(n6b, nR0, 0)      # ok_role -> роль
    wire(n6b, n6, 1)       # -> access-проверка
    wire(n6, n7b, 0)       # ok -> access
    wire(n6, n13, 1)       # негативы

    # access
    wire(n7b, n9, 0)       # approve -> ProvCtx -> Provision -> Apply
    wire(n9, n10)
    wire(n10, n7)
    wire(n7b, n7, 1)       # deny -> Apply сразу

    # role
    wire(nR0, rA1, 0)      # approve_role -> group -> auto-grant -> статус
    wire(rA1, rA2); wire(rA2, rA3); wire(rA3, rA4); wire(rA4, rA5); wire(rA5, rA6)
    wire(rA6, rA7); wire(rA7, rA8)
    wire(rA8, rA9)
    wire(nR0, rA9, 1)      # deny_role -> статус сразу

    # финальный ответ (основной поток)
    wire(n7, n24)
    wire(rA9, n24)
    wire(n24, n8)
    wire(n8, n11, 0)       # approved / role_granted
    wire(n8, n12, 1)       # denied

    # правка сообщений (side-branch от Apply/ApplyRole)
    wire(n7, nLM)
    wire(rA9, nLM)
    wire(nLM, n22); wire(n22, n23); wire(n23, nMN); wire(nMN, nMM)

    # негативы
    wire(n13, n14, 0); wire(n13, n15, 1)
    wire(n15, n16, 0); wire(n15, n17, 1)
    wire(n17, n18, 0); wire(n17, n19, 1)
    wire(n19, n20, 0); wire(n19, n21, 1)
    return wf("W3-Decision", W3_ID, j)

# ------------------------------------------------------------------ W4 (real provisioning)
def build_w4():
    j = []
    t0 = trigger(); j.append(t0)
    t1 = code("Route", W4_ROUTE_JS, (240, 0)); j.append(t1)
    k1 = ifn("KindB", "={{ $json.kind }}", "B", (480, 0), ("string", "equals")); j.append(k1)
    k2 = ifn("KindA", "={{ $json.kind }}", "A", (480, 420), ("string", "equals")); j.append(k2)
    k3 = ifn("KindC", "={{ $json.kind }}", "C", (480, -180), ("string", "equals")); j.append(k3)
    m1 = pg("AddMember", """INSERT INTO share_members (id, share_id, user_id, role)
      SELECT gen_random_uuid(), s.id, u.id, 'editor'
      FROM shares s
      JOIN users u ON lower(u.email) = lower('{{ $('Route').first().json.email }}')
      WHERE s.id = '{{ $('Route').first().json.resource.id }}'::uuid
      ON CONFLICT (share_id, user_id) DO UPDATE SET role = EXCLUDED.role
      RETURNING user_id, role;""", (720, -180)); j.append(m1)
    m1["alwaysOutputData"] = True
    m2 = code("AddAudit", """const r = Array.isArray($json) ? ($json[0] || {}) : ($json || {});
      const route = $('Route').first().json || {};
      const share_id = route.resource && route.resource.id ? String(route.resource.id) : '';
      if (!r.user_id) throw new Error('share: user not in users');
      return { json: { audit: { action: 'share_member_added',
      target: share_id,
      detail: { by: route.email || 'system', user_id: r.user_id ? String(r.user_id) : '', role: r.role || 'editor' } } } };""", (900, -180)); j.append(m2)

    # ---- B: vaultwarden invite (API-ключ, client_credentials)
    b1 = http("VWToken", "http://vaultwarden/identity/connect/token", "POST", (720, -500),
              content_type="form-urlencoded",
              body={"sendBody": True, "specifyBody": "keypair",
                    "bodyParameters": {"parameters": [
                        {"name": "grant_type", "value": "client_credentials"},
                        {"name": "client_id", "value": "={{ $env.VAULTWARDEN_API_CLIENT_ID }}"},
                        {"name": "client_secret", "value": "={{ $env.VAULTWARDEN_API_CLIENT_SECRET }}"},
                        {"name": "scope", "value": "api"},
                        {"name": "device_identifier", "value": "9d1a2b3c-1111-2222-3333-444455556666"},
                        {"name": "device_name", "value": "lab-n8n"},
                        {"name": "device_type", "value": "API"}]}})
    j.append(b1)
    b2 = code("VWTokenOut", VW_TOKEN_OUT_JS, (960, -500)); j.append(b2)
    b3 = http("VWSync", "http://vaultwarden/api/sync", "GET", (1200, -500), bearer="vw"); j.append(b3)
    b4 = code("VWBody", VW_BODY_JS, (1440, -500)); j.append(b4)
    b4b = http("VWMembers",
          "=http://vaultwarden/api/organizations/{{ $('VWBody').first().json.orgId }}/users?includeCollections=true",
          "GET", (1560, -500), bearer="vw"); j.append(b4b)
    b4c = code("VWCheck", VW_CHECK_JS, (1680, -500)); j.append(b4c)
    b4d = ifn("IsMember", "={{ $json.exists }}", "true", (1800, -500),
          ("boolean", "true")); j.append(b4d)
    b5 = http("VWInvite",
              "=http://vaultwarden/api/organizations/{{ $('VWBody').first().json.orgId }}/users/invite",
              "POST", (1980, -620), bearer="vw",
              body={"sendBody": True, "specifyBody": "json",
                    "jsonBody": "={{ JSON.stringify($('VWBody').first().json.vwBody) }}"})
    j.append(b5)
    b4e = code("VWMemberBody", VW_MEMBER_BODY_JS, (1980, -320)); j.append(b4e)
    b4f = http("VWAddColl",
               "=http://vaultwarden/api/organizations/{{ $('VWBody').first().json.orgId }}/users/{{ $('VWCheck').first().json.memberId }}",
               "PUT", (2160, -320), bearer="vw",
               body={"sendBody": True, "specifyBody": "json",
                     "jsonBody": "={{ JSON.stringify($('VWMemberBody').first().json.vwMemberBody) }}"})
    j.append(b4f)
    b4g = ifn("VWIsConfirmed", "={{ $('VWMemberBody').first().json.vwConfirmed }}", "true", (2340, -320),
              ("boolean", "true")); j.append(b4g)
    bNotifyTargets = pg("VWNotifyTargets", LOAD_TARGETS_SQL, (2520, -180)); j.append(bNotifyTargets)
    bNotifyMsgs = code("VWConfirmMsg", VW_CONFIRM_NOTIFY_JS, (2700, -180), for_all=True); j.append(bNotifyMsgs)
    bNotifyHas = ifn("VWHasTargets", "={{ !$json.empty }}", "true", (2880, -180)); j.append(bNotifyHas)
    bNotifySend = http("VWPachcaSend", "https://api.pachca.com/api/shared/v1/messages", "POST",
                       (3060, -180), bearer="pachca",
                       body={"sendBody": True, "specifyBody": "json",
                             "jsonBody": "={{ JSON.stringify({ message: $json.message }) }}"})
    bNotifySend["parameters"]["options"] = {"retryOnFail": True, "maxTries": 6,
                                            "waitBetweenTries": 2000, "backoff": "exponential"}
    j.append(bNotifySend)
    bNotifyIds = code("VWCollectIds", COLLECT_IDS_JS, (3240, -180), for_all=True); j.append(bNotifyIds)
    bNotifyStore = pg("VWStoreMsgIds", STORE_MSG_SQL, (3420, -180)); j.append(bNotifyStore)
    b6 = code("VWAudit", VW_AUDIT_JS, (2400, -500)); j.append(b6)

    # ---- A: authentik add_user
    a1 = http("AuthGroup", "=" + AUTHENTIK_URL + "/api/v3/core/groups/?search={{ encodeURIComponent($json.res.authentik_group) }}", "GET", (720, 420), bearer="authentik")
    j.append(a1)
    a2 = code("AuthGroupOut", AUTH_GROUP_OUT_JS, (900, 420)); j.append(a2)
    a3 = http("AuthUser",
              "=" + AUTHENTIK_URL + "/api/v3/core/users/?search={{ encodeURIComponent($('Route').first().json.email || $('Route').first().json.username || '') }}",
              "GET", (1200, 260), bearer="authentik"); j.append(a3)
    a4 = code("AuthUserOut", AUTH_USER_OUT_JS, (1440, 260)); j.append(a4)
    a5 = code("AuthAddBody", AUTH_ADD_JS, (1680, 260)); j.append(a5)
    a6 = http("AuthAdd",
              "=" + AUTHENTIK_URL + "/api/v3/core/groups/{{ $('AuthGroupOut').first().json.groupUuid }}/add_user/",
              "POST", (1920, 260), bearer="authentik",
              body={"sendBody": True, "specifyBody": "json",
                    "jsonBody": "={{ JSON.stringify($('AuthAddBody').first().json.authBody) }}"})
    j.append(a6)
    a7 = code("AuthAudit", AUTH_AUDIT_JS, (2160, 260)); j.append(a7)

    # ---- record_only (incl. B без collection uuid)
    r1 = code("RecordAudit", RECORD_AUDIT_JS, (720, 620)); j.append(r1)

    # ---- shared audit insert (all branches converge)
    aud = pg("Audit", """INSERT INTO access_audit(actor, action, target, detail)
VALUES ('{{ $json.audit.detail.by || 'system' }}', '{{ $json.audit.action }}',
        '{{ $json.audit.target }}', '{{ JSON.stringify($json.audit.detail) }}'::jsonb)
RETURNING id;""")
    aud["position"] = (3840, -500)
    j.append(aud)

   # ---- для auto-заявок переводим статус из auto в granted
    autoDone = pg("CompleteAuto", """UPDATE access_requests
SET status = 'approved',
    decided_at = COALESCE(decided_at, now()),
    decided_by = COALESCE(decided_by, 'system')
WHERE id = '{{ $('Route').first().json.request_id }}'::uuid
  AND status = 'auto';""")
    autoDone["position"] = (3840, -650)
    j.append(autoDone)

    wire(t0, t1)
    wire(t1, k1)
    wire(k1, b1, 0)     # B
    wire(b1, b2); wire(b2, b3); wire(b3, b4); wire(b4, b4b); wire(b4b, b4c); wire(b4c, b4d)
    wire(b4d, b5, 1)              # НЕ член -> invite -> audit
    wire(b5, b6)
    wire(b4d, b4e, 0)             # уже член -> собрать тело PUT
    wire(b4e, b4g)                # -> проверка confirmed
    wire(b4g, b4f, 0)             # Confirmed -> PUT коллекции -> audit
    wire(b4f, b6)
    wire(b4g, bNotifyTargets, 1)  # НЕ Confirmed -> уведомить владельца -> audit
    wire(bNotifyTargets, bNotifyMsgs); wire(bNotifyMsgs, bNotifyHas)
    wire(bNotifyHas, bNotifySend, 0); wire(bNotifySend, bNotifyIds)
    wire(bNotifyIds, bNotifyStore); wire(bNotifyStore, b6)
    wire(bNotifyHas, b6, 1) 
    wire(b6, aud)
    wire(b6, autoDone)
    wire(k1, k2, 1)     # not B
    wire(k2, a1, 0)     # A
    wire(a1, a2); wire(a2, a3); wire(a3, a4); wire(a4, a5); wire(a5, a6); wire(a6, a7); wire(a7, aud)
    wire(a7, autoDone)
    wire(k2, k3, 1)     # not A -> check C / record_only
    wire(k3, m1, 0)     # C: approved share/folder grant -> add member
    wire(k3, r1, 1)     # not C -> record_only
    wire(r1, aud)
    wire(r1, autoDone)
    wire(m1, m2)
    wire(m2, aud)
    wire(m2, autoDone)
    return wf(W4_NAME, W4_ID, j)

def build_w5():
    j = []
    n1 = wb("Webhook", "settings", "GET", (0, 0)); j.append(n1)
    n2 = code("SSO", SSO_JS, (240, 0)); j.append(n2)
    n3 = ifn("IsAdmin", "={{ ($json.groups || []).includes('role-admin') }}", "true", (480, 0)); j.append(n3)
    n4 = respond("RespondForbidden", "text", "Доступ только для role-admin", (720, 200), 403); j.append(n4)
    n5 = ifn("IsAction", "={{ Boolean(($json.query||{}).do === '1' && ($json.query||{}).action) }}", "true", (720, -320)); j.append(n5)

    # GET -> страница настроек
    n6 = pg("LoadTargets", """SELECT COALESCE(json_agg(json_build_object(
    'id', id, 'entity_type', entity_type, 'entity_id', entity_id,
    'title', title, 'active', active) ORDER BY active DESC, id), '[]'::json) AS targets
FROM notify_targets;""", (960, -620)); j.append(n6)
    n7 = http("FetchChats", "https://api.pachca.com/api/shared/v1/chats", "GET", (1140, -620), bearer="pachca")
    n7["onError"] = "continueRegularOutput"; j.append(n7)
    n8 = http("FetchUsers", "https://api.pachca.com/api/shared/v1/users", "GET", (1320, -620), bearer="pachca")
    n8["onError"] = "continueRegularOutput"; j.append(n8)
    n9 = code("RenderSettings", W5_RENDER_JS, (1500, -620), for_all=True); j.append(n9)
    n10 = respond("RespondSettings", "text", "={{ $json.html }}", (1680, -620), 200,
                  content_type="text/html; charset=utf-8"); j.append(n10)

    # POST -> add / delete / toggle
    n11 = code("RouteAction", W5_ROUTE_JS, (960, 40)); j.append(n11)
    n12 = pg("Mutate", W5_MUTATE_SQL, (1140, 40)); j.append(n12)
    n13 = pg("Audit", """INSERT INTO access_audit(actor, action, target, detail)
VALUES ('{{ $('RouteAction').first().json.actor }}', 'notify_targets',
        '{{ $('RouteAction').first().json.action }}',
        '{{ JSON.stringify($('RouteAction').first().json) }}'::jsonb);""", (1320, 40)); j.append(n13)
    n14 = respond("RespondSaved", "text",
                  r"""={{ '<html lang="ru"><head><meta charset="utf-8"></head><body><p>Сохранено.</p><p><a href="/webhook/settings">Назад к настройкам</a></p></body></html>' }}""",
                  (1500, 40), 200, content_type="text/html; charset=utf-8"); j.append(n14)

    wire(n1, n2); wire(n2, n3)
    wire(n3, n5, 0)     # role-admin
    wire(n3, n4, 1)     # не админ
    wire(n5, n11, 0)    # POST с action -> Mutate
    wire(n5, n6, 1)     # GET -> страница
    wire(n6, n7); wire(n7, n8); wire(n8, n9); wire(n9, n10)
    wire(n11, n12); wire(n12, n13); wire(n13, n14)
    return wf("W5-Settings", W5_ID, j)



def build_w6():
    page = lambda msg: ('<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Relay</title>'
                        '<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Ubuntu,sans-serif;padding:40px;background:#f4f4f5}'
                        '.card{background:#fff;padding:32px;border-radius:12px;max-width:720px;margin:0 auto;box-shadow:0 1px 2px rgba(0,0,0,.04)}'
                        'h1{margin:0 0 12px 0;font-size:22px}p{margin:0 0 16px 0;color:#374151}.note{color:#6b7280;font-size:14px}'
                        'a{color:#2563eb;text-decoration:none}a:hover{text-decoration:underline}</style></head><body><div class="card">'
                        '<h1>Доступ к Relay-папкам</h1><p>' + msg + '</p>'
                        '<p><a href="/webhook/form">Перейти к форме запроса доступа к Obsidian Relay →</a></p>'
                        '<p class="note"><a href="/webhook/folder-catalog">← Обновить страницу</a></p>'
                        '</div></body></html>')
    HTML = "text/html; charset=utf-8"
    j = []
    n1 = wb("Webhook", "folder-catalog", "GET,POST", (0, 0)); j.append(n1)
    n2 = code("SSO", SSO_JS, (240, 0)); j.append(n2)

    # проверка регистрации в control-plane (users)
    nChk = pg("CheckRelayUser", W6_CHECK_USER_SQL, (480, 0)); j.append(nChk)
    nHas = ifn("HasRelayUser", "={{ $json.has_user }}", "true", (720, 0), ("boolean", "true")); j.append(nHas)
    nNoRelay = respond("RespondNoRelay", "text",
                       page("Для доступа к списку relay-папок необходимо сначала запросить доступ к Obsidian Relay. После одобрения заявки вы сможете запрашивать доступ к отдельным папкам."),
                       (960, -220), 403, content_type=HTML); j.append(nNoRelay)
    nHasGroup = ifn("HasObsGroup", "={{ ($('SSO').first().json.groups || []).includes('access-obsidian') }}", "true", (720, -120), ("boolean", "true")); j.append(nHasGroup)
    nNoRelay = respond("RespondNoRelay", "text",
                       page("Для доступа к списку relay-папок необходимо сначала запросить доступ к Obsidian Relay. После одобрения заявки вы сможете запрашивать доступ к отдельным папкам."),
                       (960, -220), 403, content_type=HTML); j.append(nNoRelay)


    # есть в users -> обычный флоу
    nR = ifn("IsReq", "={{ Boolean(($('Webhook').first().json.query||{}).share_id || ($('Webhook').first().json.body||{}).share_id || $('Webhook').first().json.share_id) }}", "true", (960, 0)); j.append(nR)

    # без share_id -> каталог
    n3 = pg("LoadShares", W6_LOAD_SHARES_SQL, (1200, -300)); n3["alwaysOutputData"] = True; j.append(n3)
    n4 = code("RenderShares", W6_RENDER_JS, (1440, -300), for_all=True); j.append(n4)
    n5 = respond("RespondHTML", "text", "={{ $json.html }}", (1680, -300), 200, content_type=HTML); j.append(n5)

    # с share_id -> заявка
    n7 = code("Select", W6_SELECT_JS, (1200, 300)); j.append(n7)
    nIns = pg("InsertPending", W6_INSERT_PENDING_SQL, (1440, 300)); nIns["alwaysOutputData"] = True; j.append(nIns)
    nIsNew = ifn("IsNewPending", "={{ $json.created }}", "true", (1680, 300), ("boolean", "true")); j.append(nIsNew)
    nLT = pg("LoadTargets", LOAD_TARGETS_SQL, (1920, 220)); j.append(nLT)
    nBM = code("BuildMsgs", PACHCA_MSG_JS_W6, (2160, 220), for_all=True); j.append(nBM)
    nHT = ifn("HasTargets", "={{ !$json.empty }}", "true", (2400, 220)); j.append(nHT)
    nPS = http("PachcaSend", "https://api.pachca.com/api/shared/v1/messages", "POST",
               (2640, 140), bearer="pachca",
               body={"sendBody": True, "specifyBody": "json",
                     "jsonBody": "={{ JSON.stringify({ message: $json.message }) }}"}); j.append(nPS)
    nCI = code("CollectIds", COLLECT_IDS_JS, (2880, 140), for_all=True); j.append(nCI)
    nMS = pg("StoreMsgIds", STORE_MSG_SQL, (3120, 140)); j.append(nMS)
    rSent = respond("RespondSent", "text", page("Заявка отправлена администратору."),
                    (3360, 140), 200, content_type=HTML); j.append(rSent)
    rNoT = respond("RespondNoTargets", "text",
                   page("Заявка создана, но получатели уведомлений не настроены. Попросите админа открыть /webhook/settings."),
                   (2640, 340), 200, content_type=HTML); j.append(rNoT)
    rEx = respond("RespondExists", "text",
                  page("Заявка уже на рассмотрении, доступ уже есть или папка недоступна."),
                  (1920, 440), 200, content_type=HTML); j.append(rEx)

    wire(n1, n2)
    wire(n2, nChk)
    wire(nChk, nHas)
    wire(nHas, nHasGroup, 0)  # есть в users -> проверяем группу
    wire(nHas, nNoRelay, 1)
    wire(nHasGroup, nR, 0)    # есть группа -> доступ к каталогу
    wire(nHasGroup, nNoRelay, 1)      # true  -> есть в users
    wire(nR, n7, 0)
    wire(nR, n3, 1)
    wire(n3, n4)
    wire(n4, n5)
    wire(n7, nIns)
    wire(nIns, nIsNew)
    wire(nIsNew, nLT, 0)
    wire(nIsNew, rEx, 1)
    wire(nLT, nBM)
    wire(nBM, nHT)
    wire(nHT, nPS, 0)
    wire(nHT, rNoT, 1)
    wire(nPS, nCI)
    wire(nCI, nMS)
    wire(nMS, rSent)
    return wf("W6-Relay-Folders", W6_ID, j)

def build_w7():
    page = lambda msg: ('<html lang="ru"><head><meta charset="utf-8"><title>Админка</title>'
                        '<style>body{font-family:system-ui;padding:40px;background:#f4f4f5}'
                        '.card{background:#fff;padding:32px;border-radius:12px;max-width:720px;margin:0 auto}'
                        'a{color:#2563eb;text-decoration:none}</style></head><body><div class="card">'
                        '<p>' + msg + '</p><p><a href="/webhook/admin-users">← К админке</a></p></div></body></html>')
    HTML = "text/html; charset=utf-8"
    j = []
    n1 = wb("Webhook", "admin-users", "GET", (0, 0)); j.append(n1)
    n2 = code("SSO", SSO_JS, (240, 0)); j.append(n2)
    n3 = ifn("IsAdmin", "={{ ($json.groups || []).includes('role-admin') }}", "true", (480, 0)); j.append(n3)
    n4 = respond("RespondForbidden", "text", "Доступ только для role-admin", (720, 200), 403, content_type="text/html; charset=utf-8"); j.append(n4)
    n5 = ifn("IsAction", "={{ Boolean(($json.query||{}).do === '1' && ($json.query||{}).action) }}", "true", (720, -320)); j.append(n5)

    # GET -> панель
    # GET -> панель
    n6u = http("FetchAKUsers", "=" + AUTHENTIK_URL + "/api/v3/core/users/?page_size=100", "GET", (960, -900), bearer="authentik"); j.append(n6u)
    n6g = http("FetchAKGroups", "=" + AUTHENTIK_URL + "/api/v3/core/groups/?page_size=100", "GET", (960, -780), bearer="authentik"); j.append(n6g)
    n6s = pg("LoadShares", W7_LOAD_SHARES_SQL, (960, -660)); j.append(n6s)
    n6m = pg("LoadMembers", W7_LOAD_MEMBERS_SQL, (960, -540)); j.append(n6m)
    nAggVW = code("AggBeforeVW", "return [{ json: {} }];", (960, -420), for_all=True); j.append(nAggVW)

    # Vaultwarden
    n6v1 = http("VWTokenAdm", "http://vaultwarden/identity/connect/token", "POST", (960, -380),
                content_type="form-urlencoded",
                body={"sendBody": True, "specifyBody": "keypair",
                      "bodyParameters": {"parameters": [
                          {"name": "grant_type", "value": "client_credentials"},
                          {"name": "client_id", "value": "={{ $env.VAULTWARDEN_API_CLIENT_ID }}"},
                          {"name": "client_secret", "value": "={{ $env.VAULTWARDEN_API_CLIENT_SECRET }}"},
                          {"name": "scope", "value": "api"},
                          {"name": "device_identifier", "value": "9d1a2b3c-aaaa-bbbb-cccc-123456789abc"},
                          {"name": "device_name", "value": "lab-n8n-admin"},
                          {"name": "device_type", "value": "API"}]}})
    n6v1["position"] = (960, -380); j.append(n6v1)
    n6v2 = code("VWTokenOut", W7_VW_TOKEN_OUT_JS, (1140, -380)); j.append(n6v2)
    n6v3 = http("VWSyncAdm", "http://vaultwarden/api/sync", "GET", (1320, -380), bearer="vw"); j.append(n6v3)
    n6v4 = code("VWGetOrgAdm", W7_VW_GET_ORG_JS, (1500, -380)); j.append(n6v4)
    n6v5 = http("VWListUsers", "=http://vaultwarden/api/organizations/{{ $('VWGetOrgAdm').first().json.orgId }}/users?includeCollections=true", "GET", (1680, -380), bearer="vw"); j.append(n6v5)
    n6v5c = http("VWListColsAdm", "=http://vaultwarden/api/organizations/{{ $('VWGetOrgAdm').first().json.orgId }}/collections", "GET", (1860, -380), bearer="vw"); j.append(n6v5c)
    nCatW7 = code("CatalogW7", CATALOG_JS, (2040, -380)); j.append(nCatW7)   

    n7 = code("Prepare", """const akUsers = ($('FetchAKUsers').first()?.json?.results || []);
const akGroups = ($('FetchAKGroups').first()?.json?.results || []);
const shares = ($('LoadShares').all() || []).map(i=>i.json).filter(x=>x && Object.keys(x).length);
const members = ($('LoadMembers').all() || []).map(i=>i.json).filter(x=>x && Object.keys(x).length);
let vwUsers = [];
try {
  const res = $('VWListUsers').first()?.json;
  if (Array.isArray(res)) vwUsers = res;
  else if (Array.isArray(res?.data)) vwUsers = res.data;
  else if (Array.isArray(res?.users)) vwUsers = res.users;
} catch(e) { vwUsers = []; }

const isEnc = (n) => {
  if (typeof n !== 'string') return true;
  const s = n.trim();
  if (!s) return true;
  if (s.startsWith('2.')) return true;
  if (s.includes('|')) return true;
  if (s.length > 60 && /^[A-Za-z0-9+/=_-]+$/.test(s)) return true;
  return false;
};

let catMap = {};
try {
  const cat = $('CatalogW7').first()?.json || {};
  const resources = Array.isArray(cat.resources) ? cat.resources : [];
  for (const r of resources) {
    const cu = r.vaultwarden_collection_uuid;
    if (cu) catMap[String(cu).toLowerCase()] = r.name || r.display_name || r.id;
  }
} catch(e) { catMap = {}; }

let vwCollections = [];
try {
  const sync = $('VWSyncAdm').first()?.json || {};
  const syncCols = Array.isArray(sync.collections) ? sync.collections : [];
  const map = new Map();
  for (const c of syncCols) {
    if (!c) continue;
    const cid = c.id || c.uuid || c.collectionId;
    if (cid) map.set(String(cid).toLowerCase(), { ...c, id: cid });
  }
  for (const [key, val] of map.entries()) {
    if (catMap[key]) {
      val.name = catMap[key];
    } else if (val.name && isEnc(val.name)) {
      // не трогаем, рендер покажет "Коллекция XXXX"
    }
  }
  vwCollections = Array.from(map.values());
  if (vwCollections.length === 0 && syncCols.length) vwCollections = syncCols;
} catch(e) { vwCollections = []; }

const q = $('Webhook').first()?.json?.query || $json.query || {};
return [{ json: { tab: q.tab||'users', ak_users: akUsers, ak_groups: akGroups, shares, members, vw_users: vwUsers, vwUsers: vwUsers, vw_collections: vwCollections } }];""", (1680, -580), for_all=True); j.append(n7)
    n8  = code("RenderAdmin", W7_RENDER_JS, (1740, -580), for_all=True); j.append(n8)
    n9  = respond("RespondPanel", "text", "={{ $json.html }}", (1980, -580), 200, content_type="text/html; charset=utf-8"); j.append(n9)

    # ACTIONS
    n10 = code("RouteAction", W7_ROUTE_ACTION_JS, (960, 40)); j.append(n10)
    n11 = ifn("ActAdd", "={{ $json.action === 'add_to_group' }}", "true", (1200, -60)); j.append(n11)
    n12 = ifn("ActRem", "={{ $json.action === 'remove_from_group' }}", "true", (1440, 40)); j.append(n12)
    n13 = ifn("ActDel", "={{ $json.action === 'delete_user' }}", "true", (1680, 140)); j.append(n13)
    n14 = ifn("ActRev", "={{ $json.action === 'revoke_member' }}", "true", (1920, 240)); j.append(n14)
    n15 = ifn("ActRevVW", "={{ $json.action === 'revoke_vaultwarden' }}", "true", (2160, 340)); j.append(n15)
    n15c = ifn("ActRevVWCol", "={{ $json.action === 'revoke_vaultwarden_collection' }}", "true", (2400, 440)); j.append(n15c)

    nAv1 = httpx("VWTokenAdmAct", "http://vaultwarden/identity/connect/token", "POST", (2160, 460),
            content_type="form-urlencoded",
            body={"sendBody": True, "specifyBody": "keypair",
                  "bodyParameters": {"parameters": [
                      {"name": "grant_type", "value": "client_credentials"},
                      {"name": "client_id", "value": "={{ $env.VAULTWARDEN_API_CLIENT_ID }}"},
                      {"name": "client_secret", "value": "={{ $env.VAULTWARDEN_API_CLIENT_SECRET }}"},
                      {"name": "scope", "value": "api"},
                      {"name": "device_identifier", "value": "9d1a2b3c-aaaa-bbbb-cccc-123456789abc"},
                      {"name": "device_name", "value": "lab-n8n-admin"},
                      {"name": "device_type", "value": "API"}]}}); j.append(nAv1)
    nAv2 = code("VWTokenOutAct", W7_VW_TOKEN_OUT_JS, (2340, 460)); j.append(nAv2)  # переименовать в VWTokenOut
    nAv3 = httpx("VWSyncAdmAct", "http://vaultwarden/api/sync", "GET", (2520, 460), bearer="vw"); j.append(nAv3)
    nAv4 = code("VWGetOrgAdmAct", W7_VW_GET_ORG_JS, (2700, 460)); j.append(nAv4)

    nCv1 = https("VWTokenAdmActCol", "http://vaultwarden/identity/connect/token", "POST", (2400, 560), content_type="form-urlencoded", body={"sendBody": True, "specifyBody": "keypair",
                      "bodyParameters": {"parameters": [
                          {"name": "grant_type", "value": "client_credentials"},
                          {"name": "client_id", "value": "={{ $env.VAULTWARDEN_API_CLIENT_ID }}"},
                          {"name": "client_secret", "value": "={{ $env.VAULTWARDEN_API_CLIENT_SECRET }}"},
                          {"name": "scope", "value": "api"},
                          {"name": "device_identifier", "value": "9d1a2b3c-aaaa-bbbb-cccc-123456789abc"},
                          {"name": "device_name", "value": "lab-n8n-admin"},
                          {"name": "device_type", "value": "API"}]}}); j.append(nCv1)
    nCv2 = code("VWTokenOutActCol", W7_VW_TOKEN_OUT_JS, (2580, 560)); j.append(nCv2)
    nCv3 = https("VWSyncAdmActCol", "http://vaultwarden/api/sync", "GET", (2760, 560), bearer="vw"); j.append(nCv3)
    nCv4 = code("VWGetOrgAdmActCol", W7_VW_GET_ORG_JS, (2940, 560)); j.append(nCv4)
    nCv5 = https("VWGetUserAct", "=http://vaultwarden/api/organizations/{{ $('VWGetOrgAdmActCol').first().json.orgId }}/users/{{ $('RouteAction').first().json.org_user_id }}", "GET", (3120, 560), bearer="vw"); j.append(nCv5)
    nCv6 = code("VWPrepColAct", """const orgId = $('VWGetOrgAdmActCol').first().json.orgId;
const user = $('VWGetUserAct').first().json || {};
const toRemove = String($('RouteAction').first().json.collection_id || '');
let cols = Array.isArray(user.collections) ? user.collections.slice() : [];
cols = cols.filter(c => {
  const cid = (typeof c === 'string') ? c : (c.id || c.collectionId);
  return String(cid) !== toRemove;
});
const body = {
  type: user.type != null ? user.type : 2,
  accessAll: false,
  collections: cols
};
return { json: { orgId, org_user_id: $('RouteAction').first().json.org_user_id, vwPutBody: body } };
""", (3300, 560)); j.append(nCv6)
    nCv7 = https("VWPutCol", "=http://vaultwarden/api/organizations/{{ $json.orgId }}/users/{{ $json.org_user_id }}", "PUT", (3480, 560), bearer="vw", body={"sendBody":True,"specifyBody":"json","jsonBody":"={{ JSON.stringify($json.vwPutBody) }}"}); j.append(nCv7)  
    nPrepAdd = code("PrepAKAddBody", "const pk = Number($('RouteAction').first().json.user_pk);\nreturn [{ json: { pk } }];", (1440, -60)); j.append(nPrepAdd)
    nAdd = http("AKAddUser", "=" + AUTHENTIK_URL + "/api/v3/core/groups/{{ $('RouteAction').first().json.group_id }}/add_user/", "POST", (1620, -60), bearer="authentik", body={"sendBody":True,"specifyBody":"json","jsonBody":"={{ $json }}"}); j.append(nAdd)

    nPrepRem = code("PrepAKRemBody", "const pk = Number($('RouteAction').first().json.user_pk);\nreturn [{ json: { pk } }];", (1680, 40)); j.append(nPrepRem)
    nRem = http("AKRemUser", "=" + AUTHENTIK_URL + "/api/v3/core/groups/{{ $('RouteAction').first().json.group_id }}/remove_user/", "POST", (1860, 40), bearer="authentik", body={"sendBody":True,"specifyBody":"json","jsonBody":"={{ $json }}"}); j.append(nRem)

    nDel = http("AKDelUser", "=" + AUTHENTIK_URL + "/api/v3/core/users/{{ $('RouteAction').first().json.user_pk }}/", "DELETE", (2100, 140), bearer="authentik"); j.append(nDel)
    nRev = pg("RevokeShare", W7_MUTATE_SQL, (2160, 240)); j.append(nRev)
    nRevVW = httpx("VWRevoke", "=http://vaultwarden/api/organizations/{{ $('VWGetOrgAdmAct').first().json.orgId }}/users/{{ $('RouteAction').first().json.vw_user_id }}", "DELETE", (2880, 340), bearer="vw"); j.append(nRevVW)

    nAud = pg("Audit", """INSERT INTO access_audit(actor, action, target, detail)
VALUES ('{{ $('RouteAction').first().json.actor }}', 'admin_users',
        '{{ $('RouteAction').first().json.action }}',
        '{{ JSON.stringify($('RouteAction').first().json) }}'::jsonb);""", (2640, 80)); j.append(nAud)
    nOk  = respond("RespondOk", "text", page("Операция выполнена."), (2880, 80), 200, content_type=HTML); j.append(nOk)

    wire(n1,n2); wire(n2,n3)

    wire(n3,n5,0); wire(n3,n4,1)
    wire(n5,n10,0)
    wire(n5,n6u,1)
    wire(n6u,n6g)
    wire(n6g,n6s)
    wire(n6s,n6m)
    wire(n6m,nAggVW)
    wire(nAggVW,n6v1)
    wire(n6v1,n6v2)
    wire(n6v2,n6v3)
    wire(n6v3,n6v4)
    wire(n6v4,n6v5)
    wire(n6v5,n6v5c)
    wire(n6v5c,nCatW7)
    wire(nCatW7,n7)
    wire(n7,n8); wire(n8,n9)

    wire(n10,n11)
    for _nn in [nAdd, nRem, nDel, nRev, nRevVW, nPrepAdd, nPrepRem]:
        if _nn not in j:
            j.append(_nn)
    wire(n11,nPrepAdd,0); wire(n11,n12,1)
    wire(nPrepAdd,nAdd)
    wire(n12,nPrepRem,0); wire(n12,n13,1)
    wire(nPrepRem,nRem)
    wire(n13,nDel,0); wire(n13,n14,1)
    wire(n14,nRev,0); wire(n14,n15,1)
    wire(n14,n15c,1)  # revoke_vaultwarden_collection

    # ветка revoke_vaultwarden (полный отзыв из организации)
    wire(n15,nAv1,0)
    wire(nAv1,nAv2); wire(nAv2,nAv3); wire(nAv3,nAv4); wire(nAv4,nRevVW)

    # ветка revoke_vaultwarden_collection (убрать из конкретной коллекции)
    wire(n15c,nCv1,0)
    wire(nCv1,nCv2)
    wire(nCv2,nCv3)
    wire(nCv3,nCv4)
    wire(nCv4,nCv5)
    wire(nCv5,nCv6)
    wire(nCv6,nCv7)

    wire(nAdd,nAud); wire(nRem,nAud); wire(nDel,nAud); wire(nRev,nAud); wire(nRevVW,nAud); wire(nCv7,nAud)
    wire(nAud,nOk)
    return wf("W7-Admin-Users", W7_ID, j)

def main():
    jobs = [(W1_ID, "w1-onboarding.json", build_w1),
            (W2_ID, "w2-access.json", build_w2),
            (W3_ID, "w3-decision.json", build_w3),
            (W4_ID, "w4-provision.json", build_w4),
            (W5_ID, "w5-settings.json", build_w5),
            (W6_ID, "w6-relay.json", build_w6),
            (W7_ID, "w7-admin-users.json", build_w7)]
    for wid, fname, builder in jobs:
        path = OUT / fname
        path.write_text(json.dumps(builder(), indent=2, ensure_ascii=False), encoding="utf-8")
        print("wrote", path)


if __name__ == "__main__":
    main()
