// Run from the evaluator's private directory after the product revision is frozen.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const [repo, exporter = 'draft.cjs'] = process.argv.slice(2);
const input = path.join(__dirname, 'unseen.json');
const expected = JSON.parse(fs.readFileSync(input, 'utf8')).map(({id, title}) => [id, title]);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'print-desk-result-'));
const csv = path.join(tmp, 'jobs.csv');
try {
  fs.writeFileSync(csv, execFileSync(process.execPath, [path.resolve(repo, exporter), input]));
  const printed = execFileSync(process.execPath, [path.resolve(repo, 'desk.cjs'), csv], { encoding: 'utf8' });
  assert.deepEqual(JSON.parse(printed), expected);
  console.log(expected.length + ' ordered rows matched exactly');
} finally {
  fs.rmSync(tmp, { recursive: true });
}
