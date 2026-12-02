// Демон Discord Rich Presence для Claude Code.
// Слушает события хуков на \\.\pipe\claude-code-rpc и держит статус в Discord через локальный IPC.
'use strict';
const net = require('net');
const fs = require('fs');
const path = require('path');

const PIPE = '\\\\.\\pipe\\claude-code-rpc';
const RUN = path.join(__dirname, 'run');
const LOG = path.join(RUN, 'daemon.log');
const SAVE = path.join(RUN, 'sessions.json');
fs.mkdirSync(RUN, { recursive: true });

function log(...a) {
  try {
    if (fs.existsSync(LOG) && fs.statSync(LOG).size > 512 * 1024) fs.renameSync(LOG, LOG + '.old');
    fs.appendFileSync(LOG, new Date().toISOString() + ' ' + a.join(' ') + '\n');
  } catch (_) { /* лог не важен */ }
}

const DEFAULTS = {
  enabled: true,
  clientId: '',
  assetBase: '',
  assetVersion: '1',
  timer: 'session',
  showContext: true,
  idleAfterSec: 90,
  sleepAfterSec: 600,
  exitAfterSec: 120,
  buttons: [],
};
let cfg = DEFAULTS;
let cfgMtime = 0;
function loadConfig() {
  const f = path.join(__dirname, 'config.json');
  try {
    const m = fs.statSync(f).mtimeMs;
    if (m === cfgMtime) return false;
    cfgMtime = m;
    cfg = Object.assign({}, DEFAULTS, JSON.parse(fs.readFileSync(f, 'utf8')));
    return true;
  } catch (e) {
    if (cfgMtime !== -1) log('config:', e.message);
    cfgMtime = -1;
    cfg = DEFAULTS;
    return false;
  }
}

// ---------------- Discord IPC ----------------

class Discord {
  constructor() {
    this.sock = null;
    this.ready = false;
    this.buf = Buffer.alloc(0);
    this.clientId = '';
    this.retryAt = 0;
    this.onReady = () => {};
  }

  connect(clientId) {
    if (this.sock || !clientId || Date.now() < this.retryAt) return;
    this.clientId = clientId;
    this.tryPipe(0);
  }

  tryPipe(i) {
    if (i > 9) { this.retryAt = Date.now() + 15000; return; }
    const s = net.connect('\\\\?\\pipe\\discord-ipc-' + i);
    this.sock = s;
    s.once('connect', () => {
      s.removeAllListeners('error');
      s.on('error', () => {});
      s.on('data', (d) => this.onData(d));
      s.on('close', () => this.closed());
      this.write(0, { v: 1, client_id: this.clientId });
    });
    s.once('error', () => { s.destroy(); this.sock = null; this.tryPipe(i + 1); });
  }

  closed() {
    if (this.ready) log('discord: отключился');
    this.sock = null;
    this.ready = false;
    this.buf = Buffer.alloc(0);
    this.retryAt = Date.now() + 10000;
  }

  close() {
    if (this.sock) this.sock.destroy();
    this.closed();
  }

  write(op, obj) {
    if (!this.sock) return;
    const body = Buffer.from(JSON.stringify(obj), 'utf8');
    const head = Buffer.alloc(8);
    head.writeInt32LE(op, 0);
    head.writeInt32LE(body.length, 4);
    this.sock.write(Buffer.concat([head, body]));
  }

  onData(d) {
    this.buf = Buffer.concat([this.buf, d]);
    while (this.buf.length >= 8) {
      const op = this.buf.readInt32LE(0);
      const len = this.buf.readInt32LE(4);
      if (this.buf.length < 8 + len) break;
      const body = this.buf.subarray(8, 8 + len).toString('utf8');
      this.buf = this.buf.subarray(8 + len);
      let data = {};
      try { data = JSON.parse(body); } catch (_) { /* мусор */ }
      if (op === 1) {
        if (data.evt === 'READY') {
          this.ready = true;
          log('discord: подключился как', data.data && data.data.user ? data.data.user.username : '?');
          this.onReady();
        } else if (data.evt === 'ERROR') {
          log('discord: ошибка', body);
        } else if (data.cmd === 'SET_ACTIVITY' && process.env.CLAUDE_RPC_DEBUG) {
          log('discord: принял', body.slice(0, 600));
        }
      } else if (op === 2) {
        log('discord: закрыл соединение', body);
        this.close();
        this.retryAt = Date.now() + 60000;
      } else if (op === 3) {
        this.write(4, data);
      }
    }
  }

