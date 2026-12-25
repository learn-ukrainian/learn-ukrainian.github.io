#!/usr/bin/env python3
"""Compile real KubeDojo lessons, Daily Dojo units, and kubedojo-labs fixtures into KubeSim data.

Reads sibling repository checkouts (`kube-dojo` and `kubedojo-labs`) without hardcoding
host paths. Outputs:
  - data/incidents.json       (fetched at runtime over HTTP)
  - data/offline-mirror.js    (file:// offline fallback mirror of the exact same payload)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = "kubesim.incidents.v1"
SITE_ORIGIN = "https://kube-dojo.github.io"
REPO_ROOT_DEFAULT = Path(__file__).resolve().parents[4]

# Thin pedagogical overlays referencing upstream kubedojo-labs steps and kube-dojo lessons/Daily units.
# Every manifest, verify.sh script, solution.sh script, lesson title/slug, lab URL, and Daily Dojo
# unit metadata is extracted directly from the upstream repositories; overlays fail closed if any
# referenced upstream file, object, or unit ID is missing.
INCIDENT_SPECS: list[dict[str, Any]] = [
    {
        "id": "cka-5.2-step1-crashloop",
        "lab_id": "cka-5.2-application-failures",
        "step_number": 1,
        "lesson_en": "k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_uk": "uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_anchor_en": "diagnosing-crashloopbackoff-and-exit-evidence",
        "lesson_anchor_uk": "діагностика-crashloopbackoff-та-доказів-завершення",
        "daily_pack": "cka-module-2.1",
        "daily_unit_ids": ["cka-2-1-r2-phase-during-crash-loop", "cka-2-1-r2-pick-the-command"],
        "track": "CKA",
        "failure_family": "CrashLoopBackOff",
        "estimated_minutes": 3,
        "target_objects": [("Pod", "practice", "crash-pod")],
        "runtime_hints": {
            "crash-pod": {
                "simulated_logs": "Starting worker process...\nFatal: command exited immediately with status 1\n",
            }
        },
        "title_uk": "Виправити CrashLoopBackOff",
        "title_en": "Fix CrashLoopBackOff",
        "brief_uk": (
            "Об'єкт Pod `crash-pod` у просторі імен `practice` повторно запускається "
            "зі статусом `CrashLoopBackOff`. Перевірте стан контейнера, журнали та події, "
            "визначте причину завершення з кодом 1 і замініть команду запуску так, щоб контейнер працював безперервно."
        ),
        "brief_en": (
            "Pod `crash-pod` in namespace `practice` is stuck in `CrashLoopBackOff`. "
            "Inspect its status, logs, and events to find why it exits with code 1, "
            "then fix its command so the container stays running."
        ),
        "hints_uk": [
            "Почніть із `kubectl get pods -n practice` та `kubectl describe pod crash-pod -n practice`, щоб побачити розділи `Last State` та `Events`.",
            "Перегляньте журнали через `kubectl logs crash-pod -n practice` і зверніть увагу на поле `command` у маніфесті.",
            "Видаліть і створіть Pod заново із командою на кшталт `sleep 3600`, або змініть `command` у редакторі YAML та натисніть «Застосувати маніфест».",
        ],
        "hints_en": [
            "Start with `kubectl get pods -n practice` and `kubectl describe pod crash-pod -n practice` to check `Last State` and `Events`.",
            "Inspect `kubectl logs crash-pod -n practice` and examine the container `command` in the manifest.",
            "Recreate the Pod with a long-running command such as `sleep 3600`, or edit `command` in the YAML editor and apply.",
        ],
        "debrief_uk": (
            "Контейнер `app` завершувався негайно з кодом виходу 1 через команду `exit 1`. "
            "Kubernetes запускав його повторно із затримкою (`CrashLoopBackOff`). "
            "Після заміни команди на тривалий процес контейнер перейшов у стан `Running` (1/1)."
        ),
        "debrief_en": (
            "Container `app` exited immediately with exit code 1 because of `exit 1`. "
            "Kubernetes applied restart backoff (`CrashLoopBackOff`). "
            "Replacing the command with a long-running process brought the Pod to `Running` (1/1)."
        ),
        "quick_commands": [
            "kubectl get pods -n practice",
            "kubectl describe pod crash-pod -n practice",
            "kubectl logs crash-pod -n practice",
            "kubectl get events -n practice",
        ],
        "assertions": [
            {"kind": "Pod", "namespace": "practice", "name": "crash-pod", "check": "phase_running", "label_uk": "Pod `crash-pod` у фазі `Running` (1/1 Ready)", "label_en": "Pod `crash-pod` is `Running` (1/1 Ready)"}
        ],
    },
    {
        "id": "cka-5.2-step2-imagepull",
        "lab_id": "cka-5.2-application-failures",
        "step_number": 2,
        "lesson_en": "k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_uk": "uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_anchor_en": "fixing-image-and-registry-failures",
        "lesson_anchor_uk": "виправлення-збоїв-образів-і-реєстру",
        "daily_pack": "cka-module-2.1",
        "daily_unit_ids": ["cka-2-1-r2-pick-the-command"],
        "track": "CKA",
        "failure_family": "ImagePullBackOff",
        "estimated_minutes": 3,
        "target_objects": [("Pod", "practice", "image-pod")],
        "runtime_hints": {
            "image-pod": {
                "valid_images": ["nginx:1.25", "nginx:1.26", "nginx:1.27", "nginx:latest", "nginx:alpine", "nginx"],
            }
        },
        "title_uk": "Виправити ImagePullBackOff",
        "title_en": "Fix ImagePullBackOff",
        "brief_uk": (
            "Об'єкт Pod `image-pod` у просторі імен `practice` не може стартувати через помилку "
            "завантаження образу. Перевірте події kubelet, визначте хибний тег образу та замініть його на чинний образ `nginx:1.25`."
        ),
        "brief_en": (
            "Pod `image-pod` in namespace `practice` cannot start because the container image fails to pull. "
            "Inspect kubelet events to spot the bad tag, then update it to a valid image (`nginx:1.25`)."
        ),
        "hints_uk": [
            "Виконайте `kubectl describe pod image-pod -n practice` і знайдіть повідомлення `Failed to pull image` у розділі `Events`.",
            "Тег `nginx:v999.999` відсутній у реєстрі. Журнали контейнера тут порожні, бо контейнер ще жодного разу не запускався.",
            "Замініть поле `image` на `nginx:1.25` у редакторі YAML або виконайте `kubectl delete pod image-pod -n practice` та `kubectl run image-pod --image=nginx:1.25 -n practice`.",
        ],
        "hints_en": [
            "Run `kubectl describe pod image-pod -n practice` and look for `Failed to pull image` in `Events`.",
            "Tag `nginx:v999.999` does not exist in the registry. Container logs are empty because the process never started.",
            "Change `image` to `nginx:1.25` in the YAML editor, or delete and recreate the Pod with `kubectl run image-pod --image=nginx:1.25 -n practice`.",
        ],
        "debrief_uk": (
            "Помилка виникла ще на етапі підготовки контейнера: kubelet не зміг завантажити образ із хибним тегом `nginx:v999.999`. "
            "Заміна на чинний тег `nginx:1.25` дозволила образу завантажитися й запустити контейнер."
        ),
        "debrief_en": (
            "The failure happened during container preparation: kubelet could not pull the invalid tag `nginx:v999.999`. "
            "Switching to `nginx:1.25` allowed the image pull and container startup to succeed."
        ),
        "quick_commands": [
            "kubectl get pods -n practice",
            "kubectl describe pod image-pod -n practice",
            "kubectl get events -n practice",
        ],
        "assertions": [
            {"kind": "Pod", "namespace": "practice", "name": "image-pod", "check": "phase_running", "label_uk": "Pod `image-pod` завантажив образ і працює (`Running`)", "label_en": "Pod `image-pod` pulled a valid image and is `Running`"}
        ],
    },
    {
        "id": "cka-5.2-step3-oomkilled",
        "lab_id": "cka-5.2-application-failures",
        "step_number": 3,
        "lesson_en": "k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_uk": "uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_anchor_en": "diagnosing-crashloopbackoff-and-exit-evidence",
        "lesson_anchor_uk": "діагностика-crashloopbackoff-та-доказів-завершення",
        "daily_pack": "cka-module-2.1",
        "daily_unit_ids": ["cka-2-1-r2-requests-and-limits"],
        "track": "CKA",
        "failure_family": "OOMKilled",
        "estimated_minutes": 4,
        "target_objects": [("Pod", "practice", "oom-pod")],
        "runtime_hints": {
            "oom-pod": {
                "required_memory_mi": 200,
                "simulated_logs": "stress: info: [1] dispatching hogs: 0 cpu, 0 io, 1 vm, 0 hdd\nstress: FAIL: [7] (415) <-- worker 7 got signal 9 (Killed)\n",
            }
        },
        "title_uk": "Виправити OOMKilled (ліміт пам'яті)",
        "title_en": "Fix OOMKilled (Memory Limit)",
        "brief_uk": (
            "Об'єкт Pod `oom-pod` у просторі імен `practice` постійно завершується ядром із причиною `OOMKilled` (код 137). "
            "З'ясуйте, скільки пам'яті намагається виділити процес `stress`, порівняйте це з поточним лімітом "
            "і збільште ліміт пам'яті до достатнього рівня (`256Mi`)."
        ),
        "brief_en": (
            "Pod `oom-pod` in namespace `practice` is repeatedly terminated with `OOMKilled` (exit code 137). "
            "Check how much memory the `stress` process allocates versus its current memory limit, "
            "then raise the memory limit to at least `256Mi`."
        ),
        "hints_uk": [
            "Перевірте `kubectl describe pod oom-pod -n practice`: у розділі `Last State` видно `Reason: OOMKilled` та `Exit Code: 137`.",
            "Порівняйте аргументи контейнера (`--vm-bytes 200M`) із поточним обмеженням `resources.limits.memory: 50Mi`.",
            "У редакторі YAML збільште `limits.memory` і `requests.memory` до `256Mi`, потім застосуйте маніфест.",
        ],
        "hints_en": [
            "Run `kubectl describe pod oom-pod -n practice` and look for `Reason: OOMKilled` and `Exit Code: 137` under `Last State`.",
            "Compare container args (`--vm-bytes 200M`) against `resources.limits.memory: 50Mi`.",
            "In the YAML editor, raise `limits.memory` and `requests.memory` to `256Mi`, then apply the manifest.",
        ],
        "debrief_uk": (
            "Процес `stress` запитував 200 MiB пам'яті, тоді як контейнер мав жорсткий ліміт `50Mi`. "
            "Ядро завершило процес сигналом SIGKILL (код 137 — `OOMKilled`). "
            "Збільшення ліміту вище за 200 MiB (до `256Mi`) стабілізувало роботу контейнера."
        ),
        "debrief_en": (
            "The `stress` workload allocated 200 MiB while the container memory limit was `50Mi`, "
            "triggering SIGKILL (exit code 137, `OOMKilled`). Raising the limit above 200 MiB (to `256Mi`) keeps the Pod running."
        ),
        "quick_commands": [
            "kubectl get pods -n practice",
            "kubectl describe pod oom-pod -n practice",
            "kubectl logs oom-pod -n practice --previous",
        ],
        "assertions": [
            {"kind": "Pod", "namespace": "practice", "name": "oom-pod", "check": "phase_running", "label_uk": "Pod `oom-pod` працює без `OOMKilled` (`Running` 1/1)", "label_en": "Pod `oom-pod` is `Running` without `OOMKilled`"},
            {"kind": "Pod", "namespace": "practice", "name": "oom-pod", "check": "memory_limit_min_mi", "min_mi": 200, "label_uk": "Ліміт пам'яті контейнера `stress` достатній (>= 200Mi)", "label_en": "Memory limit for `stress` is sufficient (>= 200Mi)"},
        ],
    },
    {
        "id": "cka-5.2-step4-readiness",
        "lab_id": "cka-5.2-application-failures",
        "step_number": 4,
        "lesson_en": "k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_uk": "uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lesson_anchor_en": "readiness-liveness-and-probe-caused-failures",
        "lesson_anchor_uk": "готовність-життєздатність-та-збої-спричинені-пробами",
        "daily_pack": "kubernetes-basics-module-1.3",
        "daily_unit_ids": ["k8s-basics-1-3-r1-running-is-not-ready", "cka-2-1-r2-probe-consequences"],
        "track": "CKA",
        "failure_family": "Readiness Probe",
        "estimated_minutes": 4,
        "target_objects": [
            ("Pod", "practice", "readiness-pod"),
            ("Service", "practice", "readiness-svc"),
        ],
        "runtime_hints": {
            "readiness-pod": {
                "listening_port": 80,
                "simulated_logs": "nginx/1.25.5 ready — listening on 0.0.0.0:80\n",
            }
        },
        "title_uk": "Pod у стані Running, але не Ready (порожній Service)",
        "title_en": "Pod Running but Not Ready (Empty Service Endpoints)",
        "brief_uk": (
            "Об'єкт Pod `readiness-pod` у просторі імен `practice` має фазу `Running`, але показує `0/1` готовності, "
            "а сервіс `readiness-svc` не має жодної кінцевої адреси в `Endpoints`. "
            "Перевірте пробу готовності (`readinessProbe`) і виправте порт перевірки так, щоб сервіс отримав готовий контейнер."
        ),
        "brief_en": (
            "Pod `readiness-pod` in namespace `practice` is `Running` with `0/1` Ready, "
            "and `readiness-svc` has no `Endpoints`. Inspect the readiness probe and fix its port "
            "so the Pod becomes Ready and joins the Service."
        ),
        "hints_uk": [
            "Перевірте `kubectl get pods -n practice` та `kubectl get endpoints readiness-svc -n practice` — побачите `0/1 Running` і порожній список адрес.",
            "Виконайте `kubectl describe pod readiness-pod -n practice`: проба `readinessProbe` звертається до порту `8080`, тоді як `nginx` слухає на порту `80`.",
            "Змініть `readinessProbe.httpGet.port` з `8080` на `80` у редакторі YAML і застосуйте маніфест.",
        ],
        "hints_en": [
            "Check `kubectl get pods -n practice` and `kubectl get endpoints readiness-svc -n practice` — you will see `0/1 Running` and `<none>` endpoints.",
            "Run `kubectl describe pod readiness-pod -n practice`: `readinessProbe` checks port `8080`, while `nginx` listens on port `80`.",
            "Change `readinessProbe.httpGet.port` from `8080` to `80` in the YAML editor and apply.",
        ],
        "debrief_uk": (
            "Фаза `Running` означає лише те, що контейнер запущено, але не доводить його готовності приймати трафік. "
            "Поки `readinessProbe` зазнавала невдачі на порту `8080`, контролер не додавав IP-адресу Pod до `Endpoints` сервісу `readiness-svc`. "
            "Виправлення порту на `80` перевело Pod у `1/1 Ready` і миттєво відновило маршрутизацію."
        ),
        "debrief_en": (
            "Phase `Running` only means the container process started; it does not mean the Pod is Ready for traffic. "
            "Because `readinessProbe` hit port `8080` instead of `80`, Kubernetes kept the Pod IP out of `readiness-svc` endpoints."
        ),
        "quick_commands": [
            "kubectl get pods -n practice",
            "kubectl get endpoints readiness-svc -n practice",
            "kubectl describe pod readiness-pod -n practice",
        ],
        "assertions": [
            {"kind": "Pod", "namespace": "practice", "name": "readiness-pod", "check": "condition_ready_true", "label_uk": "Умова `Ready` для `readiness-pod` дорівнює `True` (1/1)", "label_en": "`readiness-pod` condition `Ready` is `True` (1/1)"},
            {"kind": "Service", "namespace": "practice", "name": "readiness-svc", "check": "has_endpoints", "label_uk": "Сервіс `readiness-svc` має готову адресу в `Endpoints`", "label_en": "Service `readiness-svc` has a ready address in `Endpoints`"},
        ],
    },
    {
        "id": "cka-5.6-step1-selector",
        "lab_id": "cka-5.6-services",
        "step_number": 1,
        "lesson_en": "k8s/cka/part5-troubleshooting/module-5.6-services.md",
        "lesson_uk": "uk/k8s/cka/part5-troubleshooting/module-5.6-services.md",
        "lesson_anchor_en": "part-2-diagnose-clusterip-from-endpoints-backward",
        "lesson_anchor_uk": "частина-2-діагностуйте-clusterip-рухаючись-назад-від-endpoints",
        "daily_pack": "kubernetes-basics-module-1.5",
        "daily_unit_ids": ["k8s-basics-1-5-r2-every-pair-must-match"],
        "track": "CKA",
        "failure_family": "Service / Selector",
        "estimated_minutes": 3,
        "target_objects": [
            ("Pod", "practice", "api-server"),
            ("Service", "practice", "api-svc"),
        ],
        "runtime_hints": {
            "api-server": {
                "listening_port": 80,
                "simulated_logs": "nginx/1.25.5 listening on 0.0.0.0:80 (api v2)\n",
            }
        },
        "title_uk": "Сервіс без Endpoints (невідповідність селектора)",
        "title_en": "Service Without Endpoints (Selector Mismatch)",
        "brief_uk": (
            "Об'єкт Pod `api-server` у просторі імен `practice` здоровий (`1/1 Ready`), але запити до сервісу `api-svc` не доходять. "
            "Перевірте `Endpoints`, порівняйте селектор сервісу з мітками Pod і виправте селектор."
        ),
        "brief_en": (
            "Pod `api-server` in namespace `practice` is healthy (`1/1 Ready`), yet traffic to `api-svc` fails. "
            "Check `Endpoints`, compare the Service selector with the Pod labels, and fix the selector."
        ),
        "hints_uk": [
            "Виконайте `kubectl get endpoints api-svc -n practice` — список адрес порожній (`<none>`).",
            "Порівняйте `kubectl describe svc api-svc -n practice` та `kubectl get pod api-server -n practice --show-labels`: сервіс шукає `version=v1`, а Pod має мітку `version=v2`.",
            "Виконайте `kubectl patch svc api-svc -n practice -p '{\"spec\":{\"selector\":{\"app\":\"api\",\"version\":\"v2\"}}}'` або виправте `version: v2` у редакторі YAML.",
        ],
        "hints_en": [
            "Run `kubectl get endpoints api-svc -n practice` — endpoints are empty (`<none>`).",
            "Compare `kubectl describe svc api-svc -n practice` with `kubectl get pod api-server -n practice --show-labels`: Service selects `version=v1`, while the Pod carries `version=v2`.",
            "Run `kubectl patch svc api-svc -n practice -p '{\"spec\":{\"selector\":{\"app\":\"api\",\"version\":\"v2\"}}}'` or change `version: v2` in the YAML editor.",
        ],
        "debrief_uk": (
            "Селектор сервісу вимагає точного збігу кожної пари «ключ: значення». "
            "Через розбіжність `version: v1` проти `version: v2` контролер залишив `Endpoints` порожніми. "
            "Після узгодження селектора сервіс одразу отримав адресу `api-server`."
        ),
        "debrief_en": (
            "A Service selector requires every label pair to match. Because `version: v1` did not match the Pod's `version: v2`, "
            "`api-svc` had zero endpoints until the selector was updated."
        ),
        "quick_commands": [
            "kubectl get endpoints api-svc -n practice",
            "kubectl describe svc api-svc -n practice",
            "kubectl get pods -n practice --show-labels",
        ],
        "assertions": [
            {"kind": "Service", "namespace": "practice", "name": "api-svc", "check": "has_endpoints", "label_uk": "Сервіс `api-svc` має щонайменше одну адресу в `Endpoints`", "label_en": "Service `api-svc` has at least one ready address in `Endpoints`"}
        ],
    },
    {
        "id": "cka-5.6-step2-targetport",
        "lab_id": "cka-5.6-services",
        "step_number": 2,
        "lesson_en": "k8s/cka/part5-troubleshooting/module-5.6-services.md",
        "lesson_uk": "uk/k8s/cka/part5-troubleshooting/module-5.6-services.md",
        "lesson_anchor_en": "part-2-diagnose-clusterip-from-endpoints-backward",
        "lesson_anchor_uk": "частина-2-діагностуйте-clusterip-рухаючись-назад-від-endpoints",
        "daily_pack": "kubernetes-basics-module-1.5",
        "daily_unit_ids": ["k8s-basics-1-5-r2-client-port-backend-port"],
        "track": "CKA",
        "failure_family": "Service / targetPort",
        "estimated_minutes": 3,
        "target_objects": [
            ("Pod", "practice", "web-app"),
            ("Service", "practice", "web-svc"),
        ],
        "runtime_hints": {
            "web-app": {
                "listening_port": 80,
                "simulated_logs": "nginx/1.25.5 listening on 0.0.0.0:80 (web-app)\n",
            }
        },
        "title_uk": "Невідповідність порту targetPort у Сервісі",
        "title_en": "Service targetPort Mismatch",
        "brief_uk": (
            "Сервіс `web-svc` у просторі імен `practice` має готову адресу в `Endpoints`, але HTTP-запит "
            "повертає відмову з'єднання (`Connection refused`). Перевірте, на якому порту реально слухає контейнер `web-app`, "
            "та узгодьте `targetPort` сервісу `web-svc`."
        ),
        "brief_en": (
            "Service `web-svc` in namespace `practice` has ready `Endpoints`, yet requests fail with `Connection refused`. "
            "Check which port container `web-app` actually listens on, then fix `web-svc`'s `targetPort`."
        ),
        "hints_uk": [
            "Перевірте `kubectl get endpoints web-svc -n practice` (побачите `:8080`) і протестуйте запит командою `kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc`.",
            "Порівняйте порт у `kubectl describe svc web-svc -n practice` (`TargetPort: 8080`) із портом у `kubectl describe pod web-app -n practice` (`Port: 80/TCP`).",
            "Змініть `targetPort` на `80` через `kubectl patch svc web-svc -n practice --type='json' -p='[{\"op\":\"replace\",\"path\":\"/spec/ports/0/targetPort\",\"value\":80}]'` або в редакторі YAML.",
        ],
        "hints_en": [
            "Check `kubectl get endpoints web-svc -n practice` (shows `:8080`) and test connectivity with `kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc`.",
            "Compare `kubectl describe svc web-svc -n practice` (`TargetPort: 8080`) against `kubectl describe pod web-app -n practice` (`Port: 80/TCP`).",
            "Patch `targetPort` to `80` with `kubectl patch svc web-svc -n practice --type='json' -p='[{\"op\":\"replace\",\"path\":\"/spec/ports/0/targetPort\",\"value\":80}]'` or edit the YAML manifest.",
        ],
        "debrief_uk": (
            "Наявність записів у `Endpoints` доводить лише збіг селектора та готовність Pod, але не гарантує, що процес слухає саме на `targetPort`. "
            "Сервіс скеровував трафік на порт `8080`, тоді як `nginx` слухав на порту `80`. "
            "Виправлення `targetPort: 80` відновило зв'язок."
        ),
        "debrief_en": (
            "Populated `Endpoints` only proves selector and readiness alignment, not that the container listens on `targetPort`. "
            "Updating `targetPort` from `8080` to `80` aligns the Service with `nginx`."
        ),
        "quick_commands": [
            "kubectl get endpoints web-svc -n practice",
            "kubectl describe svc web-svc -n practice",
            "kubectl describe pod web-app -n practice",
            "kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc",
        ],
        "assertions": [
            {"kind": "Service", "namespace": "practice", "name": "web-svc", "check": "target_port_equals", "port": 80, "label_uk": "`spec.ports[0].targetPort` сервісу `web-svc` дорівнює `80`", "label_en": "`web-svc` `spec.ports[0].targetPort` equals `80`"},
            {"kind": "Service", "namespace": "practice", "name": "web-svc", "check": "traffic_reachable", "label_uk": "Трафік до `http://web-svc` доходить до контейнера `web-app`", "label_en": "Traffic to `http://web-svc` reaches container `web-app`"},
        ],
    },
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def parse_frontmatter(md_path: Path) -> dict[str, Any]:
    text = md_path.read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not match:
        raise ValueError(f"Missing YAML frontmatter in {md_path}")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError(f"Frontmatter is not a mapping in {md_path}")
    return data


def parse_kubectl_run_line(line: str) -> dict[str, Any] | None:
    """Parse an imperative `kubectl run ...` fixture from kubedojo-labs setup.sh."""
    clean = re.sub(r"\s+2>/dev/null.*$", "", line.strip())
    clean = re.sub(r"\s+\|\|.*$", "", clean).strip()
    if not clean.startswith("kubectl run "):
        return None
    tokens = shlex.split(clean)
    if len(tokens) < 3:
        return None
    name = tokens[2]
    namespace = "default"
    image = ""
    labels: dict[str, str] = {}
    port: int | None = None

    i = 3
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("-n", "--namespace") and i + 1 < len(tokens):
            namespace = tokens[i + 1]
            i += 2
        elif tok.startswith("--namespace="):
            namespace = tok.split("=", 1)[1]
            i += 1
        elif tok.startswith("--image="):
            image = tok.split("=", 1)[1]
            i += 1
        elif tok == "--image" and i + 1 < len(tokens):
            image = tokens[i + 1]
            i += 2
        elif tok.startswith("--labels="):
            raw = tok.split("=", 1)[1]
            for pair in raw.split(","):
                if "=" in pair:
                    k, v = pair.split("=", 1)
                    labels[k.strip()] = v.strip()
            i += 1
        elif tok.startswith("--port="):
            port = int(tok.split("=", 1)[1])
            i += 1
        else:
            i += 1

    container: dict[str, Any] = {"name": name, "image": image}
    if port is not None:
        container["ports"] = [{"containerPort": port}]
    meta: dict[str, Any] = {"name": name, "namespace": namespace}
    if labels:
        meta["labels"] = labels
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": meta,
        "spec": {"containers": [container]},
    }


def parse_setup_manifests(setup_path: Path) -> list[dict[str, Any]]:
    """Extract real Kubernetes objects from a kubedojo-labs setup.sh script."""
    text = setup_path.read_text(encoding="utf-8")
    objects: list[dict[str, Any]] = []

    # 1. Parse YAML heredocs piped into kubectl apply
    heredoc_re = re.compile(
        r"cat\s+<<['\"]?([A-Za-z0-9_]+)['\"]?\s*\|\s*kubectl\s+apply\s+-f\s+-\s*\n(.*?)\n\1\b",
        re.S,
    )
    for match in heredoc_re.finditer(text):
        raw_yaml = match.group(2)
        for doc in yaml.safe_load_all(raw_yaml):
            if isinstance(doc, dict) and doc.get("kind") and doc.get("metadata"):
                objects.append(doc)

    # 2. Parse imperative `kubectl run` lines outside heredocs
    stripped = heredoc_re.sub("", text)
    for line in stripped.splitlines():
        obj = parse_kubectl_run_line(line)
        if obj is not None:
            objects.append(obj)

    return objects


def parse_daily_units(pack_path: Path, target_ids: list[str]) -> list[dict[str, str]]:
    """Extract exact Daily Dojo unit metadata from a KubeDojo TypeScript pack file."""
    text = pack_path.read_text(encoding="utf-8")
    mod_match = re.search(r"const\s+MODULE_PATH\s*=\s*['\"]([^'\"]+)['\"]", text)
    module_path = mod_match.group(1) if mod_match else ""
    pack_id = pack_path.stem

    # Collect SECTION_* anchor constants
    anchors: dict[str, str] = {}
    for m in re.finditer(
        r"const\s+(SECTION_[A-Z0-9_]+)\s*=\s*\{\s*anchor:\s*['\"]([^'\"]+)['\"]",
        text,
        re.S,
    ):
        anchors[m.group(1)] = m.group(2)

    found: list[dict[str, str]] = []
    for uid in target_ids:
        pattern = re.compile(
            rf"id:\s*['\"]{re.escape(uid)}['\"].*?title:\s*['\"]([^'\"]+)['\"].*?parentAnchor:\s*(?:['\"]([^'\"]+)['\"]|(SECTION_[A-Z0-9_]+)\.anchor)",
            re.S,
        )
        m = pattern.search(text)
        if not m:
            # Try scanning other daily packs if unit lives in a sibling pack (e.g., cka-module-2.1)
            continue
        title = m.group(1)
        anchor = m.group(2) or anchors.get(m.group(3), "")
        found.append(
            {
                "unitId": uid,
                "packId": pack_id,
                "title": title,
                "dailyUrl": f"{SITE_ORIGIN}/daily/{pack_id}/",
                "lessonAnchorUrl": f"{SITE_ORIGIN}{module_path}#{anchor}" if module_path and anchor else "",
            }
        )
    return found


def parse_glossary_terms(glossary_path: Path) -> list[dict[str, str]]:
    """Extract standardized EN -> UK terms from kube-dojo/src/content/docs/uk/glossary.md."""
    text = glossary_path.read_text(encoding="utf-8")
    terms: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith("|") or line.startswith("|---") or "English" in line:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) >= 2 and cells[0] and cells[1]:
            terms.append({"en": cells[0], "uk": cells[1]})
    return terms


def compile_payload(kube_dojo_dir: Path, labs_dir: Path) -> dict[str, Any]:
    daily_dir = kube_dojo_dir / "src/data/daily"
    docs_dir = kube_dojo_dir / "src/content/docs"
    glossary_path = docs_dir / "uk/glossary.md"

    if not docs_dir.is_dir():
        raise FileNotFoundError(f"Missing kube-dojo docs directory: {docs_dir}")
    if not labs_dir.is_dir():
        raise FileNotFoundError(f"Missing kubedojo-labs directory: {labs_dir}")

    # Index all Daily Dojo packs so cross-pack unit IDs resolve cleanly
    all_daily_packs = sorted(
        p for p in daily_dir.glob("*.ts") if p.name not in {"types.ts", "packs.ts", "registry.ts", "withdrawn.ts"}
    )

    # Aggregate repository counts for provenance banner
    total_labs = sum(1 for _ in labs_dir.glob("*/index.json"))
    k8s_labs = 0
    for idx_path in labs_dir.glob("*/index.json"):
        idx = json.loads(idx_path.read_text(encoding="utf-8"))
        if "kubernetes" in idx.get("backend", {}).get("imageid", ""):
            k8s_labs += 1

    compiled_incidents: list[dict[str, Any]] = []
    lab_cache: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}

    for spec in INCIDENT_SPECS:
        lab_id = spec["lab_id"]
        lab_dir = labs_dir / lab_id
        idx_path = lab_dir / "index.json"
        setup_path = lab_dir / "setup.sh"
        step_dir = lab_dir / f"step{spec['step_number']}"
        verify_path = step_dir / "verify.sh"
        solution_path = step_dir / "solution.sh"
        step_text_path = step_dir / "text.md"

        for required in (idx_path, setup_path, verify_path, solution_path, step_text_path):
            if not required.is_file():
                raise FileNotFoundError(f"Upstream lab artifact missing: {required}")

        if lab_id not in lab_cache:
            lab_cache[lab_id] = (
                json.loads(idx_path.read_text(encoding="utf-8")),
                parse_setup_manifests(setup_path),
            )
        lab_index, parsed_objects = lab_cache[lab_id]

        # Select only the upstream manifests belonging to this incident
        selected_objects: list[dict[str, Any]] = []
        for kind, ns, name in spec["target_objects"]:
            matched = [
                obj
                for obj in parsed_objects
                if obj.get("kind") == kind
                and obj.get("metadata", {}).get("namespace", "default") == ns
                and obj.get("metadata", {}).get("name") == name
            ]
            if not matched:
                raise ValueError(f"Object {kind}/{ns}/{name} not found in {setup_path}")
            selected_objects.append(matched[0])

        # Read lesson frontmatter (EN + UK)
        en_md = docs_dir / spec["lesson_en"]
        uk_md = docs_dir / spec["lesson_uk"]
        en_fm = parse_frontmatter(en_md)
        uk_fm = parse_frontmatter(uk_md)
        lab_fm = en_fm.get("lab") or {}
        if lab_fm.get("id") != lab_id:
            raise ValueError(f"Lesson {en_md} lab.id={lab_fm.get('id')} != expected {lab_id}")

        # Resolve Daily Dojo unit links from real .ts packs
        daily_links: list[dict[str, str]] = []
        primary_pack = daily_dir / f"{spec['daily_pack']}.ts"
        for uid in spec["daily_unit_ids"]:
            hits = parse_daily_units(primary_pack, [uid]) if primary_pack.is_file() else []
            if not hits:
                for p in all_daily_packs:
                    hits = parse_daily_units(p, [uid])
                    if hits:
                        break
            if not hits:
                raise ValueError(f"Daily Dojo unit id '{uid}' not found in {daily_dir}")
            daily_links.extend(hits)

        en_slug = str(en_fm.get("slug", "")).strip("/")
        uk_slug = str(uk_fm.get("slug", "")).strip("/")
        step_meta = lab_index["details"]["steps"][spec["step_number"] - 1]

        compiled_incidents.append(
            {
                "id": spec["id"],
                "labId": lab_id,
                "stepNumber": spec["step_number"],
                "upstreamStepTitle": step_meta["title"],
                "track": spec["track"],
                "failureFamily": spec["failure_family"],
                "estimatedMinutes": spec["estimated_minutes"],
                "titleUk": spec["title_uk"],
                "titleEn": spec["title_en"],
                "briefUk": spec["brief_uk"],
                "briefEn": spec["brief_en"],
                "hintsUk": spec["hints_uk"],
                "hintsEn": spec["hints_en"],
                "debriefUk": spec["debrief_uk"],
                "debriefEn": spec["debrief_en"],
                "quickCommands": spec["quick_commands"],
                "initialObjects": selected_objects,
                "runtimeHints": spec["runtime_hints"],
                "assertions": spec["assertions"],
                "upstreamVerifyScript": verify_path.read_text(encoding="utf-8").strip(),
                "upstreamSolutionScript": solution_path.read_text(encoding="utf-8").strip(),
                "lesson": {
                    "titleEn": en_fm.get("title", ""),
                    "titleUk": uk_fm.get("title", ""),
                    "urlEn": f"{SITE_ORIGIN}/{en_slug}/#{spec['lesson_anchor_en']}",
                    "urlUk": f"{SITE_ORIGIN}/{uk_slug}/#{spec['lesson_anchor_uk']}",
                    "killercodaUrl": lab_fm.get("url", ""),
                    "killercodaDuration": str(lab_fm.get("duration", "")),
                    "difficulty": str(lab_fm.get("difficulty", "intermediate")),
                },
                "dailyUnits": daily_links,
                "provenance": {
                    "setupSource": f"kubedojo-labs/{lab_id}/setup.sh",
                    "setupSha256": sha256_file(setup_path),
                    "verifySource": f"kubedojo-labs/{lab_id}/step{spec['step_number']}/verify.sh",
                    "verifySha256": sha256_file(verify_path),
                    "lessonEnSource": f"kube-dojo/src/content/docs/{spec['lesson_en']}",
                    "lessonUkSource": f"kube-dojo/src/content/docs/{spec['lesson_uk']}",
                },
            }
        )

    glossary_terms = parse_glossary_terms(glossary_path)
    return {
        "schema": SCHEMA_VERSION,
        "generatedFrom": {
            "kubeDojoRepo": "kube-dojo/kube-dojo.github.io",
            "labsRepo": "kube-dojo/kubedojo-labs",
            "totalLabsInRepo": total_labs,
            "k8sLabsInRepo": k8s_labs,
            "dailyPacksInRepo": len(all_daily_packs),
            "compiledIncidentCount": len(compiled_incidents),
            "glossaryTermCount": len(glossary_terms),
        },
        "storageKeys": {
            "kubesim": "kubedojo-kubesim-v1",
            "dailyState": "kubedojo-daily-v1",
            "dailyStats": "kubedojo-daily-stats-v1",
            "killercodaLabs": "kubedojo-labs",
        },
        "incidents": compiled_incidents,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile KubeSim real-data prototype JSON shards.")
    parser.add_argument(
        "--kube-dojo-dir",
        type=Path,
        default=REPO_ROOT_DEFAULT.parent / "kube-dojo",
        help="Path to local kube-dojo checkout",
    )
    parser.add_argument(
        "--labs-dir",
        type=Path,
        default=REPO_ROOT_DEFAULT.parent / "kubedojo-labs",
        help="Path to local kubedojo-labs checkout",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "data",
        help="Output directory for JSON and offline mirror",
    )
    args = parser.parse_args()

    payload = compile_payload(args.kube_dojo_dir, args.labs_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    json_path = args.out_dir / "incidents.json"
    json_text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    json_path.write_text(json_text, encoding="utf-8")

    mirror_path = args.out_dir / "offline-mirror.js"
    mirror_text = (
        "// Auto-generated offline fallback mirror of data/incidents.json for file:// usage.\n"
        "// Over HTTP, index.html fetches ./data/incidents.json directly.\n"
        f"window.__KUBESIM_OFFLINE_DATA__ = {json_text.strip()};\n"
    )
    mirror_path.write_text(mirror_text, encoding="utf-8")

    print(
        f"Compiled {payload['generatedFrom']['compiledIncidentCount']} incidents "
        f"(from {payload['generatedFrom']['k8sLabsInRepo']} k8s labs / "
        f"{payload['generatedFrom']['totalLabsInRepo']} total labs, "
        f"{payload['generatedFrom']['dailyPacksInRepo']} Daily Dojo packs) -> {json_path.name}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
