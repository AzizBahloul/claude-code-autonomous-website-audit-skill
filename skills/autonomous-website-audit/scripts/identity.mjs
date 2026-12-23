// A storage file alone does not establish authentication. Check the application.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';

const digest = data => createHash('sha256').update(data).digest('hex');
const retry = 'Sign in again through the local app and save a new session.';

export function localUrl(base, relative = '/') {
  const url = new URL(relative, base);
  if (!['http:', 'https:'].includes(url.protocol) ||
      !['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) ||
      url.username || url.password || url.origin !== new URL(base).origin)
    throw new Error('Expected a same-origin loopback URL');
  return url.href;
}

export async function saveSession(context, file) {
  const data = JSON.stringify(await context.storageState({ indexedDB: true }));
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  for (const [dest, value] of [[file, data], [file + '.sha256', digest(data)]]) {
    fs.writeFileSync(dest, value, { mode: 0o600 });
    fs.chmodSync(dest, 0o600);
  }
}

export function readSession(file) {
  if (!file) return undefined;
  const data = fs.readFileSync(file);
  const state = JSON.parse(data);
  const valid = state.cookies?.some(c => c.expires === -1 || c.expires > Date.now() / 1000)
    || state.origins?.some(o => o.localStorage?.length || o.indexedDB?.length);
  if (!valid) throw new Error('Empty or expired session. ' + retry);
  if (!fs.existsSync(file + '.sha256') || fs.readFileSync(file + '.sha256', 'utf8') !== digest(data))
    throw new Error('Unregistered or edited session. ' + retry);
  return state;
}

export async function verifyIdentity(context, base, label, storage, matrixFile) {
  if (!storage && label === 'anon') return false;
  if (!storage || label === 'anon') throw new Error('Persona does not match storage. ' + retry);
  const config = matrixFile || path.resolve(process.env.WEBSITE_AUDIT_DIR || '.website-audit', 'matrix.json');
  const probe = JSON.parse(fs.readFileSync(config, 'utf8')).identities?.[label];
  if (!probe?.path || !probe.account || !probe.role)
    throw new Error('Configure an identity path, account and role for ' + label);
  const url = localUrl(base, probe.path);
  let page;
  try {
    if (probe.selector) {
      // Use an authenticated app view for clients with browser-managed auth.
      page = await context.newPage();
      const response = await page.goto(url, {waitUntil:'domcontentloaded', timeout:10000});
      if (!response?.ok()) throw new Error();
      const marker = page.locator(probe.selector);
      await marker.waitFor({state:'visible', timeout:5000});
      localUrl(base, page.url());
      if ((await marker.innerText()).trim() !== probe.account ||
          await marker.getAttribute(probe.roleAttribute || 'data-role') !== probe.role) throw new Error();
    } else {
      const response = await context.request.get(url, {maxRedirects:0, timeout:10000});
      try {
        if (response.status() !== 200) throw new Error();
        const user = await response.json();
        const field = key => key.split('.').reduce((obj, part) => obj?.[part], user);
        if (field(probe.accountField || 'email') !== probe.account ||
            field(probe.roleField || 'role') !== probe.role) throw new Error();
        for (const [key, expected] of Object.entries(probe.scope || {}))
          if (field(key) !== expected) throw new Error();
      } finally { await response.dispose(); }
    }
    return true;
  } catch {
    throw new Error('Could not verify account and role for ' + label + '. ' + retry);
  } finally { await page?.close(); }
}

export function requireSandbox() {
  const marker = '/run/audit-parent-net';
  const parent = fs.existsSync(marker) ? fs.readFileSync(marker, 'utf8') : '';
  if (!/^net:\[\d+\]$/.test(parent) || parent === fs.readlinkSync('/proc/self/ns/net') ||
      Object.keys(os.networkInterfaces()).join() !== 'lo') {
    throw new Error('Private loopback required. Run the stack and browser via local_only.py.');
  }
}
