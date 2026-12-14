import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';

export default function buildIdentity() {
  let root, record, helper, outDir;
  const entries = [];
  return {
    name: 'elena-build-identity', enforce: 'post', apply: 'build',
    async configResolved(config) {
      root = process.env.ELENA_SOURCE_ROOT || path.resolve(config.root, '../..');
      const location = path.join(root, 'build_support/identity.mjs');
      helper = await import(pathToFileURL(location).href);
      record = helper.webIdentity(root);
      outDir = path.resolve(config.root, config.build.outDir);
    },
    augmentChunkHash(chunk) { return chunk.isEntry ? helper.wrapped(record) : ''; },
    generateBundle: {
      order: 'post',
      handler(_options, bundle) {
        for (const entry of Object.values(bundle)) {
          if (entry.type === 'chunk' && entry.isEntry) {
            entries.push(entry.fileName);
            entry.code = '/*!' + helper.wrapped(record) + '*/\n' + entry.code;
          }
        }
        const index = bundle['index.html'];
        if (!index || index.type !== 'asset') throw new Error('Build identity requires an index.html asset');
        const encoded = Buffer.from(helper.canonical(record)).toString('base64');
        index.source = String(index.source).replace('</head>', '<meta name="elena-build" content="' + encoded + '"/></head>');
      },
    },
    writeBundle: {
      order: 'post',
      handler() {
        const files = {};
        for (const name of helper.walk(outDir)) {
          if (name !== 'build-identity.json') files[name] = helper.sha(fs.readFileSync(path.join(outDir, name)));
        }
        fs.writeFileSync(path.join(outDir, 'build-identity.json'), JSON.stringify({identity:record, files}, null, 2) + '\n');
        const index = fs.readFileSync(path.join(outDir, 'index.html'), 'utf8');
        const encoded = Buffer.from(helper.canonical(record)).toString('base64');
        if (!index.includes('name="elena-build" content="' + encoded + '"') || !entries.length)
          throw new Error('Finished HTML has no matching build identity');
        for (const entry of entries) {
          if (!fs.readFileSync(path.join(outDir, entry), 'utf8').startsWith('/*!' + helper.wrapped(record) + '*/'))
            throw new Error('Finished entry JavaScript has no matching build identity');
        }
        // Forks can retain the public identity without access to the owner's private ledger.
        // Author release wrappers explicitly require that ledger, including if its config is missing.
        const required = process.env.ELENA_PROVENANCE_REQUIRED === '1' || fs.existsSync(path.join(os.homedir(), '.codex/private/elena-provenance/current.json'));
        if (!required) return;
        const python = process.env.ELENA_BUILD_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
        const result = spawnSync(python, [path.join(root, 'tools/verify_build_artifacts.py'), '--kind', 'web', '--artifact', outDir], {stdio:'inherit'});
        if (result.error || result.status !== 0) throw new Error('Finished web artifact verification failed');
      },
    },
  };
}
