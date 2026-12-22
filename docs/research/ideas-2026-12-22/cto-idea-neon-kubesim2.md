# KubeSim: Browser Incident Triage for the Everyday KubeDojo Learner

**Card:** `agentic-machinery/machinery#3178`  
**Author:** Gemini 4 Neon High (`agy/cto-idea-neon-kubesim2`)  
**Interactive prototype:** [`cto-idea-neon-kubesim2-prototype/index.html`](./cto-idea-neon-kubesim2-prototype/index.html) ([README](./cto-idea-neon-kubesim2-prototype/README.md))  
**Previews:** [Desktop (1366×850)](./cto-idea-neon-kubesim2-prototype/preview-desktop.png) · [Phone (390×844)](./cto-idea-neon-kubesim2-prototype/preview-phone.png)

## Why KubeSim Exists for a Solo Learner

KubeDojo publishes 1,105 English docs, 562 Ukrainian docs, 46 Daily Dojo packs, and 144 Killercoda labs (97 Kubernetes + 47 Ubuntu; 491 steps). Yet a solo learner still faces a steep cliff between reading a lesson and debugging a real cluster: Killercoda needs a third-party account, boots a VM in 60–90 seconds, is English-only, and does not work on a phone or during power outages. Local `kind` exercises need a laptop with Docker and working internet.

KubeSim closes that cliff with zero servers, zero logins, and zero hand-maintained scenario lists. A build-time compiler reads real broken fixtures and pass/fail checks from `kubedojo-labs` and `kube-dojo`, then runs a deterministic Kubernetes triage loop in the browser — offline-capable, Ukrainian-first on `/uk/`, English on `/`, and usable on both a 390px phone and a desktop keyboard.

---

## 1. What the Learner Sees and Can Do, Step by Step

### Where KubeSim appears on KubeDojo

1. **On matching lesson pages (`LabBanner.astro` / lab panel `#4840`):** On every EN or UK module whose frontmatter `lab.id` has compiled KubeSim incidents (133 EN and 107 UK lesson pages currently carry `lab:` frontmatter via `src/components/PageTitle.astro`), a compact secondary action sits beside **Launch Lab ↗ (Killercoda)**: *«Спробувати інцидент у браузері (3–4 хв, автономно)»* / *«Try browser incident (3–4 min, offline)»*.
2. **Inside Daily Dojo (`daily-player.ts` and `DailyHub.astro`):** When a learner misses a Daily Dojo check whose `DailyUnit.id` maps to a KubeSim incident (for example, `k8s-basics-1-3-r1-running-is-not-ready` or `k8s-basics-1-5-r2-every-pair-must-match`), the feedback box offers a one-tap link to debug that exact failure in KubeSim immediately — even on a phone. This complements the cross-device local-lab handoff code (`PODS2` direction on `#3178`): KubeSim handles instant browser practice now, while the local-lab code takes the learner to a real `kind` cluster later.
3. **Dedicated Incident Triage Hubs (`/uk/incidents/` and `/incidents/`):** Linked from `src/components/Header.astro`. For Ukrainian learners, `/uk/incidents/` provides their first native interactive practice hub in the Ukrainian navigation bar (where Daily Dojo is currently English-only per `src/components/daily-banner.ts`).
4. **Cloud Atlas / Kube Isles preview (`#4840`–`#4843`):** Lesson lab panels and part pages can surface KubeSim incident counts alongside Killercoda progress (`kubedojo-labs`) and Daily Dojo due reviews (`#4842`), using the same browser-only architecture.

### Step-by-step learner flow