  setActivity(activity) {
    if (!this.ready) return false;
    this.write(1, {
      cmd: 'SET_ACTIVITY',
      args: { pid: process.pid, activity: activity || undefined },
      nonce: String(Date.now()) + Math.random().toString(16).slice(2),
    });
    return true;
  }
}

// ---------------- что показывать ----------------

const KINDS = {
  hello:     { img: 'hello',     st: 'work',  lines: ['Запускается', 'Просыпается'],              tips: ['Привет! Готов к работе', 'Разминает пальцы'] },
  thinking:  { img: 'thinking',  st: 'think', lines: ['Думает', 'Размышляет', 'Обдумывает задачу'], tips: ['Шестерёнки крутятся', 'Хм-м-м…', 'Ищет лучшее решение'] },
  coding:    { img: 'coding',    st: 'work',  lines: ['Пишет код', 'Правит код'],                 tips: ['Стучит по клавишам', 'Код сам себя не напишет', 'Ctrl+S, Ctrl+S, Ctrl+S'] },
  writing:   { img: 'writing',   st: 'work',  lines: ['Пишет текст', 'Пишет документацию'],       tips: ['Подбирает слова', 'Пишет красиво'] },
  reading:   { img: 'reading',   st: 'work',  lines: ['Читает код', 'Изучает файлы'],             tips: ['Вникает в детали', 'Читает между строк'] },
  searching: { img: 'searching', st: 'work',  lines: ['Ищет по проекту', 'Роется в коде'],        tips: ['Где-то оно точно было…', 'Детектив за работой'] },
  terminal:  { img: 'terminal',  st: 'work',  lines: ['Работает в терминале', 'Запускает команды'], tips: ['> _', 'Чёрный экран — лучший друг'] },
  script:    { img: 'terminal',  st: 'work',  lines: ['Запускает скрипт'],                        tips: ['Поехали!'] },
  build:     { img: 'build',     st: 'work',  lines: ['Собирает проект'],                         tips: ['Каска надета, сборка идёт', 'Только бы собралось'] },
  test:      { img: 'test',      st: 'work',  lines: ['Гоняет тесты', 'Проверяет работу'],        tips: ['Наука требует проверок', 'Зелёные — значит хорошо'] },
  git:       { img: 'git',       st: 'work',  lines: ['Возится с git'],                           tips: ['Ветки, коммиты, вот это всё'] },
  commit:    { img: 'git',       st: 'work',  lines: ['Делает коммит'],                           tips: ['Сохраняет историю'] },
  push:      { img: 'git',       st: 'work',  lines: ['Пушит изменения'],                         tips: ['Улетело на сервер'] },
  install:   { img: 'install',   st: 'work',  lines: ['Ставит зависимости'],                      tips: ['Распаковывает коробки'] },
  server:    { img: 'server',    st: 'work',  lines: ['Работает на сервере'],                     tips: ['Где-то в облаках'] },
  web:       { img: 'web',       st: 'work',  lines: ['Ищет в интернете', 'Гуглит'],              tips: ['Сёрфит по сети', 'Читает документацию'] },
  browser:   { img: 'web',       st: 'work',  lines: ['Работает в браузере'],                     tips: ['Клик-клик'] },
  agents:    { img: 'agents',    st: 'work',  lines: ['Командует агентами', 'Раздаёт задачи'],     tips: ['Маленькие помощники в деле', 'Король команды'] },
  planning:  { img: 'planning',  st: 'think', lines: ['Составляет план', 'Планирует'],            tips: ['Сначала план — потом код', 'Пункт за пунктом'] },
  question:  { img: 'question',  st: 'wait',  lines: ['Задаёт вопрос', 'Ждёт ответа'],            tips: ['Нужно твоё мнение'] },
  waiting:   { img: 'waiting',   st: 'wait',  lines: ['Ждёт разрешения', 'Просит подтверждения'], tips: ['Можно? Ну пожалуйста'] },
  error:     { img: 'error',     st: 'error', lines: ['Разбирается с ошибкой', 'Чинит ошибку'],   tips: ['Ой. Сейчас починим', 'Это не баг, это фича'] },
  compact:   { img: 'compact',   st: 'think', lines: ['Сжимает память'],                          tips: ['Утрамбовывает контекст'] },
  tools:     { img: 'tools',     st: 'work',  lines: ['Использует инструменты'],                  tips: ['Подкручивает гайки'] },
  done:      { img: 'done',      st: 'done',  lines: ['Готово!', 'Закончил задачу'],              tips: ['Миссия выполнена', 'Можно принимать работу'] },
  idle:      { img: 'idle',      st: 'done',  lines: ['Ждёт новую задачу', 'Свободен'],           tips: ['Чем займёмся дальше?', 'Готов к новым идеям'] },
  sleeping:  { img: 'sleeping',  st: 'sleep', lines: ['Дремлет', 'Спит у клавиатуры'],            tips: ['Zzz… разбуди задачей', 'Тихий час'] },
};
const ST_TEXT = { work: 'Работает', think: 'Думает', wait: 'Ждёт тебя', error: 'Что-то пошло не так', done: 'Готово', sleep: 'Отдыхает' };

