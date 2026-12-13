#!/usr/bin/env node
/**
 * Instant launcher for the local Skill Catalog web app (0-token, <0.2s open).
 * Starts server.mjs silently in background if not running, then opens default browser.
 */
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';

const PORT = Number(process.env.SKILL_CATALOG_PORT || 47891);
const URL_BASE = `http://127.0.0.1:${PORT}`;
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SERVER_SCRIPT = path.join(__dirname, 'server.mjs');

function checkHealth(timeoutMs = 300) {
  return new Promise(resolve => {
    const req = http.get(`${URL_BASE}/api/health`, { timeout: timeoutMs }, res => {
      res.resume();
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.on('timeout', () => { req.destroy(); resolve(false); });
  });
}

function stopServer() {
  return new Promise(resolve => {
    const req = http.request(`${URL_BASE}/api/shutdown`, { method: 'POST', timeout: 500 }, res => {
      res.resume();
      resolve(true);
    });
    req.on('error', () => resolve(false));
    req.end();
  });
}

function openBrowser(url) {
  if (process.platform === 'win32') {
    const child = spawn('cmd.exe', ['/c', 'start', '', url], {
      detached: true,
      stdio: 'ignore',
      windowsHide: true,
    });
    child.unref();
  } else if (process.platform === 'darwin') {
    spawn('open', [url], { detached: true, stdio: 'ignore' }).unref();
  } else {
    spawn('xdg-open', [url], { detached: true, stdio: 'ignore' }).unref();
  }
}

async function main() {
  const arg = process.argv[2];
  if (arg === 'stop') {
    const ok = await stopServer();
    console.log(ok ? 'Skill Catalog 本地服务已停止。' : 'Skill Catalog 服务未运行。');
    return;
  }

  let alive = await checkHealth();
  if (!alive) {
    const child = spawn(process.execPath, [SERVER_SCRIPT], {
      detached: true,
      stdio: 'ignore',
      windowsHide: true,
    });
    child.unref();

    for (let i = 0; i < 30; i++) {
      await new Promise(r => setTimeout(r, 80));
      alive = await checkHealth(200);
      if (alive) break;
    }
  }

  if (arg !== '--no-open') {
    openBrowser(URL_BASE);
  }
}

main();