1. **Open an incident in under 100 ms:** The learner lands from a lesson banner, a missed Daily Dojo check, or `/uk/incidents/`. If the learner has missed or due Daily Dojo units saved in the same browser, KubeSim automatically surfaces a *«З Daily Dojo»* ("From Daily Dojo") filter at the top.
2. **Read the incident brief and live cluster strip:** On `/uk/incidents/`, the learner sees the brief, labels, and debrief in VESUM- and ULIF-verified Ukrainian while `kubectl` commands, flags, YAML, and cluster stdout stay in English (matching `src/content/docs/uk/glossary.md`). A live status strip shows the broken objects (for example, `Pod/readiness-pod: Running (0/1)` and `Service/readiness-svc: Endpoints: <none>`).
3. **Inspect before editing:** In the **Terminal** tab, desktop users type real `kubectl` commands (`k` alias supported, matching `kubedojo-labs` `_seed_k_bashrc`), while phone users can tap quick diagnostic chips (`kubectl get pods -n practice`, `kubectl describe pod ...`, `kubectl logs ...`, `kubectl get endpoints ...`, `kubectl get events ...`). In **Guided mode** (*Навчальний*), progressive hints remain locked until the learner runs at least one inspection command — reinforcing CKA 5.2's diagnose-before-edit discipline. **Exam mode** (*Іспит*) hides hints and checklists completely.
4. **Apply a fix via `kubectl` or the YAML editor:** Learners can repair the cluster either with real CLI commands (`kubectl patch`, `kubectl delete` + `kubectl run`) or in the **YAML Editor** tab (crucial on a 390px touchscreen where typing nested JSON patches is painful) and tap *«Застосувати маніфест (kubectl apply)»*.
5. **Watch deterministic reconciliation and grading:** Every mutation runs the client-side Pod + Service/Endpoints reconciliation loop and evaluates the compiled `verify.sh`-equivalent assertions (`phase == Running`, `Ready == True`, `Endpoints` non-empty, `targetPort == 80`, simulated `curl` HTTP 200 reachability). Partial or wrong fixes stay red with authentic Kubernetes events (for instance, raising `oom-pod` memory from `50Mi` to `100Mi` still triggers `OOMKilled` against `200M`).
6. **Review the debrief and move to a real cluster:** When all assertions pass, KubeSim records completion in its own browser key (`kubedojo-kubesim-v1`), displays a plain-language root-cause debrief in the learner's language, and links directly to three next steps: the exact lesson section anchor, the matching Daily Dojo unit, and the full Killercoda lab. It explicitly notes that simulator practice **never** marks the Killercoda lab (`kubedojo-labs`) or lesson (`kubedojo-progress`) complete.

---

## 2. What It Reads (Our Own Data Only)

KubeSim makes **zero external runtime API calls**, requires no backend server, and stores no user accounts or analytics.

### Build-time inputs (read by the scenario compiler)

- **Lab fixtures & verification scripts (`kube-dojo/kubedojo-labs`):**
  - `<lab-id>/index.json` — scenario title, backend (`kubernetes-kubeadm-1node`), step list.
  - `<lab-id>/setup.sh` — real pre-broken YAML heredocs (`cat <<'EOF' | kubectl apply -f -`) and imperative `kubectl run` / `create` fixtures. (Audit of `kubedojo-labs`: 80 of 97 Kubernetes labs seed cluster state in `setup.sh`; 13 embed inline YAML manifests directly.)
  - `<lab-id>/stepN/{text.md,verify.sh,solution.sh}` — task prompt, `kubectl get ... -o jsonpath=...` assertions, and canonical fix commands.
- **Lesson frontmatter & links (`kube-dojo/kube-dojo.github.io`):**
  - `src/content/docs/**/*.md` and `src/content/docs/uk/**/*.md` — `title`, `slug`, and `lab: {id, url, duration, difficulty, environment}` frontmatter (`PageTitle.astro` already consumes these).
  - `src/content/docs/uk/glossary.md` — canonical Ukrainian Kubernetes terminology rules.
  - `docs/pins/kubernetes.yaml` and `src/content/docs/k8s/releases/v1.38.md` — exam version pin (`1.37`) and `1.38` difference notes.
- **Daily Dojo packs (`kube-dojo/kube-dojo.github.io`):**
  - `src/data/daily/registry.ts`, `src/data/daily/packs.ts`, and `src/data/daily/*.ts` (currently 46 packs, including 11 Kubernetes packs: `kubernetes-basics-module-1.1`..`1.8`, `cka-module-2.1`, `cka-module-2.2`, `cka-module-2.6`) — `DailyUnit.id`, `title`, `parentModulePath`, and `parentAnchor`.