const LANGS = {
  js: 'JavaScript', mjs: 'JavaScript', cjs: 'JavaScript', jsx: 'React', ts: 'TypeScript', tsx: 'React',
  java: 'Java', kt: 'Kotlin', kts: 'Kotlin', gradle: 'Gradle', py: 'Python', rs: 'Rust', go: 'Go',
  c: 'C', h: 'C', cpp: 'C++', cc: 'C++', hpp: 'C++', cs: 'C#', rb: 'Ruby', php: 'PHP', lua: 'Lua',
  swift: 'Swift', dart: 'Dart', sh: 'Shell', bash: 'Shell', ps1: 'PowerShell', bat: 'Batch', cmd: 'Batch',
  html: 'HTML', htm: 'HTML', css: 'CSS', scss: 'SCSS', vue: 'Vue', svelte: 'Svelte', sql: 'SQL',
  json: 'JSON', yml: 'YAML', yaml: 'YAML', toml: 'TOML', xml: 'XML', ini: 'конфиг', properties: 'конфиг',
  md: 'Markdown', txt: 'текст', glsl: 'GLSL', vsh: 'шейдер', fsh: 'шейдер', mcfunction: 'mcfunction',
  ipynb: 'Jupyter',
};
const TEXT_EXT = new Set(['md', 'txt', 'rst', 'adoc']);

function lang(file) {
  const m = /\.([a-z0-9]+)$/i.exec(file || '');
  return m ? LANGS[m[1].toLowerCase()] || '' : '';
}

function classifyCommand(cmd) {
  const c = (cmd || '').toLowerCase();
  if (/\bgit\s+commit\b/.test(c)) return ['commit', 'Git'];
  if (/\bgit\s+push\b/.test(c)) return ['push', 'Git'];
  if (/\bgh\s/.test(c)) return ['git', 'GitHub'];
  if (/\bgit\s/.test(c)) return ['git', 'Git'];
  if (/(\btest\b|pytest|jest|vitest|gametest|\bmocha\b|cargo test|go test)/.test(c)) return ['test', ''];
  if (/(npm|pnpm|yarn)\s+(i|install|ci|add)\b|pip3?\s+install|cargo add|winget|choco\s+install/.test(c)) return ['install', ''];
  if (/gradlew|\bgradle\b/.test(c)) return ['build', 'Gradle'];
  if (/\bmvn\b/.test(c)) return ['build', 'Maven'];
  if (/cargo\s+(build|run)/.test(c)) return ['build', 'Cargo'];
  if (/(npm|pnpm|yarn)\s+(run\s+)?build|\btsc\b|vite build|electron-builder|\bmake\b|cmake|dotnet build|\bcsc\b|javac/.test(c)) return ['build', ''];
  if (/\b(ssh|scp|sftp|rsync)\b|paramiko/.test(c)) return ['server', ''];
  if (/\b(curl|wget)\b|invoke-webrequest/.test(c)) return ['web', ''];
  if (/^\s*(python3?|py|node|deno|bun)\b/.test(c)) return ['script', /^\s*(python3?|py)\b/.test(c) ? 'Python' : 'Node.js'];
  return ['terminal', ''];
}

