// Хук Claude Code: берёт событие из stdin и отдаёт его демону по локальной трубе.
// Если демон не запущен — запускает его. Ничего не пишет в stdout, чтобы не мешать Claude.
'use strict';
const net = require('net');
const path = require('path');
const { spawn } = require('child_process');

const PIPE = '\\\\.\\pipe\\claude-code-rpc';
const evName = process.argv[2] || '';

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (c) => { raw += c; });
process.stdin.on('end', () => main());
setTimeout(() => main(), 3000).unref();

let started = false;
function main() {
  if (started) return;
  started = true;
  let input = {};
  try { input = JSON.parse(raw || '{}'); } catch (_) { /* пустой ввод */ }
  const ti = input.tool_input || {};
  const msg = {
    t: Date.now(),
    ev: input.hook_event_name || evName,
    sid: input.session_id || 'default',
    pid: process.ppid,
    tool: input.tool_name || '',
    file: ti.file_path || ti.notebook_path || ti.path || '',
    cmd: typeof ti.command === 'string' ? ti.command.slice(0, 300) : '',
    subagent: ti.subagent_type || '',
    note: input.notification_type || '',
    source: input.source || '',
    agent: input.agent_id || '',
    mode: input.permission_mode || '',
  };
  send(JSON.stringify(msg) + '\n', 0);
}

function send(line, attempt) {
  const sock = net.connect(PIPE);
  sock.setTimeout(1500);
  let sent = false;
  sock.on('connect', () => { sent = true; sock.end(line); });
  sock.on('close', () => { if (sent) process.exit(0); });
  sock.on('timeout', () => sock.destroy());
  sock.on('error', () => {
    sock.destroy();
    if (attempt === 0) spawnDaemon();
    if (attempt < 12) setTimeout(() => send(line, attempt + 1), 200);
    else process.exit(0);
  });
}

function spawnDaemon() {
  const child = spawn(process.execPath, [path.join(__dirname, 'daemon.js')], {
    detached: true,
    stdio: 'ignore',
    windowsHide: true,
    cwd: __dirname,
  });
  child.unref();
}
