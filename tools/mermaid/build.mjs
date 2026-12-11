import {build} from 'esbuild';
import {readFile, writeFile, readdir, mkdir, copyFile} from 'node:fs/promises';
import {dirname, resolve, join} from 'node:path';
import {fileURLToPath} from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const destination = process.argv[2] || resolve(here, '../../mdviewer/assets/mermaid');
process.chdir(here);
await mkdir(destination, {recursive: true});
const result = await build({absWorkingDir: here, entryPoints: ['entry.js'], bundle: true, format: 'iife',
  target: 'chrome87', minify: true, legalComments: 'eof', metafile: true,
  outfile: join(destination, 'mermaid.min.js')});
const packages = new Map();
for (const input of Object.keys(result.metafile.inputs)) {
  let directory = dirname(resolve(here, input));
  while (directory !== dirname(directory)) {
    try {
      const metadata = JSON.parse(await readFile(join(directory, 'package.json'), 'utf8'));
      if (metadata.name && !packages.has(metadata.name)) packages.set(metadata.name, {directory, metadata});
      break;
    } catch { directory = dirname(directory); }
  }
}
const notices = [];
for (const [name, {directory, metadata}] of [...packages].sort(([a],[b]) => a.localeCompare(b))) {
  notices.push(`${name} ${metadata.version || ''}\nLicense: ${JSON.stringify(metadata.license || '')}\n`);
  for (const file of await readdir(directory, {withFileTypes: true})) {
    if (file.isFile() && /^(license|licence|copying|notice|third_party_notices)/i.test(file.name)) {
      notices.push(`${file.name}\n${await readFile(join(directory, file.name), 'utf8')}\n`);
    }
  }
}
await writeFile(join(destination, 'THIRD_PARTY_LICENSES.txt'), notices.join('\n--------------------\n\n'));
const mermaid = JSON.parse(await readFile('node_modules/mermaid/package.json', 'utf8'));
await copyFile('node_modules/mermaid/LICENSE', join(destination, 'LICENSE'));
await copyFile('node_modules/mermaid/THIRD_PARTY_NOTICES', join(destination, 'THIRD_PARTY_NOTICES'));
await writeFile(join(destination, 'VERSION'), `${mermaid.version}\nhttps://github.com/mermaid-js/mermaid\nBuilt for Chromium 87 with esbuild and core-js; see tools/mermaid.\n`);
console.log(`Built Mermaid ${mermaid.version}; preserved notices for ${packages.size} bundled packages.`);