- **Thin pedagogical overlay (`src/data/kubesim/overlays.yaml`, new in `kube-dojo`):**
  - Holds only what upstream bash scripts cannot express: verified Ukrainian/English brief/hints/debrief, explicit `dailyUnitIds` links where a CKA troubleshooting lab tests a Basics/2.x Daily Dojo concept, and runtime simulation hints (such as `stress` memory demand or invalid image tags).
  - **Fail-closed build guard:** Compilation fails if any referenced `lab.id`, step, upstream object name, lesson slug, or `DailyUnit.id` disappears or changes incompatibly.

### Runtime inputs (browser-only)

- **Static compiled JSON shard:** `/incidents/data/incidents.v1.json` (served as a static asset on `kube-dojo.github.io`, cached by the browser for offline use; the prototype also includes `data/offline-mirror.js` so `index.html` works directly via `file://`).
- **Existing browser `localStorage` keys (read-only):**
  - `kubedojo-daily-v1` (`src/scripts/daily-state.ts`) — unit `lastOutcome === 'missed'` and `nextReviewAt <= today`.
  - `kubedojo-daily-stats-v1` (`src/scripts/daily-state.ts`) — per-unit `lapses` counts.
  - Both fail closed on missing or malformed JSON and are never written by KubeSim.
- **KubeSim's own `localStorage` key (read/write):** `kubedojo-kubesim-v1` (stores solved incident IDs, timestamp, and Guided/Exam mode only; never touches `kubedojo-labs` or `kubedojo-progress`).

---

## 3. Smallest First Version Worth Shipping (v1)

Ship a tight, fully deterministic v1 in `kube-dojo/kube-dojo.github.io` before expanding the engine:

- **Scope of incidents (8–10 real steps from 3 labs):**
  1. `cka-5.2-application-failures` steps 1–4 (`CrashLoopBackOff`, `ImagePullBackOff`, `OOMKilled`, `readinessProbe` port mismatch — all 4 already compiled and verified in the prototype).
  2. `cka-5.6-services` steps 1–3 (empty `Endpoints` selector mismatch, `targetPort` mismatch, `ClusterIP` → `NodePort` — steps 1–2 already compiled and verified in the prototype).
  3. `cka-2.6-scheduling` steps 1–2 (`Pending` Pod due to `nodeSelector` / `taint` without toleration — pairs with `cka-module-2.6` Daily Dojo pack).
- **Minimal engine surface:** 8 `kubectl` verbs (`get`, `describe`, `logs`, `patch`, `apply`, `delete`, `run`, `taint`/`label` for scheduling) + alias `k`, over 4 core resource kinds (`Pod`, `Service`, `Endpoints`, `Node`) and `Event` synthesis.
- **Minimal site wiring:**
  - Build script `scripts/kubesim/compile_incidents.py` + Vitest suite verifying broken initial state, negative/partial fixes, and canonical `solution.sh` fixes for 100% of compiled incidents.
  - Shared Astro routes `src/pages/incidents/index.astro` and `src/pages/uk/incidents/index.astro`, one top-nav entry in `Header.astro`, one secondary button in `LabBanner.astro` (only for lessons with compiled incidents), and one optional link in `daily-player.ts` when a missed unit maps to an incident.
- **Estimated effort:** ~10–12 engineering days (including Ukrainian linguistic verification and mobile accessibility checks). Zero new servers or hosting costs.

---

## 4. How We Will Know Users Benefit

KubeDojo intentionally runs **without browser analytics or tracking** (`daily-state.ts` charter), so we must not add telemetry. Measure benefit through two honest mechanisms:

