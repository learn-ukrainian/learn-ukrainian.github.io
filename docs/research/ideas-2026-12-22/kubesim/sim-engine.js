/**
 * KubeSim deterministic browser/Node Kubernetes incident simulator engine.
 * Zero external dependencies; works offline in the browser and in Node tests.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.KubeSimEngine = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  /** Parse Kubernetes memory quantity (e.g. "50Mi", "256Mi", "1Gi", "200M") into MiB. */
  function parseMemoryMi(raw) {
    if (raw === undefined || raw === null) return null;
    const str = String(raw).trim();
    const m = /^(\d+(?:\.\d+)?)\s*(Ki|Mi|Gi|Ti|K|M|G|T)?$/i.exec(str);
    if (!m) return null;
    const value = Number(m[1]);
    const unit = (m[2] || '').toLowerCase();
    if (unit === 'ki') return value / 1024;
    if (unit === 'mi') return value;
    if (unit === 'gi') return value * 1024;
    if (unit === 'ti') return value * 1024 * 1024;
    if (unit === 'k') return value / 1024;
    if (unit === 'm') return value;
    if (unit === 'g') return value * 1024;
    if (unit === 't') return value * 1024 * 1024;
    return value / (1024 * 1024);
  }

  /** Minimal, strict YAML serializer for Pod and Service manifests. */
  function toYaml(value, indent) {
    const pad = ' '.repeat(indent || 0);
    if (value === null || value === undefined) return 'null';
    if (typeof value === 'boolean' || typeof value === 'number') return String(value);
    if (typeof value === 'string') {
      if (
        value === '' ||
        /[:#\n\r\t\[\]{},&*!|>'"%@`]/.test(value) ||
        /^\s|\s$/.test(value) ||
        /^(true|false|null|yes|no|\d+(\.\d+)?)$/i.test(value)
      ) {
        return JSON.stringify(value);
      }
      return value;
    }
    if (Array.isArray(value)) {
      if (value.length === 0) return '[]';
      const allPrimitive = value.every((v) => v === null || typeof v !== 'object');
      if (allPrimitive && value.length <= 6 && JSON.stringify(value).length < 72) {
        return '[' + value.map((v) => toYaml(v, 0)).join(', ') + ']';
      }
      return value
        .map((item) => {
          if (item !== null && typeof item === 'object' && !Array.isArray(item)) {
            const entries = Object.entries(item);
            if (entries.length === 0) return `${pad}- {}`;
            const [firstKey, firstVal] = entries[0];
            const firstRendered = formatEntry(firstKey, firstVal, (indent || 0) + 2);
            const rest = entries
              .slice(1)
              .map(([k, v]) => ' '.repeat((indent || 0) + 2) + formatEntry(k, v, (indent || 0) + 2));
            return `${pad}- ${firstRendered}` + (rest.length ? '\n' + rest.join('\n') : '');
          }
          return `${pad}- ${toYaml(item, (indent || 0) + 2)}`;
        })
        .join('\n');
    }
    const entries = Object.entries(value);
    if (entries.length === 0) return '{}';
    return entries.map(([k, v]) => `${pad}${formatEntry(k, v, indent || 0)}`).join('\n');
  }

  function formatEntry(key, val, indent) {
    if (val !== null && typeof val === 'object') {
      if (Array.isArray(val) && val.length === 0) return `${key}: []`;
      if (!Array.isArray(val) && Object.keys(val).length === 0) return `${key}: {}`;
      const isInlineArray =
        Array.isArray(val) &&
        val.every((v) => v === null || typeof v !== 'object') &&
        val.length <= 6 &&
        JSON.stringify(val).length < 72;
      if (isInlineArray) return `${key}: ${toYaml(val, 0)}`;
      return `${key}:\n${toYaml(val, indent + 2)}`;
    }
    return `${key}: ${toYaml(val, 0)}`;
  }

  function parseScalar(raw) {
    const s = raw.trim();
    if (s === '' || s === 'null' || s === '~') return null;
    if (s === 'true') return true;
    if (s === 'false') return false;
    if (/^-?\d+$/.test(s)) return parseInt(s, 10);
    if (/^-?\d+\.\d+$/.test(s)) return parseFloat(s);
    if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) {
      if (s.startsWith('"')) {
        try {
          return JSON.parse(s);
        } catch {
          return s.slice(1, -1);
        }
      }
      return s.slice(1, -1).replace(/''/g, "'");
    }
    if (s.startsWith('[') && s.endsWith(']')) {
      const inner = s.slice(1, -1).trim();
      if (!inner) return [];
      const items = [];
      let cur = '';
      let quote = null;
      for (let i = 0; i < inner.length; i += 1) {
        const ch = inner[i];
        if (quote) {
          cur += ch;
          if (ch === quote && inner[i - 1] !== '\\') quote = null;
        } else if (ch === '"' || ch === "'") {
          quote = ch;
          cur += ch;
        } else if (ch === ',') {
          items.push(parseScalar(cur));
          cur = '';
        } else {
          cur += ch;
        }
      }
      if (cur.trim() !== '') items.push(parseScalar(cur));
      return items;
    }
    if (s === '{}') return {};
    if (s === '[]') return [];
    return s;
  }

  /** Strip inline comments outside quotes. */
  function stripComment(line) {
    let quote = null;
    for (let i = 0; i < line.length; i += 1) {
      const ch = line[i];
      if (quote) {
        if (ch === quote && line[i - 1] !== '\\') quote = null;
      } else if (ch === '"' || ch === "'") {
        quote = ch;
      } else if (ch === '#' && (i === 0 || /\s/.test(line[i - 1]))) {
        return line.slice(0, i);
      }
    }
    return line;
  }

  /** Parse a single Kubernetes YAML document (mapping/sequence/scalars). */
  function parseYamlDocument(text) {
    const rawLines = text.split(/\r?\n/);
    const lines = [];
    for (let idx = 0; idx < rawLines.length; idx += 1) {
      const cleaned = stripComment(rawLines[idx]).replace(/\s+$/, '');
      if (!cleaned.trim() || cleaned.trim() === '---') continue;
      const indent = cleaned.length - cleaned.trimStart().length;
      lines.push({ indent, text: cleaned.trimStart(), lineNo: idx + 1 });
    }
    if (lines.length === 0) {
      throw new Error('YAML is empty.');
    }

    let pos = 0;

    function parseBlock(minIndent) {
      if (pos >= lines.length) return null;
      if (lines[pos].text.startsWith('- ') || lines[pos].text === '-') {
        return parseSequence(lines[pos].indent);
      }
      return parseMapping(minIndent);
    }

    function parseSequence(seqIndent) {
      const arr = [];
      while (pos < lines.length && lines[pos].indent === seqIndent) {
        const cur = lines[pos];
        if (!(cur.text.startsWith('- ') || cur.text === '-')) break;
        const rest = cur.text === '-' ? '' : cur.text.slice(2).trim();
        pos += 1;
        if (!rest) {
          if (pos < lines.length && lines[pos].indent > seqIndent) {
            arr.push(parseBlock(lines[pos].indent));
          } else {
            arr.push(null);
          }
          continue;
        }
        const colonIdx = findMappingColon(rest);
        if (colonIdx !== -1) {
          const obj = {};
          const key = rest.slice(0, colonIdx).trim();
          const valPart = rest.slice(colonIdx + 1).trim();
          const itemIndent = seqIndent + 2;
          if (valPart === '') {
            if (pos < lines.length && lines[pos].indent > itemIndent) {
              obj[key] = parseBlock(lines[pos].indent);
            } else if (
              pos < lines.length &&
              lines[pos].indent === itemIndent &&
              (lines[pos].text.startsWith('- ') || lines[pos].text === '-')
            ) {
              obj[key] = parseSequence(itemIndent);
            } else {
              obj[key] = null;
            }
          } else {
            obj[key] = parseScalar(valPart);
          }
          while (pos < lines.length && lines[pos].indent >= itemIndent) {
            if (lines[pos].indent > itemIndent) {
              throw new Error(`Unexpected indentation on line ${lines[pos].lineNo}`);
            }
            const cIdx = findMappingColon(lines[pos].text);
            if (cIdx === -1) break;
            const k = lines[pos].text.slice(0, cIdx).trim();
            const v = lines[pos].text.slice(cIdx + 1).trim();
            pos += 1;
            if (v === '') {
              if (pos < lines.length && lines[pos].indent > itemIndent) {
                obj[k] = parseBlock(lines[pos].indent);
              } else if (
                pos < lines.length &&
                lines[pos].indent === itemIndent &&
                (lines[pos].text.startsWith('- ') || lines[pos].text === '-')
              ) {
                obj[k] = parseSequence(itemIndent);
              } else {
                obj[k] = null;
              }
            } else {
              obj[k] = parseScalar(v);
            }
          }
          arr.push(obj);
        } else {
          arr.push(parseScalar(rest));
        }
      }
      return arr;
    }

    function parseMapping(mapIndent) {
      const obj = {};
      while (pos < lines.length && lines[pos].indent === mapIndent) {
        const cur = lines[pos];
        if (cur.text.startsWith('- ') || cur.text === '-') break;
        const colonIdx = findMappingColon(cur.text);
        if (colonIdx === -1) {
          throw new Error(`Invalid YAML mapping on line ${cur.lineNo}: ${cur.text}`);
        }
        const key = cur.text.slice(0, colonIdx).trim();
        const valPart = cur.text.slice(colonIdx + 1).trim();
        pos += 1;
        if (valPart === '') {
          if (pos < lines.length && lines[pos].indent > mapIndent) {
            obj[key] = parseBlock(lines[pos].indent);
          } else if (
            pos < lines.length &&
            lines[pos].indent === mapIndent &&
            (lines[pos].text.startsWith('- ') || lines[pos].text === '-')
          ) {
            obj[key] = parseSequence(mapIndent);
          } else {
            obj[key] = null;
          }
        } else {
          obj[key] = parseScalar(valPart);
        }
      }
      return obj;
    }

    const result = parseBlock(lines[0].indent);
    if (!result || typeof result !== 'object' || Array.isArray(result)) {
      throw new Error('Kubernetes manifest must be a YAML mapping.');
    }
    return result;
  }

  function findMappingColon(str) {
    let quote = null;
    for (let i = 0; i < str.length; i += 1) {
      const ch = str[i];
      if (quote) {
        if (ch === quote && str[i - 1] !== '\\') quote = null;
      } else if (ch === '"' || ch === "'") {
        quote = ch;
      } else if (ch === ':' && (i === str.length - 1 || str[i + 1] === ' ')) {
        return i;
      }
    }
    return -1;
  }

  /** Split shell-like command line supporting single and double quotes. */
  function splitShellTokens(input) {
    const tokens = [];
    let cur = '';
    let quote = null;
    let escaped = false;
    for (let i = 0; i < input.length; i += 1) {
      const ch = input[i];
      if (escaped) {
        cur += ch;
        escaped = false;
      } else if (quote === "'") {
        if (ch === "'") quote = null;
        else cur += ch;
      } else if (quote === '"') {
        if (ch === '\\') escaped = true;
        else if (ch === '"') quote = null;
        else cur += ch;
      } else if (ch === '\\') {
        escaped = true;
      } else if (ch === "'" || ch === '"') {
        quote = ch;
      } else if (/\s/.test(ch)) {
        if (cur.length > 0) {
          tokens.push(cur);
          cur = '';
        }
      } else {
        cur += ch;
      }
    }
    if (cur.length > 0) tokens.push(cur);
    return tokens;
  }

  function deepMerge(target, patch) {
    if (patch === null || typeof patch !== 'object' || Array.isArray(patch)) {
      return deepClone(patch);
    }
    const out = target && typeof target === 'object' && !Array.isArray(target) ? deepClone(target) : {};
    for (const [k, v] of Object.entries(patch)) {
      if (v === null) {
        delete out[k];
      } else if (typeof v === 'object' && !Array.isArray(v)) {
        out[k] = deepMerge(out[k], v);
      } else {
        out[k] = deepClone(v);
      }
    }
    return out;
  }

  function applyJsonPatch(obj, ops) {
    const root = deepClone(obj);
    if (!Array.isArray(ops)) throw new Error('JSON patch must be an array of operations.');
    for (const op of ops) {
      if (!op || typeof op.path !== 'string' || !op.path.startsWith('/')) {
        throw new Error('Invalid JSON patch operation path.');
      }
      const segments = op.path
        .slice(1)
        .split('/')
        .map((s) => s.replace(/~1/g, '/').replace(/~0/g, '~'));
      let cur = root;
      for (let i = 0; i < segments.length - 1; i += 1) {
        const seg = Array.isArray(cur) ? Number(segments[i]) : segments[i];
        if (cur[seg] === undefined) {
          throw new Error(`Patch path not found: ${op.path}`);
        }
        cur = cur[seg];
      }
      const last = Array.isArray(cur) ? Number(segments[segments.length - 1]) : segments[segments.length - 1];
      if (op.op === 'replace' || op.op === 'add') {
        cur[last] = deepClone(op.value);
      } else if (op.op === 'remove') {
        if (Array.isArray(cur)) cur.splice(last, 1);
        else delete cur[last];
      } else {
        throw new Error(`Unsupported JSON patch op: ${op.op}`);
      }
    }
    return root;
  }

  /** Simple JSONPath evaluator covering kubedojo-labs verify.sh expressions. */
  function evalJsonPath(obj, expr) {
    const clean = expr.replace(/^['"]|['"]$/g, '').trim();
    if (!clean.startsWith('{') || !clean.endsWith('}')) return '';
    const path = clean.slice(1, -1).trim();
    if (path === '.status.conditions[?(@.type=="Ready")].status') {
      const conds = obj?.status?.conditions || [];
      const found = conds.find((c) => c.type === 'Ready');
      return found ? String(found.status) : '';
    }
    const tokens = path
      .replace(/^\./, '')
      .split('.')
      .filter(Boolean);
    let cur = obj;
    for (const tok of tokens) {
      if (cur === null || cur === undefined) return '';
      const arrMatch = /^([a-zA-Z0-9_-]+)\[(\d+)\]$/.exec(tok);
      if (arrMatch) {
        cur = cur[arrMatch[1]];
        if (!Array.isArray(cur)) return '';
        cur = cur[Number(arrMatch[2])];
      } else {
        cur = cur[tok];
      }
    }
    if (cur === null || cur === undefined) return '';
    if (typeof cur === 'object') return JSON.stringify(cur);
    return String(cur);
  }

  function createCluster(incident) {
    const state = {
      incident: deepClone(incident),
      objects: deepClone(incident.initialObjects),
      runtime: {},
      endpoints: {},
      events: [],
      history: [],
      inspectionCount: 0,
      commandCount: 0,
      mutationCount: 0,
    };

    function objectKey(kind, ns, name) {
      return `${kind}:${ns || 'default'}:${name}`;
    }

    function reconcile() {
      state.runtime = {};
      state.endpoints = {};
      state.events = [];
      let ipOctet = 11;

      const pods = state.objects.filter((o) => o.kind === 'Pod');
      const services = state.objects.filter((o) => o.kind === 'Service');

      for (const pod of pods) {
        const ns = pod.metadata?.namespace || 'default';
        const name = pod.metadata?.name || 'unnamed';
        const container = (pod.spec?.containers || [])[0] || {};
        const hints = (state.incident.runtimeHints || {})[name] || {};
        const ip = `10.244.0.${ipOctet}`;
        ipOctet += 1;

        const cmdStr = []
          .concat(container.command || [])
          .concat(container.args || [])
          .join(' ');
        const image = String(container.image || '');
        const validImages = hints.valid_images || null;
        const isBadImage =
          image.includes('v999') ||
          image.includes('nonexistent') ||
          image.includes('invalid') ||
          (validImages && !validImages.includes(image));

        const limitMemMi = parseMemoryMi(container.resources?.limits?.memory);
        let requiredMemMi = hints.required_memory_mi || null;
        if (!requiredMemMi) {
          const vmMatch = /--vm-bytes\s+(\d+[A-Za-z]*)/.exec(cmdStr);
          if (vmMatch) requiredMemMi = parseMemoryMi(vmMatch[1]);
        }
        const isOom = requiredMemMi !== null && limitMemMi !== null && limitMemMi < requiredMemMi;

        const isCrashCommand = /\bexit\s+[1-9]\d*\b/.test(cmdStr) || cmdStr.trim() === 'false';

        const containerPort =
          container.ports && container.ports[0] && Number(container.ports[0].containerPort)
            ? Number(container.ports[0].containerPort)
            : hints.listening_port || 80;
        const listeningPort = hints.listening_port || containerPort;
        const probePort = container.readinessProbe?.httpGet?.port
          ? Number(container.readinessProbe.httpGet.port)
          : null;
        const isReadinessFail = probePort !== null && probePort !== listeningPort;

        let phase = 'Running';
        let statusText = 'Running';
        let ready = true;
        let restarts = 0;
        let lastState = null;
        let currentState = { state: 'Running', startedAt: '2026-12-22T14:55:00Z' };
        let logs = hints.simulated_logs || `${container.name || 'app'}: ready and serving\n`;
        const podEvents = [
          { type: 'Normal', reason: 'Scheduled', object: `pod/${name}`, ns, message: `Successfully assigned ${ns}/${name} to controlplane` },
        ];

        if (isBadImage) {
          phase = 'Pending';
          statusText = 'ImagePullBackOff';
          ready = false;
          currentState = { state: 'Waiting', reason: 'ImagePullBackOff' };
          logs = '';
          podEvents.push(
            { type: 'Normal', reason: 'Pulling', object: `pod/${name}`, ns, message: `Pulling image "${image}"` },
            {
              type: 'Warning',
              reason: 'Failed',
              object: `pod/${name}`,
              ns,
              message: `Failed to pull image "${image}": rpc error: code = NotFound desc = failed to pull and unpack image "docker.io/library/${image}": not found`,
            },
            { type: 'Warning', reason: 'BackOff', object: `pod/${name}`, ns, message: `Back-off pulling image "${image}"` },
          );
        } else if (isOom) {
          phase = 'Pending';
          statusText = 'OOMKilled';
          ready = false;
          restarts = 3;
          currentState = { state: 'Waiting', reason: 'CrashLoopBackOff' };
          lastState = { state: 'Terminated', reason: 'OOMKilled', exitCode: 137 };
          podEvents.push(
            { type: 'Normal', reason: 'Pulled', object: `pod/${name}`, ns, message: `Container image "${image}" already present on machine` },
            { type: 'Normal', reason: 'Started', object: `pod/${name}`, ns, message: `Started container ${container.name || 'stress'}` },
            {
              type: 'Warning',
              reason: 'BackOff',
              object: `pod/${name}`,
              ns,
              message: `Back-off restarting failed container ${container.name || 'stress'} in pod ${name}_${ns} (OOMKilled: limit ${container.resources?.limits?.memory} < required ${requiredMemMi}Mi)`,
            },
          );
        } else if (isCrashCommand) {
          phase = 'Pending';
          statusText = 'CrashLoopBackOff';
          ready = false;
          restarts = 4;
          currentState = { state: 'Waiting', reason: 'CrashLoopBackOff' };
          lastState = { state: 'Terminated', reason: 'Error', exitCode: 1 };
          podEvents.push(
            { type: 'Normal', reason: 'Pulled', object: `pod/${name}`, ns, message: `Container image "${image}" already present on machine` },
            { type: 'Normal', reason: 'Started', object: `pod/${name}`, ns, message: `Started container ${container.name || 'app'}` },
            {
              type: 'Warning',
              reason: 'BackOff',
              object: `pod/${name}`,
              ns,
              message: `Back-off restarting failed container ${container.name || 'app'} in pod ${name}_${ns}`,
            },
          );
        } else if (isReadinessFail) {
          phase = 'Running';
          statusText = 'Running';
          ready = false;
          restarts = 0;
          podEvents.push(
            { type: 'Normal', reason: 'Pulled', object: `pod/${name}`, ns, message: `Container image "${image}" already present on machine` },
            { type: 'Normal', reason: 'Started', object: `pod/${name}`, ns, message: `Started container ${container.name || 'nginx'}` },
            {
              type: 'Warning',
              reason: 'Unhealthy',
              object: `pod/${name}`,
              ns,
              message: `Readiness probe failed: Get "http://${ip}:${probePort}${container.readinessProbe.httpGet.path || '/'}": dial tcp ${ip}:${probePort}: connect: connection refused`,
            },
          );
        } else {
          phase = 'Running';
          statusText = 'Running';
          ready = true;
          restarts = 0;
          if (state.mutationCount > 0) {
            logs = `${container.name || 'app'}: running normally (${image})\n`;
          }
          podEvents.push(
            { type: 'Normal', reason: 'Pulled', object: `pod/${name}`, ns, message: `Container image "${image}" already present on machine` },
            { type: 'Normal', reason: 'Started', object: `pod/${name}`, ns, message: `Started container ${container.name || 'app'}` },
          );
        }

        const podRuntime = {
          phase,
          statusText,
          ready,
          readyRatio: ready ? '1/1' : '0/1',
          restarts,
          podIP: phase === 'Pending' && isBadImage ? '<none>' : ip,
          nodeName: 'controlplane',
          listeningPort,
          currentState,
          lastState,
          logs,
          conditions: [
            { type: 'Initialized', status: 'True' },
            { type: 'Ready', status: ready ? 'True' : 'False' },
            { type: 'ContainersReady', status: ready ? 'True' : 'False' },
            { type: 'PodScheduled', status: 'True' },
          ],
          events: podEvents,
        };
        pod.status = {
          phase,
          podIP: podRuntime.podIP,
          conditions: podRuntime.conditions,
        };
        state.runtime[objectKey('Pod', ns, name)] = podRuntime;
        state.events.push(...podEvents);
      }

      let svcOctet = 40;
      for (const svc of services) {
        const ns = svc.metadata?.namespace || 'default';
        const name = svc.metadata?.name || 'unnamed';
        const selector = svc.spec?.selector || {};
        const portSpec = (svc.spec?.ports || [])[0] || { port: 80, targetPort: 80 };
        const targetPort = Number(portSpec.targetPort || portSpec.port || 80);
        const clusterIP = `10.96.0.${svcOctet}`;
        svcOctet += 1;

        const selectorEntries = Object.entries(selector);
        const matchedPods = pods.filter((pod) => {
          if ((pod.metadata?.namespace || 'default') !== ns) return false;
          const rt = state.runtime[objectKey('Pod', ns, pod.metadata?.name)];
          if (!rt || !rt.ready) return false;
          const labels = pod.metadata?.labels || {};
          if (selectorEntries.length === 0) return false;
          return selectorEntries.every(([k, v]) => String(labels[k]) === String(v));
        });

        const addresses = matchedPods.map((pod) => {
          const rt = state.runtime[objectKey('Pod', ns, pod.metadata.name)];
          return {
            ip: rt.podIP,
            podName: pod.metadata.name,
            listeningPort: rt.listeningPort,
          };
        });

        const subsets =
          addresses.length > 0
            ? [
                {
                  addresses: addresses.map((a) => ({ ip: a.ip, targetRef: { kind: 'Pod', name: a.podName } })),
                  ports: [{ port: targetPort, protocol: 'TCP' }],
                },
              ]
            : [];

        const reachable = addresses.some((a) => Number(a.listeningPort) === targetPort);
        const epRecord = {
          kind: 'Endpoints',
          metadata: { name, namespace: ns },
          clusterIP,
          servicePort: Number(portSpec.port || 80),
          targetPort,
          subsets,
          addresses,
          reachable,
        };
        state.endpoints[objectKey('Service', ns, name)] = epRecord;
      }
    }

    function evaluateAssertions() {
      const results = (state.incident.assertions || []).map((a) => {
        if (a.kind === 'Pod') {
          const pod = state.objects.find(
            (o) => o.kind === 'Pod' && (o.metadata?.namespace || 'default') === a.namespace && o.metadata?.name === a.name,
          );
          const rt = state.runtime[objectKey('Pod', a.namespace, a.name)];
          if (!pod || !rt) {
            return { ...a, passed: false, detail: `Pod ${a.name} not found` };
          }
          if (a.check === 'phase_running') {
            const ok = rt.phase === 'Running' && rt.ready;
            return { ...a, passed: ok, detail: `${rt.statusText} (${rt.readyRatio})` };
          }
          if (a.check === 'condition_ready_true') {
            return { ...a, passed: rt.ready === true, detail: `Ready=${rt.ready ? 'True' : 'False'}` };
          }
          if (a.check === 'memory_limit_min_mi') {
            const c = (pod.spec?.containers || [])[0] || {};
            const mem = parseMemoryMi(c.resources?.limits?.memory);
            const ok = mem !== null && mem >= a.min_mi;
            return { ...a, passed: ok, detail: `limits.memory=${c.resources?.limits?.memory || 'none'}` };
          }
        }
        if (a.kind === 'Service') {
          const svc = state.objects.find(
            (o) => o.kind === 'Service' && (o.metadata?.namespace || 'default') === a.namespace && o.metadata?.name === a.name,
          );
          const ep = state.endpoints[objectKey('Service', a.namespace, a.name)];
          if (!svc || !ep) {
            return { ...a, passed: false, detail: `Service ${a.name} not found` };
          }
          if (a.check === 'has_endpoints') {
            const ok = ep.addresses.length > 0;
            return {
              ...a,
              passed: ok,
              detail: ok ? ep.addresses.map((x) => `${x.ip}:${ep.targetPort}`).join(',') : '<none>',
            };
          }
          if (a.check === 'target_port_equals') {
            const ok = ep.targetPort === Number(a.port);
            return { ...a, passed: ok, detail: `targetPort=${ep.targetPort}` };
          }
          if (a.check === 'traffic_reachable') {
            return { ...a, passed: ep.reachable === true, detail: ep.reachable ? 'HTTP 200 OK' : 'Connection refused' };
          }
        }
        return { ...a, passed: false, detail: 'Unsupported assertion' };
      });
      return {
        passed: results.length > 0 && results.every((r) => r.passed),
        results,
      };
    }

    function applyManifest(manifestObj) {
      if (!manifestObj || !manifestObj.kind || !manifestObj.metadata?.name) {
        throw new Error('Manifest requires kind and metadata.name.');
      }
      if (manifestObj.kind !== 'Pod' && manifestObj.kind !== 'Service') {
        throw new Error(`Unsupported kind "${manifestObj.kind}". Supported in v1: Pod, Service.`);
      }
      const ns = manifestObj.metadata.namespace || 'practice';
      manifestObj.metadata.namespace = ns;
      const name = manifestObj.metadata.name;
      const idx = state.objects.findIndex(
        (o) => o.kind === manifestObj.kind && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === name,
      );
      const clean = deepClone(manifestObj);
      delete clean.status;
      if (idx >= 0) {
        state.objects[idx] = clean;
      } else {
        state.objects.push(clean);
      }
      state.mutationCount += 1;
      reconcile();
      return `${manifestObj.kind.toLowerCase()}/${name} configured`;
    }

    function applyYamlText(yamlText) {
      const parsed = parseYamlDocument(yamlText);
      return applyManifest(parsed);
    }

    function formatTable(headers, rows) {
      const widths = headers.map((h, i) => Math.max(h.length, ...rows.map((r) => String(r[i] ?? '').length)));
      const fmtRow = (cols) => cols.map((c, i) => String(c ?? '').padEnd(widths[i] + 3)).join('').trimEnd();
      return [fmtRow(headers), ...rows.map(fmtRow)].join('\n');
    }

    function formatLabels(labels) {
      const entries = Object.entries(labels || {});
      return entries.length ? entries.map(([k, v]) => `${k}=${v}`).join(',') : '<none>';
    }

    function runCommand(rawCmd) {
      const trimmed = String(rawCmd || '').trim();
      if (!trimmed) return { ok: true, output: '', isInspection: false, isMutation: false };
      state.commandCount += 1;
      state.history.push(trimmed);

      const tokens = splitShellTokens(trimmed);
      if (tokens[0] === 'help') {
        return {
          ok: true,
          output:
            'Supported commands (alias k=kubectl):\n' +
            '  kubectl get pods|svc|endpoints|events|all [-n <ns>] [--show-labels] [-o wide|yaml|json|jsonpath=...]\n' +
            '  kubectl describe pod|svc <name> [-n <ns>]\n' +
            '  kubectl logs <pod> [-n <ns>] [--previous]\n' +
            '  kubectl patch svc|pod <name> [-n <ns>] [--type=json] -p \'<json>\'\n' +
            '  kubectl delete pod <name> [-n <ns>]\n' +
            '  kubectl run <name> --image=<image> [-n <ns>] [--labels=k=v] [--port=80] [-- <cmd...>]',
          isInspection: false,
          isMutation: false,
        };
      }

      if (tokens[0] === 'clear') {
        return { ok: true, output: '', clear: true, isInspection: false, isMutation: false };
      }

      if (tokens[0] !== 'kubectl' && tokens[0] !== 'k') {
        return {
          ok: false,
          output: `sh: ${tokens[0]}: not simulated in KubeSim. Use kubectl (or alias k) or type "help".`,
          isInspection: false,
          isMutation: false,
        };
      }

      const verb = tokens[1];
      if (!verb || verb === 'help') {
        return runCommand('help');
      }

      // Extract common flags
      let ns = 'practice';
      let showLabels = false;
      let outputFmt = '';
      let patchStr = '';
      let patchType = 'strategic';
      let imageArg = '';
      let labelsArg = '';
      let portArg = null;
      let previousLogs = false;
      const positional = [];
      let afterDashDash = null;

      for (let i = 2; i < tokens.length; i += 1) {
        const t = tokens[i];
        if (t === '--') {
          afterDashDash = tokens.slice(i + 1);
          break;
        }
        if ((t === '-n' || t === '--namespace') && i + 1 < tokens.length) {
          ns = tokens[++i];
        } else if (t.startsWith('--namespace=')) {
          ns = t.slice('--namespace='.length);
        } else if (t === '--show-labels') {
          showLabels = true;
        } else if ((t === '-o' || t === '--output') && i + 1 < tokens.length) {
          outputFmt = tokens[++i];
        } else if (t.startsWith('-o=')) {
          outputFmt = t.slice(3);
        } else if (t.startsWith('--output=')) {
          outputFmt = t.slice('--output='.length);
        } else if (t === '-p' && i + 1 < tokens.length && verb === 'patch') {
          patchStr = tokens[++i];
        } else if (t === '-p' || t === '--previous') {
          previousLogs = true;
        } else if (t.startsWith('-p=')) {
          patchStr = t.slice(3);
        } else if (t.startsWith('--patch=')) {
          patchStr = t.slice('--patch='.length);
        } else if (t === '--type' && i + 1 < tokens.length) {
          patchType = tokens[++i];
        } else if (t.startsWith('--type=')) {
          patchType = t.slice('--type='.length);
        } else if (t === '--image' && i + 1 < tokens.length) {
          imageArg = tokens[++i];
        } else if (t.startsWith('--image=')) {
          imageArg = t.slice('--image='.length);
        } else if (t.startsWith('--labels=')) {
          labelsArg = t.slice('--labels='.length);
        } else if (t.startsWith('--port=')) {
          portArg = Number(t.slice('--port='.length));
        } else if (
          t === '--force' ||
          t.startsWith('--grace-period') ||
          t === '--rm' ||
          t === '-it' ||
          t === '-i' ||
          t === '-t' ||
          t.startsWith('--restart') ||
          t === '--ignore-not-found'
        ) {
          // accepted no-op flags
        } else if (!t.startsWith('-')) {
          positional.push(t);
        }
      }

      if (verb === 'get') {
        state.inspectionCount += 1;
        const rawRes = (positional[0] || '').toLowerCase();
        const targetName = positional[1] || null;
        if (!rawRes) {
          return { ok: false, output: 'error: you must specify the type of resource to get.', isInspection: true, isMutation: false };
        }
        if (rawRes === 'pod' || rawRes === 'pods' || rawRes === 'po') {
          const pods = state.objects.filter(
            (o) => o.kind === 'Pod' && (o.metadata?.namespace || 'default') === ns && (!targetName || o.metadata?.name === targetName),
          );
          if (targetName && pods.length === 0) {
            return { ok: false, output: `Error from server (NotFound): pods "${targetName}" not found`, isInspection: true, isMutation: false };
          }
          if (outputFmt === 'yaml') {
            return { ok: true, output: pods.map((p) => toYaml(p)).join('\n---\n'), isInspection: true, isMutation: false };
          }
          if (outputFmt === 'json') {
            return { ok: true, output: JSON.stringify(targetName ? pods[0] : { items: pods }, null, 2), isInspection: true, isMutation: false };
          }
          if (outputFmt.startsWith('jsonpath=')) {
            const expr = outputFmt.slice('jsonpath='.length);
            return { ok: true, output: pods.map((p) => evalJsonPath(p, expr)).join('\n'), isInspection: true, isMutation: false };
          }
          if (pods.length === 0) {
            return { ok: true, output: `No resources found in ${ns} namespace.`, isInspection: true, isMutation: false };
          }
          const headers = ['NAME', 'READY', 'STATUS', 'RESTARTS', 'AGE'];
          if (outputFmt === 'wide') headers.push('IP', 'NODE');
          if (showLabels) headers.push('LABELS');
          const rows = pods.map((p) => {
            const rt = state.runtime[objectKey('Pod', ns, p.metadata.name)];
            const row = [p.metadata.name, rt.readyRatio, rt.statusText, String(rt.restarts), '4m'];
            if (outputFmt === 'wide') row.push(rt.podIP, rt.nodeName);
            if (showLabels) row.push(formatLabels(p.metadata.labels));
            return row;
          });
          return { ok: true, output: formatTable(headers, rows), isInspection: true, isMutation: false };
        }

        if (rawRes === 'svc' || rawRes === 'service' || rawRes === 'services') {
          const svcs = state.objects.filter(
            (o) => o.kind === 'Service' && (o.metadata?.namespace || 'default') === ns && (!targetName || o.metadata?.name === targetName),
          );
          if (targetName && svcs.length === 0) {
            return { ok: false, output: `Error from server (NotFound): services "${targetName}" not found`, isInspection: true, isMutation: false };
          }
          if (outputFmt === 'yaml') {
            return { ok: true, output: svcs.map((s) => toYaml(s)).join('\n---\n'), isInspection: true, isMutation: false };
          }
          if (outputFmt === 'json') {
            return { ok: true, output: JSON.stringify(targetName ? svcs[0] : { items: svcs }, null, 2), isInspection: true, isMutation: false };
          }
          if (outputFmt.startsWith('jsonpath=')) {
            const expr = outputFmt.slice('jsonpath='.length);
            return { ok: true, output: svcs.map((s) => evalJsonPath(s, expr)).join('\n'), isInspection: true, isMutation: false };
          }
          if (svcs.length === 0) {
            return { ok: true, output: `No resources found in ${ns} namespace.`, isInspection: true, isMutation: false };
          }
          const headers = ['NAME', 'TYPE', 'CLUSTER-IP', 'PORT(S)', 'AGE'];
          if (showLabels) headers.push('LABELS');
          const rows = svcs.map((s) => {
            const ep = state.endpoints[objectKey('Service', ns, s.metadata.name)];
            const row = [s.metadata.name, s.spec?.type || 'ClusterIP', ep.clusterIP, `${ep.servicePort}/TCP`, '4m'];
            if (showLabels) row.push(formatLabels(s.metadata.labels));
            return row;
          });
          return { ok: true, output: formatTable(headers, rows), isInspection: true, isMutation: false };
        }

        if (rawRes === 'endpoints' || rawRes === 'endpoint' || rawRes === 'ep') {
          const svcs = state.objects.filter(
            (o) => o.kind === 'Service' && (o.metadata?.namespace || 'default') === ns && (!targetName || o.metadata?.name === targetName),
          );
          if (targetName && svcs.length === 0) {
            return { ok: false, output: `Error from server (NotFound): endpoints "${targetName}" not found`, isInspection: true, isMutation: false };
          }
          if (outputFmt.startsWith('jsonpath=')) {
            const expr = outputFmt.slice('jsonpath='.length);
            return {
              ok: true,
              output: svcs.map((s) => evalJsonPath(state.endpoints[objectKey('Service', ns, s.metadata.name)], expr)).join('\n'),
              isInspection: true,
              isMutation: false,
            };
          }
          if (svcs.length === 0) {
            return { ok: true, output: `No resources found in ${ns} namespace.`, isInspection: true, isMutation: false };
          }
          const rows = svcs.map((s) => {
            const ep = state.endpoints[objectKey('Service', ns, s.metadata.name)];
            const epStr = ep.addresses.length ? ep.addresses.map((a) => `${a.ip}:${ep.targetPort}`).join(',') : '<none>';
            return [s.metadata.name, epStr, '4m'];
          });
          return { ok: true, output: formatTable(['NAME', 'ENDPOINTS', 'AGE'], rows), isInspection: true, isMutation: false };
        }

        if (rawRes === 'events' || rawRes === 'event' || rawRes === 'ev') {
          const evs = state.events.filter((e) => e.ns === ns);
          if (evs.length === 0) {
            return { ok: true, output: `No events found in ${ns} namespace.`, isInspection: true, isMutation: false };
          }
          const rows = evs.map((e) => ['2m', e.type, e.reason, e.object, e.message]);
          return { ok: true, output: formatTable(['LAST SEEN', 'TYPE', 'REASON', 'OBJECT', 'MESSAGE'], rows), isInspection: true, isMutation: false };
        }

        if (rawRes === 'all') {
          const pOut = runCommand(`kubectl get pods -n ${ns}`).output;
          const sOut = runCommand(`kubectl get svc -n ${ns}`).output;
          return { ok: true, output: `${pOut}\n\n${sOut}`, isInspection: true, isMutation: false };
        }

        return { ok: false, output: `error: the server doesn't have a resource type "${rawRes}"`, isInspection: true, isMutation: false };
      }

      if (verb === 'describe') {
        state.inspectionCount += 1;
        const rawRes = (positional[0] || '').toLowerCase();
        const targetName = positional[1];
        if (!rawRes || !targetName) {
          return { ok: false, output: 'Usage: kubectl describe pod|svc <name> -n <namespace>', isInspection: true, isMutation: false };
        }
        if (rawRes === 'pod' || rawRes === 'pods' || rawRes === 'po') {
          const pod = state.objects.find((o) => o.kind === 'Pod' && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === targetName);
          if (!pod) return { ok: false, output: `Error from server (NotFound): pods "${targetName}" not found`, isInspection: true, isMutation: false };
          const rt = state.runtime[objectKey('Pod', ns, targetName)];
          const c = (pod.spec?.containers || [])[0] || {};
          const lines = [
            `Name:             ${pod.metadata.name}`,
            `Namespace:        ${ns}`,
            `Node:             ${rt.nodeName}`,
            `Labels:           ${formatLabels(pod.metadata.labels)}`,
            `Status:           ${rt.phase}`,
            `IP:               ${rt.podIP}`,
            `Containers:`,
            `  ${c.name || 'app'}:`,
            `    Image:          ${c.image || ''}`,
            `    Port:           ${c.ports?.[0]?.containerPort ? `${c.ports[0].containerPort}/TCP` : '<none>'}`,
          ];
          if (c.command) lines.push(`    Command:        ${JSON.stringify(c.command)}`);
          if (c.args) lines.push(`    Args:           ${JSON.stringify(c.args)}`);
          lines.push(`    State:          ${rt.currentState.state}${rt.currentState.reason ? ` (${rt.currentState.reason})` : ''}`);
          if (rt.lastState) {
            lines.push(`    Last State:     ${rt.lastState.state}`);
            lines.push(`      Reason:       ${rt.lastState.reason}`);
            lines.push(`      Exit Code:    ${rt.lastState.exitCode}`);
          }
          lines.push(`    Ready:          ${rt.ready}`);
          lines.push(`    Restart Count:  ${rt.restarts}`);
          if (c.resources?.limits) {
            lines.push(`    Limits:         ${Object.entries(c.resources.limits).map(([k, v]) => `${k}=${v}`).join(', ')}`);
          }
          if (c.resources?.requests) {
            lines.push(`    Requests:       ${Object.entries(c.resources.requests).map(([k, v]) => `${k}=${v}`).join(', ')}`);
          }
          if (c.readinessProbe?.httpGet) {
            lines.push(
              `    Readiness:      http-get http://:${c.readinessProbe.httpGet.port}${c.readinessProbe.httpGet.path || '/'} delay=${c.readinessProbe.initialDelaySeconds || 0}s period=${c.readinessProbe.periodSeconds || 10}s`,
            );
          }
          lines.push('Conditions:');
          for (const cond of rt.conditions) lines.push(`  ${cond.type.padEnd(18)} ${cond.status}`);
          lines.push('Events:');
          lines.push('  Type     Reason     Message');
          lines.push('  ----     ------     -------');
          for (const e of rt.events) lines.push(`  ${e.type.padEnd(8)} ${e.reason.padEnd(10)} ${e.message}`);
          return { ok: true, output: lines.join('\n'), isInspection: true, isMutation: false };
        }
        if (rawRes === 'svc' || rawRes === 'service' || rawRes === 'services') {
          const svc = state.objects.find((o) => o.kind === 'Service' && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === targetName);
          if (!svc) return { ok: false, output: `Error from server (NotFound): services "${targetName}" not found`, isInspection: true, isMutation: false };
          const ep = state.endpoints[objectKey('Service', ns, targetName)];
          const epStr = ep.addresses.length ? ep.addresses.map((a) => `${a.ip}:${ep.targetPort}`).join(',') : '<none>';
          const lines = [
            `Name:              ${svc.metadata.name}`,
            `Namespace:         ${ns}`,
            `Selector:          ${formatLabels(svc.spec?.selector)}`,
            `Type:              ${svc.spec?.type || 'ClusterIP'}`,
            `IP:                ${ep.clusterIP}`,
            `Port:              <unset>  ${ep.servicePort}/TCP`,
            `TargetPort:        ${ep.targetPort}/TCP`,
            `Endpoints:         ${epStr}`,
          ];
          return { ok: true, output: lines.join('\n'), isInspection: true, isMutation: false };
        }
        return { ok: false, output: `describe supports pod and svc (got "${rawRes}")`, isInspection: true, isMutation: false };
      }

      if (verb === 'logs') {
        state.inspectionCount += 1;
        const targetName = positional[0];
        if (!targetName) return { ok: false, output: 'Usage: kubectl logs <pod> -n <namespace>', isInspection: true, isMutation: false };
        const pod = state.objects.find((o) => o.kind === 'Pod' && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === targetName);
        if (!pod) return { ok: false, output: `Error from server (NotFound): pods "${targetName}" not found`, isInspection: true, isMutation: false };
        const rt = state.runtime[objectKey('Pod', ns, targetName)];
        if (rt.statusText === 'ImagePullBackOff') {
          return {
            ok: false,
            output: `Error from server (BadRequest): container "${pod.spec.containers[0].name}" in pod "${targetName}" is waiting to start: image can't be pulled`,
            isInspection: true,
            isMutation: false,
          };
        }
        if (previousLogs && rt.restarts === 0) {
          return { ok: false, output: `Error from server (BadRequest): previous terminated container not found`, isInspection: true, isMutation: false };
        }
        return { ok: true, output: rt.logs || '(no log output)', isInspection: true, isMutation: false };
      }

      if (verb === 'delete') {
        const rawRes = (positional[0] || '').toLowerCase();
        const targetName = positional[1];
        const kind = rawRes === 'pod' || rawRes === 'pods' || rawRes === 'po' ? 'Pod' : rawRes === 'svc' || rawRes === 'service' ? 'Service' : null;
        if (!kind || !targetName) {
          return { ok: false, output: 'Usage: kubectl delete pod|svc <name> -n <namespace>', isInspection: false, isMutation: false };
        }
        const idx = state.objects.findIndex(
          (o) => o.kind === kind && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === targetName,
        );
        if (idx < 0) return { ok: false, output: `Error from server (NotFound): "${targetName}" not found`, isInspection: false, isMutation: false };
        state.objects.splice(idx, 1);
        state.mutationCount += 1;
        reconcile();
        return { ok: true, output: `${kind.toLowerCase()} "${targetName}" deleted`, isInspection: false, isMutation: true };
      }

      if (verb === 'run') {
        const podName = positional[0];
        if (!podName || !imageArg) {
          return { ok: false, output: 'Usage: kubectl run <name> --image=<image> [-n <ns>] [-- <cmd...>]', isInspection: false, isMutation: false };
        }
        // Ephemeral curl probe simulation: `kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl ... http://<svc>`
        if (afterDashDash && afterDashDash.includes('curl')) {
          state.inspectionCount += 1;
          const urlArg = afterDashDash.find((a) => a.startsWith('http://') || a.startsWith('https://')) || '';
          const m = /^https?:\/\/([^/:]+)(?::(\d+))?/.exec(urlArg);
          if (!m) return { ok: false, output: 'curl: missing target URL', isInspection: true, isMutation: false };
          const svcHost = m[1].split('.')[0];
          const ep = state.endpoints[objectKey('Service', ns, svcHost)];
          if (!ep) {
            return { ok: false, output: `curl: (6) Could not resolve host: ${svcHost}`, isInspection: true, isMutation: false };
          }
          if (ep.addresses.length === 0) {
            return { ok: false, output: `curl: (7) Failed to connect to ${svcHost} port ${ep.servicePort}: No endpoints available`, isInspection: true, isMutation: false };
          }
          if (!ep.reachable) {
            return {
              ok: false,
              output: `curl: (7) Failed to connect to ${svcHost} port ${ep.servicePort} -> ${ep.addresses[0].ip}:${ep.targetPort}: Connection refused`,
              isInspection: true,
              isMutation: false,
            };
          }
          return {
            ok: true,
            output: `HTTP/1.1 200 OK\nServer: nginx/1.25.5\n\n<!DOCTYPE html><h1>Welcome to ${ep.addresses[0].podName}!</h1>`,
            isInspection: true,
            isMutation: false,
          };
        }

        const labels = {};
        if (labelsArg) {
          for (const pair of labelsArg.split(',')) {
            const [k, v] = pair.split('=');
            if (k && v !== undefined) labels[k.trim()] = v.trim();
          }
        }
        const container = { name: podName, image: imageArg };
        if (portArg) container.ports = [{ containerPort: portArg }];
        if (afterDashDash && afterDashDash.length > 0) container.command = afterDashDash;
        const manifest = {
          apiVersion: 'v1',
          kind: 'Pod',
          metadata: { name: podName, namespace: ns, ...(Object.keys(labels).length ? { labels } : {}) },
          spec: { containers: [container] },
        };
        applyManifest(manifest);
        return { ok: true, output: `pod/${podName} created`, isInspection: false, isMutation: true };
      }

      if (verb === 'patch') {
        const rawRes = (positional[0] || '').toLowerCase();
        const targetName = positional[1];
        const kind = rawRes === 'pod' || rawRes === 'pods' || rawRes === 'po' ? 'Pod' : rawRes === 'svc' || rawRes === 'service' ? 'Service' : null;
        if (!kind || !targetName || !patchStr) {
          return { ok: false, output: 'Usage: kubectl patch svc|pod <name> -n <ns> [--type=json] -p \'<json>\'', isInspection: false, isMutation: false };
        }
        const idx = state.objects.findIndex(
          (o) => o.kind === kind && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === targetName,
        );
        if (idx < 0) return { ok: false, output: `Error from server (NotFound): "${targetName}" not found`, isInspection: false, isMutation: false };
        try {
          const parsedPatch = JSON.parse(patchStr);
          state.objects[idx] =
            patchType === 'json' ? applyJsonPatch(state.objects[idx], parsedPatch) : deepMerge(state.objects[idx], parsedPatch);
          state.mutationCount += 1;
          reconcile();
          return { ok: true, output: `${kind.toLowerCase()}/${targetName} patched`, isInspection: false, isMutation: true };
        } catch (err) {
          return { ok: false, output: `error: invalid patch: ${err.message}`, isInspection: false, isMutation: false };
        }
      }

      return {
        ok: false,
        output: `kubectl ${verb}: not simulated in KubeSim v1. Type "help" for supported verbs or use the YAML editor.`,
        isInspection: false,
        isMutation: false,
      };
    }

    reconcile();

    return {
      getState: () => state,
      runCommand,
      applyYamlText,
      applyManifest,
      evaluateAssertions,
      getYaml: (kind, ns, name) => {
        const obj = state.objects.find(
          (o) => o.kind === kind && (o.metadata?.namespace || 'default') === ns && o.metadata?.name === name,
        );
        if (!obj) return '';
        const clean = deepClone(obj);
        delete clean.status;
        return toYaml(clean);
      },
      reset: () => {
        state.objects = deepClone(state.incident.initialObjects);
        state.history = [];
        state.inspectionCount = 0;
        state.commandCount = 0;
        state.mutationCount = 0;
        reconcile();
      },
    };
  }

  /**
   * Read-only consumer of KubeDojo's Daily Dojo browser keys (`kubedojo-daily-v1` and
   * `kubedojo-daily-stats-v1`). Never mutates Daily Dojo storage; fails closed on invalid JSON.
   */
  function computeDailyRecommendations(incidents, dailyStateRaw, dailyStatsRaw, todayStr) {
    const recMap = {};
    let dailyState = null;
    let dailyStats = null;
    try {
      if (dailyStateRaw) dailyState = JSON.parse(dailyStateRaw);
    } catch {
      dailyState = null;
    }
    try {
      if (dailyStatsRaw) dailyStats = JSON.parse(dailyStatsRaw);
    } catch {
      dailyStats = null;
    }
    const today = todayStr || new Date().toISOString().slice(0, 10);

    for (const inc of incidents || []) {
      const reasons = [];
      for (const unit of inc.dailyUnits || []) {
        const uState = dailyState?.units?.[unit.unitId];
        const lapses = Number(dailyStats?.lapses?.[unit.unitId] || 0);
        if (uState && uState.lastOutcome === 'missed') {
          reasons.push({ type: 'missed', unitId: unit.unitId, title: unit.title, packId: unit.packId });
        } else if (lapses > 0) {
          reasons.push({ type: 'lapses', count: lapses, unitId: unit.unitId, title: unit.title, packId: unit.packId });
        } else if (uState && typeof uState.nextReviewAt === 'string' && uState.nextReviewAt <= today) {
          reasons.push({ type: 'due', unitId: unit.unitId, title: unit.title, packId: unit.packId });
        }
      }
      if (reasons.length > 0) {
        recMap[inc.id] = reasons;
      }
    }
    return recMap;
  }

  return {
    createCluster,
    parseYamlDocument,
    toYaml,
    parseMemoryMi,
    computeDailyRecommendations,
  };
});