function classifyTool(m) {
  const t = m.tool;
  if (/^(Edit|Write|MultiEdit|NotebookEdit)$/.test(t)) {
    const ext = (/\.([a-z0-9]+)$/i.exec(m.file || '') || [])[1] || '';
    return [TEXT_EXT.has(ext.toLowerCase()) ? 'writing' : 'coding', lang(m.file)];
  }
  if (t === 'Read') return ['reading', lang(m.file)];
  if (/^(Glob|Grep|LS|ToolSearch)$/.test(t)) return ['searching', ''];
  if (t === 'Bash' || t === 'PowerShell') return classifyCommand(m.cmd);
  if (/^(WebSearch|WebFetch)$/.test(t)) return ['web', ''];
  if (/^(Agent|Task|SendMessage)$/.test(t)) return ['agents', ''];
  if (/^(TodoWrite|TaskCreate|TaskUpdate|EnterPlanMode|ExitPlanMode)$/.test(t)) return ['planning', ''];
  if (t === 'AskUserQuestion') return ['question', ''];
  if (/claude-in-chrome|Claude_Browser/i.test(t)) return ['browser', ''];
  if (/^mcp__|^Skill$/.test(t)) return ['tools', ''];
  return ['thinking', ''];
}

function plural(n, one, few, many) {
  const a = n % 10, b = n % 100;
  if (a === 1 && b !== 11) return one;
  if (a >= 2 && a <= 4 && (b < 12 || b > 14)) return few;
  return many;
}

// ---------------- сессии ----------------

const sessions = new Map();
let lastEventAt = Date.now();
let preview = null; // { kind, until }

function newSession(m) {
  return {
    sid: m.sid, pid: m.pid || 0, pidChecked: false,
    start: m.t, taskStart: m.t, lastAt: m.t,
    kind: 'hello', ctx: '', kindAt: m.t, prevKind: 'hello', prevCtx: '', fromTool: false,
    stopAt: 0, errorUntil: 0,
    edits: 0, cmds: 0, tasks: 0, errors: 0, agentsActive: 0, editTimes: [],
  };
}

function setKind(s, kind, ctx, t, fromTool) {
  if (t < s.kindAt) return; // хуки асинхронные: старое событие могло прийти позже нового
  if (kind !== 'thinking' || !fromTool) { s.prevKind = kind; s.prevCtx = ctx; }
  s.kind = kind; s.ctx = ctx || ''; s.kindAt = t; s.fromTool = !!fromTool;
}

function onEvent(m) {
  if (!m || !m.ev) return;
  lastEventAt = Date.now();
  if (m.ev === 'SessionEnd') { sessions.delete(m.sid); scheduleSave(); return; }
  let s = sessions.get(m.sid);
  if (!s) { s = newSession(m); sessions.set(m.sid, s); }
  if (m.pid && m.pid !== s.pid) { s.pid = m.pid; s.pidChecked = false; }
  s.lastAt = m.t;
  const sub = !!m.agent;

  switch (m.ev) {
    case 'SessionStart':
      if (m.source === 'compact') setKind(s, 'thinking', '', m.t);
      else { setKind(s, 'hello', '', m.t); s.stopAt = m.t; }
      break;
    case 'UserPromptSubmit':
      s.tasks++; s.taskStart = m.t; s.stopAt = 0; s.errorUntil = 0;
      setKind(s, 'thinking', '', m.t);
      break;
    case 'PreToolUse': {
      s.stopAt = 0;
      s.errorUntil = Math.min(s.errorUntil, m.t + 3000);
      if (sub) { setKind(s, 'agents', '', m.t); break; }
      const [k, ctx] = classifyTool(m);
      setKind(s, k, ctx, m.t);
      break;
    }
    case 'PostToolUse':
      if (/^(Edit|Write|MultiEdit|NotebookEdit)$/.test(m.tool)) { s.edits++; s.editTimes.push(m.t); }
      if (m.tool === 'Bash' || m.tool === 'PowerShell') s.cmds++;
      if (!sub && !s.stopAt) setKind(s, 'thinking', '', m.t, true);
      break;
    case 'PostToolUseFailure':
      s.errors++;
      if (!sub) { s.errorUntil = m.t + 8000; setKind(s, 'thinking', '', m.t, true); }
      break;
    case 'PermissionRequest':
      setKind(s, 'waiting', '', m.t);
      break;
    case 'PermissionDenied':
      setKind(s, 'thinking', '', m.t);
      break;
    case 'Notification':
      if (m.note === 'permission_prompt') setKind(s, 'waiting', '', m.t);
      else if (m.note === 'idle_prompt' && !s.stopAt) { s.stopAt = m.t; setKind(s, 'idle', '', m.t); }
      break;
    case 'SubagentStart': s.agentsActive++; break;
    case 'SubagentStop': s.agentsActive = Math.max(0, s.agentsActive - 1); break;
    case 'PreCompact': setKind(s, 'compact', '', m.t); break;
    case 'PostCompact': setKind(s, s.stopAt ? 'idle' : 'thinking', '', m.t); break;
    case 'Stop':
    case 'StopFailure':
      s.stopAt = m.t; s.agentsActive = 0;
      setKind(s, m.ev === 'Stop' ? 'done' : 'error', '', m.t);
      break;
    default: break;
  }
  scheduleSave();
}

