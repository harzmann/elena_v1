import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export const prefix = 'ELENA-ID/1:';
export const suffix = ':END-ELENA-ID';
export const sha = data => crypto.createHash('sha256').update(data).digest('hex');
export function canonical(value) {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value !== null && typeof value === 'object') return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
  return JSON.stringify(value);
}
const skip = new Set(['.git', '.pio', '.venv', 'node_modules', '__pycache__', 'dist', 'build', '.pytest_cache', '.ruff_cache']);
const text = new Set(['.py','.h','.c','.cpp','.ini','.json','.ts','.tsx','.mjs','.js','.html','.css','.txt','.md','.svg','.csv','.lock']);
export function walk(directory, relative = '') {
  let names = [];
  for (const entry of fs.readdirSync(directory, {withFileTypes: true})) {
    if (skip.has(entry.name) || entry.name.startsWith('.env')) continue;
    const name = relative ? relative + '/' + entry.name : entry.name;
    if (entry.isSymbolicLink()) throw new Error('Build inputs/artifacts must not contain symbolic links');
    if (entry.isDirectory()) names.push(...walk(path.join(directory, entry.name), name));
    else if (!['.pyc','.pyo','.tsbuildinfo'].includes(path.extname(entry.name))) names.push(name);
  }
  return names.sort();
}
export function webIdentity(root) {
  const config = JSON.parse(fs.readFileSync(path.join(root, 'build_identity.json'), 'utf8'));
  const names = new Set(['build_identity.json','build_support/__init__.py','build_support/binary_identity.py','build_support/identity.mjs','build_support/pe_identity.py',
    ...['index.html','package.json','package-lock.json','tsconfig.json','vite.config.ts'].map(p => 'webzentrale/frontend/' + p)]);
  for (const folder of ['src','public','tools']) {
    const base = 'webzentrale/frontend/' + folder;
    for (const name of walk(path.join(root, base))) names.add(base + '/' + name);
  }
  const inventory = [...names].sort().map(name => {
    let data = fs.readFileSync(path.join(root, name));
    if (text.has(path.extname(name))) data = Buffer.from(data.toString('utf8').replaceAll('\r\n','\n'));
    return {path:name, sha256:sha(data)};
  });
  const record = {schema:1, origin:config.origin, component:'web', component_id:config.components.web,
    target:'web-production', source:sha(canonical(inventory))};
  record.build = sha(canonical(record));
  return record;
}
export const wrapped = record => prefix + canonical(record) + suffix;