1. **Pre-expansion solo learner pilot (10 vs 10, no analytics):** Give 20 solo learners a 40-minute block on CKA 5.2 and 5.6 (10 with the lesson + Killercoda link; 10 with the lesson + KubeSim before Killercoda), then test both groups on two unseen broken Pods/Services on a real `kind` cluster (15 minutes, no hints). **Expand KubeSim** beyond v1 if at least 7 of 10 KubeSim learners fix both real-cluster faults and at least 3 more succeed than in the reading group. *(Proposed gate; no learner trial has run yet.)*
2. **Deterministic engineering quality gates (CI):**
   - 100% of compiled incidents pass automated broken → partial-fix-stays-broken → canonical-fix-passes Vitest tests.
   - 100% of Ukrainian copy passes VESUM + ULIF + KubeDojo glossary checks with zero Russian sources and zero SUM-11 references.
   - Phone (`390×844`) and desktop (`1366×850`) Playwright checks confirm zero horizontal overflow, full keyboard operability, and `<100 ms` interactive open with network disabled.

---

## 5. Risks and Mitigations

- **Simulation fidelity gap:** A browser simulator cannot run etcd, cgroups, CNI dataplanes, or `kubeadm`. *Mitigation:* Scope v1 strictly to API/reconciliation triage (`Pod`, `Service`, `Endpoints`, `Node`), state that boundary on every debrief, never mark `kubedojo-labs` complete, and link straight to Killercoda / local `kind`.
- **Upstream lab drift:** If `setup.sh` or `verify.sh` changes, an overlay could go stale. *Mitigation:* Store upstream SHA-256 digests in compiled JSON and fail the `kube-dojo` build if any referenced object, `lab.id`, or `DailyUnit.id` disappears.
- **Mobile typing friction:** Typing long `kubectl patch` commands on a phone fails solo commuters. *Mitigation:* Pair the `kubectl` prompt with one-tap inspection chips and a YAML editor tab (checked at 390px).
- **Ukrainian terminology drift:** Ad-hoc translations risk Russian calques or lesson mismatches. *Mitigation:* Follow `src/content/docs/uk/glossary.md` (English commands/YAML, Ukrainian prose) and verify every learner-facing Ukrainian form in VESUM and ULIF before merge.
- **Scope creep:** Re-implementing Helm, CRDs, or full RBAC would stall v1. *Mitigation:* Cap v1 at 3 labs / 4 resource kinds; add `cka-1.6-rbac` (including Kubernetes 1.38 WebSocket `create` permission from `#4785`) and `NetworkPolicy` only after the pilot passes.

---

## 6. What the Council Must Decide

1. **Cross-repo build contract:** Should `kube-dojo` read a pinned commit/submodule of `kubedojo-labs` at build time (recommended for reproducible builds and fail-closed SHA checks), or commit the compiled `incidents.v1.json` snapshot updated by a sync workflow?
2. **Locale policy for Daily Dojo links on `/uk/incidents/`:** Daily Dojo packs are currently English-only (`daily-banner.ts` suppresses them on `/uk/`). Should `/uk/incidents/` link to the English Daily Dojo unit with an explicit `(EN)` badge (recommended for v1 so solo Ukrainian learners who also use Daily Dojo still get lapse recommendations), or hide Daily Dojo links on `/uk/incidents/` until Ukrainian Daily Dojo packs exist?
3. **Lab panel placement during the site redesign (`#4840`–`#4844`):** Should KubeSim wire into the current `LabBanner.astro` first, or wait and land directly inside the new Cloud Atlas / Kube Isles lesson lab panel (`#4840`)?
4. **v1 incident roster:** Approve starting with `cka-5.2-application-failures` (4 steps), `cka-5.6-services` (3 steps), and `cka-2.6-scheduling` (2 steps), deferring `cka-1.6-rbac` / K8s 1.38 WebSocket RBAC (`#4785`) and `NetworkPolicy` to v2 after the pilot.
5. **Coordination with the Daily Dojo → local lab code feature (`#3178`):** Confirm whether KubeSim's browser triage link and Astra's cross-device local-lab handoff code share one `dailyUnitId -> practice target` registry file in `kube-dojo/src/data/daily/` so both features never duplicate unit-to-lab mappings (recommended: yes, one shared mapping table).