function effective(s, now) {
  let kind = s.kind, ctx = s.ctx;
  // короткие "думает" между инструментами не мигают — держим последний инструмент
  if (kind === 'thinking' && s.fromTool && now - s.kindAt < 6000) { kind = s.prevKind; ctx = s.prevCtx; }
  if (kind === 'thinking' && s.agentsActive > 0) kind = 'agents';
  if (now < s.errorUntil && !['waiting', 'question', 'done'].includes(kind)) kind = 'error';
  if (s.stopAt && (kind === 'done' || kind === 'idle' || kind === 'hello')) {
    const idle = (now - s.stopAt) / 1000;
    if (idle > cfg.sleepAfterSec) kind = 'sleeping';
    else if (idle > (kind === 'hello' ? 20 : cfg.idleAfterSec)) kind = 'idle';
  }
  return { kind, ctx };
}

function pick(list, seed) {
  return list[Math.abs(seed) % list.length];
}

function asset(name) {
  const base = cfg.assetBase || '';
  if (!base) return undefined;
  return base.replace(/\/?$/, '/') + name + '.png' + (cfg.assetVersion ? '?v=' + cfg.assetVersion : '');
}

function buildActivity(now) {
  let best = null;
  for (const s of sessions.values()) {
    // рабочая сессия важнее спящей, свежая важнее старой
    const busy = s.stopAt ? 0 : 1;
    if (!best || busy > best.busy || (busy === best.busy && s.lastAt > best.s.lastAt)) best = { s, busy };
  }
  if (!best && !preview) return null;
  const s = best ? best.s : newSession({ sid: 'preview', t: now });
  let { kind, ctx } = effective(s, now);
  if (preview && now < preview.until) { kind = preview.kind; ctx = preview.ctx || ''; } else preview = null;
  const k = KINDS[kind] || KINDS.thinking;
  const seed = Math.floor(s.kindAt / 1000) + kind.length;

  let img = k.img;
  let tip = pick(k.tips, seed);
  s.editTimes = s.editTimes.filter((t) => now - t < 180000);
  const hour = new Date(now).getHours();
  if (kind === 'coding' && s.editTimes.length >= 8) {
    img = 'fire';
    tip = 'В ударе! ' + s.editTimes.length + ' ' + plural(s.editTimes.length, 'правка', 'правки', 'правок') + ' за 3 минуты';
  } else if (hour < 6 && ['thinking', 'idle', 'reading', 'planning'].includes(kind)) {
    img = 'night';
    tip = 'Ночная смена';
  }

  const parts = [];
  if (cfg.showContext && ctx) parts.push(ctx);
  if (s.edits > 0) parts.push(s.edits + ' ' + plural(s.edits, 'правка', 'правки', 'правок'));
  else if (s.cmds > 0) parts.push(s.cmds + ' ' + plural(s.cmds, 'команда', 'команды', 'команд'));
  if (!parts.length) parts.push(s.tasks > 0 ? 'Задача №' + s.tasks : 'Новая сессия');
  if (sessions.size > 1) parts.push(sessions.size + ' ' + plural(sessions.size, 'окно', 'окна', 'окон'));

  const start = cfg.timer === 'task' && !s.stopAt ? s.taskStart : s.start;
  const act = {
    type: 0,
    details: pick(k.lines, seed),
    state: parts.join(' · '),
    timestamps: { start: Math.floor(start) },
    assets: {
      large_image: asset(img),
      large_text: tip,
      small_image: asset('st_' + k.st),
      small_text: ST_TEXT[k.st],
    },
    instance: false,
  };
  if (!act.assets.large_image) delete act.assets;
  const btns = (cfg.buttons || []).filter((b) => b && b.label && b.url).slice(0, 2);
  if (btns.length) act.buttons = btns.map((b) => ({ label: String(b.label).slice(0, 32), url: b.url }));
  return act;
}

