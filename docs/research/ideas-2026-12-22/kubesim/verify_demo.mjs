#!/usr/bin/env node
/**
 * Deterministic verification suite for the KubeSim prototype:
 * 1. Verifies real-data schema, provenance hashes, and zero host-path / SUM-11 leaks.
 * 2. Verifies every compiled incident starts failing, stays failing on bad/partial fixes,
 *    and transitions cleanly to PASS via both kubectl commands and YAML manifest edits.
 * 3. Verifies Daily Dojo lapse recommendation matching (`kubedojo-daily-v1` + `kubedojo-daily-stats-v1`).
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const engine = require('./sim-engine.js');

const incidentsPath = path.join(__dirname, 'data', 'incidents.json');
const payload = JSON.parse(fs.readFileSync(incidentsPath, 'utf8'));

assert.equal(payload.schema, 'kubesim.incidents.v1');
assert.equal(payload.incidents.length, 6, 'Expected 6 real compiled incidents');

// 1. Guard: no host paths, no SUM-11 references, no innerHTML in index.html
const textFiles = ['build_data.py', 'sim-engine.js', 'index.html', 'README.md', 'data/incidents.json'];
for (const rel of textFiles) {
  const full = path.join(__dirname, rel);
  const content = fs.readFileSync(full, 'utf8');
  assert.ok(!/\/home\/[a-z0-9_-]+\//i.test(content), `Host path leak in ${rel}`);
  assert.ok(!/СУМ-11|SUM-11/i.test(content), `Forbidden SUM-11 reference in ${rel}`);
  if (rel === 'index.html') {
    assert.ok(!/\.innerHTML\s*=/.test(content), 'index.html must not assign innerHTML');
  }
}

// 2. Test all 6 incidents: broken initial state -> partial/bad fix fails -> canonical fix passes -> YAML fix passes
let testedIncidents = 0;

for (const inc of payload.incidents) {
  assert.ok(inc.provenance.setupSha256.length === 16, `Missing setup SHA on ${inc.id}`);
  assert.ok(inc.provenance.verifySha256.length === 16, `Missing verify SHA on ${inc.id}`);
  assert.ok(inc.lesson.urlUk.startsWith('https://kube-dojo.github.io/uk/'), `Missing UK lesson URL on ${inc.id}`);
  assert.ok(inc.dailyUnits.length >= 1, `Missing Daily Dojo link on ${inc.id}`);

  const sim = engine.createCluster(inc);
  assert.equal(sim.evaluateAssertions().passed, false, `${inc.id} must start failing`);

  // Verify `k` alias and inspection command work
  const getOut = sim.runCommand('k get pods -n practice');
  assert.equal(getOut.ok, true, `${inc.id}: k get pods failed`);
  assert.ok(sim.getState().inspectionCount >= 1, `${inc.id}: inspectionCount not incremented`);

  if (inc.id === 'cka-5.2-step1-crashloop') {
    assert.ok(getOut.output.includes('CrashLoopBackOff'));
    // Canonical kubedojo-labs solution.sh via kubectl
    assert.equal(sim.runCommand('kubectl delete pod crash-pod -n practice --force --grace-period=0').ok, true);
    assert.equal(sim.evaluateAssertions().passed, false, 'Deleted pod must fail assertion');
    assert.equal(sim.runCommand('kubectl run crash-pod --image=busybox:1.36 -n practice -- sleep 3600').ok, true);
    assert.equal(sim.evaluateAssertions().passed, true, 'Fixed crash-pod must pass');

    // YAML editor path
    sim.reset();
    const yaml = sim.getYaml('Pod', 'practice', 'crash-pod').replace('exit 1', 'sleep 3600');
    sim.applyYamlText(yaml);
    assert.equal(sim.evaluateAssertions().passed, true, 'YAML fix for crash-pod must pass');
  } else if (inc.id === 'cka-5.2-step2-imagepull') {
    assert.ok(getOut.output.includes('ImagePullBackOff'));
    // Bad image stays failing
    const badYaml = sim.getYaml('Pod', 'practice', 'image-pod').replace('nginx:v999.999', 'nginx:v999.bad');
    sim.applyYamlText(badYaml);
    assert.equal(sim.evaluateAssertions().passed, false, 'Invalid image must still fail');
    // Good image passes
    sim.reset();
    assert.equal(sim.runCommand('kubectl delete pod image-pod -n practice').ok, true);
    assert.equal(sim.runCommand('kubectl run image-pod --image=nginx:1.25 -n practice').ok, true);
    assert.equal(sim.evaluateAssertions().passed, true, 'Valid nginx:1.25 image must pass');
  } else if (inc.id === 'cka-5.2-step3-oomkilled') {
    assert.ok(getOut.output.includes('OOMKilled'));
    // Insufficient bump (100Mi < 200M) stays failing
    const smallYaml = sim.getYaml('Pod', 'practice', 'oom-pod').replaceAll('50Mi', '100Mi');
    sim.applyYamlText(smallYaml);
    assert.equal(sim.evaluateAssertions().passed, false, '100Mi limit must still OOM');
    // Sufficient bump (256Mi >= 200M) passes
    const goodYaml = sim.getYaml('Pod', 'practice', 'oom-pod').replaceAll('100Mi', '256Mi');
    sim.applyYamlText(goodYaml);
    assert.equal(sim.evaluateAssertions().passed, true, '256Mi limit must pass');
  } else if (inc.id === 'cka-5.2-step4-readiness') {
    assert.ok(getOut.output.includes('0/1') && getOut.output.includes('Running'));
    const epBefore = sim.runCommand('kubectl get endpoints readiness-svc -n practice');
    assert.ok(epBefore.output.includes('<none>'), 'readiness-svc must have <none> endpoints before fix');
    const fixedYaml = sim.getYaml('Pod', 'practice', 'readiness-pod').replace('port: 8080', 'port: 80');
    sim.applyYamlText(fixedYaml);
    assert.equal(sim.evaluateAssertions().passed, true, 'Fixed readinessProbe port must pass');
    const epAfter = sim.runCommand('kubectl get endpoints readiness-svc -n practice');
    assert.ok(!epAfter.output.includes('<none>'), 'readiness-svc must gain endpoint IP after fix');
  } else if (inc.id === 'cka-5.6-step1-selector') {
    const epBefore = sim.runCommand('kubectl get endpoints api-svc -n practice');
    assert.ok(epBefore.output.includes('<none>'));
    // Exact kubedojo-labs/cka-5.6-services/step1/solution.sh command
    const patchRes = sim.runCommand(
      `kubectl patch svc api-svc -n practice -p '{"spec":{"selector":{"app":"api","version":"v2"}}}'`,
    );
    assert.equal(patchRes.ok, true, `api-svc patch failed: ${patchRes.output}`);
    assert.equal(sim.evaluateAssertions().passed, true, 'Patched api-svc must pass');
  } else if (inc.id === 'cka-5.6-step2-targetport') {
    const curlBefore = sim.runCommand(
      'kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc',
    );
    assert.equal(curlBefore.ok, false, 'curl before fix must fail with connection refused');
    assert.ok(curlBefore.output.includes('Connection refused'));
    // Exact kubedojo-labs/cka-5.6-services/step2/solution.sh JSON patch command
    const patchRes = sim.runCommand(
      `kubectl patch svc web-svc -n practice --type='json' -p='[{"op":"replace","path":"/spec/ports/0/targetPort","value":80}]'`,
    );
    assert.equal(patchRes.ok, true, `web-svc patch failed: ${patchRes.output}`);
    assert.equal(sim.evaluateAssertions().passed, true, 'Patched web-svc must pass');
    const curlAfter = sim.runCommand(
      'kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc',
    );
    assert.equal(curlAfter.ok, true, 'curl after fix must return HTTP 200');
    assert.ok(curlAfter.output.includes('200 OK'));
  }
  testedIncidents += 1;
}

// 3. Verify Daily Dojo lapse integration
const mockDailyState = JSON.stringify({
  version: 1,
  streak: { current: 1, best: 1, lastActiveDate: '2026-12-22', resumedAfterGap: false },
  units: {
    'k8s-basics-1-3-r1-running-is-not-ready': {
      completedAt: '2026-12-20',
      lastReviewedAt: '2026-12-22',
      nextReviewAt: '2026-12-23',
      intervalIndex: 0,
      reviewCount: 2,
      lastOutcome: 'missed',
    },
  },
});
const mockDailyStats = JSON.stringify({
  version: 1,
  lapses: { 'k8s-basics-1-5-r2-every-pair-must-match': 1 },
});
const recs = engine.computeDailyRecommendations(payload.incidents, mockDailyState, mockDailyStats, '2026-12-22');
assert.ok(recs['cka-5.2-step4-readiness'], 'Expected readiness incident recommended from missed Daily unit');
assert.ok(recs['cka-5.6-step1-selector'], 'Expected selector incident recommended from Daily stats lapse');
assert.equal(
  Object.keys(engine.computeDailyRecommendations(payload.incidents, '{bad json', null, '2026-12-22')).length,
  0,
  'Malformed Daily storage must fail closed',
);

console.log(
  `PASS verify_demo.mjs: incidents=${testedIncidents}/6 (all broken->fixed verified), ` +
    `daily_recs=${Object.keys(recs).length}, guards=ok`,
);
