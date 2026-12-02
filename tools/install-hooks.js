// Добавляет (или убирает с --remove) хуки ClaudeRPC в ~/.claude/settings.json, не трогая остальные.
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

const file = path.join(os.homedir(), '.claude', 'settings.json');
const hook = path.join(path.dirname(__dirname), 'hook.js');
const EVENTS = ['SessionStart', 'SessionEnd', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'PostToolUseFailure',
  'PermissionRequest', 'PermissionDenied', 'Notification', 'Stop', 'StopFailure', 'SubagentStart', 'SubagentStop',
  'PreCompact', 'PostCompact'];
const remove = process.argv.includes('--remove');

const settings = JSON.parse(fs.readFileSync(file, 'utf8'));
fs.writeFileSync(file + '.bak-claude-rpc', JSON.stringify(settings, null, 2));
settings.hooks = settings.hooks || {};

const ours = (h) => Array.isArray(h.args) && h.args.some((a) => /ClaudeRPC[\\/]hook\.js$/i.test(a));
for (const ev of Object.keys(settings.hooks)) {
  settings.hooks[ev] = settings.hooks[ev]
    .map((g) => Object.assign({}, g, { hooks: (g.hooks || []).filter((h) => !ours(h)) }))
    .filter((g) => g.hooks.length);
  if (!settings.hooks[ev].length) delete settings.hooks[ev];
}
if (!remove) {
  for (const ev of EVENTS) {
    (settings.hooks[ev] = settings.hooks[ev] || []).push({
      hooks: [{ type: 'command', command: process.execPath, args: [hook, ev], async: true, timeout: 10 }],
    });
  }
}
fs.writeFileSync(file, JSON.stringify(settings, null, 2) + '\n');
console.log(remove ? 'хуки убраны' : 'хуки добавлены: ' + EVENTS.length);