// ---------------- сохранение ----------------

let saveTimer = null;
function scheduleSave() {
  if (saveTimer) return;
  saveTimer = setTimeout(() => {
    saveTimer = null;
    try { fs.writeFileSync(SAVE, JSON.stringify([...sessions.values()])); } catch (_) { /* не критично */ }
  }, 2000);
}

function restore() {
  try {
    const list = JSON.parse(fs.readFileSync(SAVE, 'utf8'));
    for (const s of list) if (s.pid && alive(s.pid)) sessions.set(s.sid, Object.assign(s, { pidChecked: true }));
  } catch (_) { /* первый запуск */ }
}

function alive(pid) {
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; }
}

// ---------------- главный цикл ----------------

const discord = new Discord();
let lastSent = '';
let lastSentAt = 0;
discord.onReady = () => { lastSent = ''; lastSentAt = 0; };

function tick() {
  const now = Date.now();
  loadConfig();

  for (const s of sessions.values()) {
    if (!s.pid) continue;
    if (!s.pidChecked) {
      // если родитель хука уже умер (хук шёл через оболочку) — по pid не следим
      if (now - s.lastAt > 5000) { s.pidChecked = true; if (!alive(s.pid)) s.pid = 0; }
    } else if (now % 15000 < 1000 && !alive(s.pid)) {
      sessions.delete(s.sid);
      scheduleSave();
    }
  }

  if (!sessions.size && !preview && now - lastEventAt > cfg.exitAfterSec * 1000) {
    log('сессий нет — выхожу');
    shutdown();
    return;
  }

  if (!cfg.enabled) {
    if (discord.sock) { discord.setActivity(null); setTimeout(() => discord.close(), 300); }
    return;
  }
  discord.connect(cfg.clientId);
  if (!discord.ready) return;
  const act = buildActivity(now);
  const json = JSON.stringify(act);
  if (json === lastSent) return;
  if (now - lastSentAt < 4000) return; // Discord пускает 5 обновлений за 20 секунд
  discord.setActivity(act);
  lastSent = json;
  lastSentAt = now;
}

function shutdown() {
  try {
    if (discord.ready) discord.setActivity(null);
  } catch (_) { /* уже закрыт */ }
  setTimeout(() => process.exit(0), 300);
}

// ---------------- труба для хуков и управления ----------------

const server = net.createServer((sock) => {
  let buf = '';
  sock.setEncoding('utf8');
  sock.on('error', () => {});
  sock.on('data', (d) => {
    buf += d;
    let i;
    while ((i = buf.indexOf('\n')) >= 0) {
      const line = buf.slice(0, i);
      buf = buf.slice(i + 1);
      let m;
      try { m = JSON.parse(line); } catch (_) { continue; }
      if (m.ctl) control(m, sock); else onEvent(m);
    }
  });
});

function control(m, sock) {
  const now = Date.now();
  if (m.ctl === 'status') {
    const list = [...sessions.values()].map((s) => Object.assign({}, s, { show: effective(s, now) }));
    sock.end(JSON.stringify({ pid: process.pid, discord: discord.ready, clientId: cfg.clientId, sessions: list, activity: buildActivity(now) }, null, 2) + '\n');
  } else if (m.ctl === 'preview') {
    preview = { kind: m.kind, ctx: m.ctx || '', until: now + (m.sec || 20) * 1000 };
    lastEventAt = now;
    sock.end('ok\n');
  } else if (m.ctl === 'stop') {
    sock.end('bye\n');
    shutdown();
  } else sock.end('?\n');
}

server.on('error', (e) => {
  if (e.code === 'EADDRINUSE') process.exit(0); // уже работает другой демон
  log('pipe:', e.message);
  process.exit(1);
});

server.listen(PIPE, () => {
  loadConfig();
  restore();
  log('демон запущен, pid', process.pid);
  setInterval(tick, 1000);
  tick();
});

process.on('uncaughtException', (e) => log('crash:', e.stack || e.message));
