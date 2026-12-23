// Run an explicitly supplied local Playwright module. Never auto-load code from a page.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { localUrl, readSession, verifyIdentity, requireSandbox } from './identity.mjs';

requireSandbox();
const job = JSON.parse(process.env.AUDIT_EVIDENCE);
const { base, persona, storage, stage, access, url, route, folder, themes, themeKey } = job;
const target = localUrl(base, url);
const { default: test } = await import(pathToFileURL(path.resolve(process.argv[2])));
const widths = {desktop: 1440, tablet: 768, phone: 390};
const heights = {desktop: 900, tablet: 1024, phone: 844};
const actions = new Set(['click', 'dblclick', 'tap', 'press', 'fill', 'check', 'uncheck',
  'selectOption', 'setInputFiles', 'dragTo', 'hover', 'focus', 'pressSequentially']);

function playwright() {
  for (const req of [createRequire(path.resolve('project.cjs')), createRequire(import.meta.url)]) {
    for (const mod of ['playwright', '@playwright/test']) {
      try { return req(mod); } catch { /* next installation */ }
    }
  }
  throw new Error('Run setup.sh first');
}

// Same structural key as the capture, computed on the actual element before the action.
function controlId(element) {
  const parts = [];
  for (let node = element; node; node = node.parentElement) {
    let index = 1;
    for (let prev = node.previousElementSibling; prev; prev = prev.previousElementSibling) index++;
    parts.unshift(node.localName + ':nth-child(' + index + ')');
  }
  const host = element.getRootNode().host;
  return (host ? controlId(host) + ' >>> ' : '') + parts.join('>');
}

async function exercise(browser, width, theme) {
  const context = await browser.newContext({
    storageState: readSession(storage), colorScheme: theme, reducedMotion: 'reduce',
    viewport: { width: widths[width], height: heights[width] },
    isMobile: width !== 'desktop', hasTouch: width !== 'desktop', serviceWorkers: 'block',
  });
  try {
    context.setDefaultTimeout(10000);
    await context.route('**/*', route => {
      const u = new URL(route.request().url());
      return ['localhost','127.0.0.1','[::1]'].includes(u.hostname) ? route.continue() : route.abort();
    });
    if (themeKey) await context.addInitScript(([k,v]) => localStorage.setItem(k,v), [themeKey,theme]);
    const signedIn = await verifyIdentity(context, base, persona, storage);
    const page = await context.newPage();
    await page.goto(target, { waitUntil: 'domcontentloaded' });
    if (job.waitFor && access === 'allow') await page.waitForSelector(job.waitFor);
    const assertions = Object.create(null);
    const interactions = Object.create(null);
    async function check(key, detail, predicate) {
      if (typeof detail !== 'string' || detail.trim().length < 8 || typeof predicate !== 'function')
        throw new Error('Provide an assertion description and a predicate for ' + key);
      if (await predicate() !== true) throw new Error('Assertion failed: ' + key);
      assertions[key] = detail;
    }
    async function act(locator, method, args, detail, predicate) {
      const id = await locator.evaluate(controlId);
      const element = await locator.elementHandle();
      if (!element || await element.evaluate(controlId) !== id) throw new Error('Target changed before action');
      if (method === 'disabled') {
        if (!(await locator.isDisabled()) && !(await locator.evaluate(el => el.readOnly === true)))
          throw new Error('Expected disabled or read-only control');
      } else if (['passive', 'focus', 'hover'].includes(method)) {
        if (await locator.evaluate(el => el.matches('button,a[href],input,select,textarea,summary,[onclick],[contenteditable=true],[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=switch]')))
          throw new Error('Interactive control requires an action');
        if (method !== 'passive') await locator[method](...args);
      } else {
        if (!actions.has(method) || !Array.isArray(args)) throw new Error('Unsupported Playwright action');
        await locator[method](...args);
      }
      await check('control:' + id, detail, predicate);
      interactions[id] = method;
    }
    async function removed(id, detail, predicate) {
      if (!/^[a-zA-Z0-9_:-]+\d*\(\d+\)(?:\s*>+\s*[a-zA-Z0-9_:-]+\(\d+\))*$/.test(id) ||
          await page.locator(id.replaceAll(' >>> ', ' ')).count())
        throw new Error('Expected a missing baseline control');
      await check('control:' + id, detail, predicate);
      interactions[id] = 'removed';
    }
    await test({page, context, persona, stage, width, theme, target, access, check, act, removed});
    if (!assertions[access]) throw new Error('Missing ' + access + ' assertion');
    await verifyIdentity(context, base, persona, storage);
    return { signedIn, identityVerified: true, assertions, interactions };
  } finally { await context.close(); }
}

const browser = await playwright().chromium.launch({ headless: true });
try {
  const runs = {};
  for (const width of access === 'allow' ? Object.keys(widths) : ['desktop']) {
    for (const theme of access === 'allow' ? themes : ['light']) {
      runs[width + '__' + theme] = await exercise(browser, width, theme);
    }
  }
  const result = {route, persona, stage, base, attempt: job.attempt, contract: job.contract,
    source: job.source, passed: true, runner: 'playwright', runs};
  fs.writeFileSync(path.join(folder, persona + '.' + stage + '.json'), JSON.stringify(result, null, 2));
} finally { await browser.close(); }
