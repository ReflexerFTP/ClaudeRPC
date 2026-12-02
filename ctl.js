// Управление демоном: node ctl.js status | preview <вид> [сек] | demo | stop
'use strict';
const net = require('net');
const PIPE = '\\\\.\\pipe\\claude-code-rpc';

function ask(obj) {
  return new Promise((resolve) => {
    let out = '';
    const s = net.connect(PIPE, () => s.write(JSON.stringify(obj) + '\n'));
    s.setEncoding('utf8');
    s.on('data', (d) => { out += d; });
    s.on('end', () => resolve(out));
    s.on('error', () => resolve('демон не запущен\n'));
  });
}

const KINDS = ['hello', 'thinking', 'coding', 'writing', 'reading', 'searching', 'terminal', 'build', 'test',
  'commit', 'install', 'server', 'web', 'agents', 'planning', 'question', 'waiting', 'error', 'compact',
  'tools', 'done', 'idle', 'sleeping'];

(async () => {
  const [cmd, a, b] = process.argv.slice(2);
  if (cmd === 'preview') process.stdout.write(await ask({ ctl: 'preview', kind: a || 'coding', sec: Number(b) || 20 }));
  else if (cmd === 'demo') {
    const step = Number(a) || 6;
    for (const k of KINDS) {
      process.stdout.write(k + '\n');
      await ask({ ctl: 'preview', kind: k, sec: step + 1 });
      await new Promise((r) => setTimeout(r, step * 1000));
    }
  } else if (cmd === 'stop') process.stdout.write(await ask({ ctl: 'stop' }));
  else process.stdout.write(await ask({ ctl: 'status' }));
})();
