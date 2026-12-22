// Auto-generated offline fallback mirror of data/incidents.json for file:// usage.
// Over HTTP, index.html fetches ./data/incidents.json directly.
window.__KUBESIM_OFFLINE_DATA__ = {
  "schema": "kubesim.incidents.v1",
  "generatedFrom": {
    "kubeDojoRepo": "kube-dojo/kube-dojo.github.io",
    "labsRepo": "kube-dojo/kubedojo-labs",
    "totalLabsInRepo": 144,
    "k8sLabsInRepo": 97,
    "dailyPacksInRepo": 46,
    "compiledIncidentCount": 6,
    "glossaryTermCount": 86
  },
  "storageKeys": {
    "kubesim": "kubedojo-kubesim-v1",
    "dailyState": "kubedojo-daily-v1",
    "dailyStats": "kubedojo-daily-stats-v1",
    "killercodaLabs": "kubedojo-labs"
  },
  "incidents": [
    {
      "id": "cka-5.2-step1-crashloop",
      "labId": "cka-5.2-application-failures",
      "stepNumber": 1,
      "upstreamStepTitle": "Fix CrashLoopBackOff",
      "track": "CKA",
      "failureFamily": "CrashLoopBackOff",
      "estimatedMinutes": 3,
      "titleUk": "Виправити CrashLoopBackOff",
      "titleEn": "Fix CrashLoopBackOff",
      "briefUk": "Об'єкт Pod `crash-pod` у просторі імен `practice` повторно запускається зі статусом `CrashLoopBackOff`. Перевірте стан контейнера, журнали та події, визначте причину завершення з кодом 1 і замініть команду запуску так, щоб контейнер працював безперервно.",
      "briefEn": "Pod `crash-pod` in namespace `practice` is stuck in `CrashLoopBackOff`. Inspect its status, logs, and events to find why it exits with code 1, then fix its command so the container stays running.",
      "hintsUk": [
        "Почніть із `kubectl get pods -n practice` та `kubectl describe pod crash-pod -n practice`, щоб побачити розділи `Last State` та `Events`.",
        "Перегляньте журнали через `kubectl logs crash-pod -n practice` і зверніть увагу на поле `command` у маніфесті.",
        "Видаліть і створіть Pod заново із командою на кшталт `sleep 3600`, або змініть `command` у редакторі YAML та натисніть «Застосувати маніфест»."
      ],
      "hintsEn": [
        "Start with `kubectl get pods -n practice` and `kubectl describe pod crash-pod -n practice` to check `Last State` and `Events`.",
        "Inspect `kubectl logs crash-pod -n practice` and examine the container `command` in the manifest.",
        "Recreate the Pod with a long-running command such as `sleep 3600`, or edit `command` in the YAML editor and apply."
      ],
      "debriefUk": "Контейнер `app` завершувався негайно з кодом виходу 1 через команду `exit 1`. Kubernetes запускав його повторно із затримкою (`CrashLoopBackOff`). Після заміни команди на тривалий процес контейнер перейшов у стан `Running` (1/1).",
      "debriefEn": "Container `app` exited immediately with exit code 1 because of `exit 1`. Kubernetes applied restart backoff (`CrashLoopBackOff`). Replacing the command with a long-running process brought the Pod to `Running` (1/1).",
      "quickCommands": [
        "kubectl get pods -n practice",
        "kubectl describe pod crash-pod -n practice",
        "kubectl logs crash-pod -n practice",
        "kubectl get events -n practice"
      ],
      "initialObjects": [
        {
          "apiVersion": "v1",
          "kind": "Pod",
          "metadata": {
            "name": "crash-pod",
            "namespace": "practice"
          },
          "spec": {
            "containers": [
              {
                "name": "app",
                "image": "busybox:1.36",
                "command": [
                  "/bin/sh",
                  "-c",
                  "exit 1"
                ]
              }
            ]
          }
        }
      ],
      "runtimeHints": {
        "crash-pod": {
          "simulated_logs": "Starting worker process...\nFatal: command exited immediately with status 1\n"
        }
      },
      "assertions": [
        {
          "kind": "Pod",
          "namespace": "practice",
          "name": "crash-pod",
          "check": "phase_running",
          "label_uk": "Pod `crash-pod` у фазі `Running` (1/1 Ready)",
          "label_en": "Pod `crash-pod` is `Running` (1/1 Ready)"
        }
      ],
      "upstreamVerifyScript": "#!/bin/bash\nif id 'ubuntu' &>/dev/null; then USER_HOME='/home/ubuntu'; else USER_HOME='/root'; fi\n#!/bin/bash\n# Verify: crash-pod is Running\nfor i in $(seq 1 30); do\n  POD_STATUS=$(kubectl get pod crash-pod -n practice -o jsonpath='{.status.phase}' 2>/dev/null)\n  [ \"$POD_STATUS\" = \"Running\" ] && exit 0\n  sleep 2\ndone\nexit 1",
      "upstreamSolutionScript": "#!/bin/bash\nkubectl delete pod crash-pod -n practice --force --grace-period=0 2>/dev/null\nsleep 2\nkubectl run crash-pod --image=busybox:1.36 -n practice -- sleep 3600\nkubectl wait --for=condition=Ready pod/crash-pod -n practice --timeout=60s",
      "lesson": {
        "titleEn": "Module 5.2: Application Failures",
        "titleUk": "Модуль 5.2: Збої застосунків",
        "urlEn": "https://kube-dojo.github.io/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#diagnosing-crashloopbackoff-and-exit-evidence",
        "urlUk": "https://kube-dojo.github.io/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#діагностика-crashloopbackoff-та-доказів-завершення",
        "killercodaUrl": "https://killercoda.com/kubedojo/scenario/cka-5.2-application-failures",
        "killercodaDuration": "45-55 min",
        "difficulty": "intermediate"
      },
      "dailyUnits": [
        {
          "unitId": "cka-2-1-r2-phase-during-crash-loop",
          "packId": "cka-module-2.1",
          "title": "Phase Is Not the STATUS Column",
          "dailyUrl": "https://kube-dojo.github.io/daily/cka-module-2.1/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/k8s/cka/part2-workloads-scheduling/module-2.1-pods/#lifecycle-status-and-termination"
        },
        {
          "unitId": "cka-2-1-r2-pick-the-command",
          "packId": "cka-module-2.1",
          "title": "Pick a Command That Can Answer",
          "dailyUrl": "https://kube-dojo.github.io/daily/cka-module-2.1/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/k8s/cka/part2-workloads-scheduling/module-2.1-pods/#debugging-pods-from-symptom-to-evidence"
        }
      ],
      "provenance": {
        "setupSource": "kubedojo-labs/cka-5.2-application-failures/setup.sh",
        "setupSha256": "37c130673cc3bf42",
        "verifySource": "kubedojo-labs/cka-5.2-application-failures/step1/verify.sh",
        "verifySha256": "aed799cc877c2ac5",
        "lessonEnSource": "kube-dojo/src/content/docs/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lessonUkSource": "kube-dojo/src/content/docs/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md"
      }
    },
    {
      "id": "cka-5.2-step2-imagepull",
      "labId": "cka-5.2-application-failures",
      "stepNumber": 2,
      "upstreamStepTitle": "Fix ImagePullBackOff",
      "track": "CKA",
      "failureFamily": "ImagePullBackOff",
      "estimatedMinutes": 3,
      "titleUk": "Виправити ImagePullBackOff",
      "titleEn": "Fix ImagePullBackOff",
      "briefUk": "Об'єкт Pod `image-pod` у просторі імен `practice` не може стартувати через помилку завантаження образу. Перевірте події kubelet, визначте хибний тег образу та замініть його на чинний образ `nginx:1.25`.",
      "briefEn": "Pod `image-pod` in namespace `practice` cannot start because the container image fails to pull. Inspect kubelet events to spot the bad tag, then update it to a valid image (`nginx:1.25`).",
      "hintsUk": [
        "Виконайте `kubectl describe pod image-pod -n practice` і знайдіть повідомлення `Failed to pull image` у розділі `Events`.",
        "Тег `nginx:v999.999` відсутній у реєстрі. Журнали контейнера тут порожні, бо контейнер ще жодного разу не запускався.",
        "Замініть поле `image` на `nginx:1.25` у редакторі YAML або виконайте `kubectl delete pod image-pod -n practice` та `kubectl run image-pod --image=nginx:1.25 -n practice`."
      ],
      "hintsEn": [
        "Run `kubectl describe pod image-pod -n practice` and look for `Failed to pull image` in `Events`.",
        "Tag `nginx:v999.999` does not exist in the registry. Container logs are empty because the process never started.",
        "Change `image` to `nginx:1.25` in the YAML editor, or delete and recreate the Pod with `kubectl run image-pod --image=nginx:1.25 -n practice`."
      ],
      "debriefUk": "Помилка виникла ще на етапі підготовки контейнера: kubelet не зміг завантажити образ із хибним тегом `nginx:v999.999`. Заміна на чинний тег `nginx:1.25` дозволила образу завантажитися й запустити контейнер.",
      "debriefEn": "The failure happened during container preparation: kubelet could not pull the invalid tag `nginx:v999.999`. Switching to `nginx:1.25` allowed the image pull and container startup to succeed.",
      "quickCommands": [
        "kubectl get pods -n practice",
        "kubectl describe pod image-pod -n practice",
        "kubectl get events -n practice"
      ],
      "initialObjects": [
        {
          "apiVersion": "v1",
          "kind": "Pod",
          "metadata": {
            "name": "image-pod",
            "namespace": "practice"
          },
          "spec": {
            "containers": [
              {
                "name": "image-pod",
                "image": "nginx:v999.999"
              }
            ]
          }
        }
      ],
      "runtimeHints": {
        "image-pod": {
          "valid_images": [
            "nginx:1.25",
            "nginx:1.26",
            "nginx:1.27",
            "nginx:latest",
            "nginx:alpine",
            "nginx"
          ]
        }
      },
      "assertions": [
        {
          "kind": "Pod",
          "namespace": "practice",
          "name": "image-pod",
          "check": "phase_running",
          "label_uk": "Pod `image-pod` завантажив образ і працює (`Running`)",
          "label_en": "Pod `image-pod` pulled a valid image and is `Running`"
        }
      ],
      "upstreamVerifyScript": "#!/bin/bash\nif id 'ubuntu' &>/dev/null; then USER_HOME='/home/ubuntu'; else USER_HOME='/root'; fi\n#!/bin/bash\n# Verify: image-pod is Running\nfor i in $(seq 1 30); do\n  POD_STATUS=$(kubectl get pod image-pod -n practice -o jsonpath='{.status.phase}' 2>/dev/null)\n  [ \"$POD_STATUS\" = \"Running\" ] && exit 0\n  sleep 2\ndone\nexit 1",
      "upstreamSolutionScript": "#!/bin/bash\nkubectl delete pod image-pod -n practice --force --grace-period=0 2>/dev/null\nsleep 2\nkubectl run image-pod --image=nginx:1.25 -n practice\nkubectl wait --for=condition=Ready pod/image-pod -n practice --timeout=60s",
      "lesson": {
        "titleEn": "Module 5.2: Application Failures",
        "titleUk": "Модуль 5.2: Збої застосунків",
        "urlEn": "https://kube-dojo.github.io/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#fixing-image-and-registry-failures",
        "urlUk": "https://kube-dojo.github.io/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#виправлення-збоїв-образів-і-реєстру",
        "killercodaUrl": "https://killercoda.com/kubedojo/scenario/cka-5.2-application-failures",
        "killercodaDuration": "45-55 min",
        "difficulty": "intermediate"
      },
      "dailyUnits": [
        {
          "unitId": "cka-2-1-r2-pick-the-command",
          "packId": "cka-module-2.1",
          "title": "Pick a Command That Can Answer",
          "dailyUrl": "https://kube-dojo.github.io/daily/cka-module-2.1/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/k8s/cka/part2-workloads-scheduling/module-2.1-pods/#debugging-pods-from-symptom-to-evidence"
        }
      ],
      "provenance": {
        "setupSource": "kubedojo-labs/cka-5.2-application-failures/setup.sh",
        "setupSha256": "37c130673cc3bf42",
        "verifySource": "kubedojo-labs/cka-5.2-application-failures/step2/verify.sh",
        "verifySha256": "a601a08b4fbaaf27",
        "lessonEnSource": "kube-dojo/src/content/docs/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lessonUkSource": "kube-dojo/src/content/docs/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md"
      }
    },
    {
      "id": "cka-5.2-step3-oomkilled",
      "labId": "cka-5.2-application-failures",
      "stepNumber": 3,
      "upstreamStepTitle": "Fix OOMKilled",
      "track": "CKA",
      "failureFamily": "OOMKilled",
      "estimatedMinutes": 4,
      "titleUk": "Виправити OOMKilled (ліміт пам'яті)",
      "titleEn": "Fix OOMKilled (Memory Limit)",
      "briefUk": "Об'єкт Pod `oom-pod` у просторі імен `practice` постійно завершується ядром із причиною `OOMKilled` (код 137). З'ясуйте, скільки пам'яті намагається виділити процес `stress`, порівняйте це з поточним лімітом і збільште ліміт пам'яті до достатнього рівня (`256Mi`).",
      "briefEn": "Pod `oom-pod` in namespace `practice` is repeatedly terminated with `OOMKilled` (exit code 137). Check how much memory the `stress` process allocates versus its current memory limit, then raise the memory limit to at least `256Mi`.",
      "hintsUk": [
        "Перевірте `kubectl describe pod oom-pod -n practice`: у розділі `Last State` видно `Reason: OOMKilled` та `Exit Code: 137`.",
        "Порівняйте аргументи контейнера (`--vm-bytes 200M`) із поточним обмеженням `resources.limits.memory: 50Mi`.",
        "У редакторі YAML збільште `limits.memory` і `requests.memory` до `256Mi`, потім застосуйте маніфест."
      ],
      "hintsEn": [
        "Run `kubectl describe pod oom-pod -n practice` and look for `Reason: OOMKilled` and `Exit Code: 137` under `Last State`.",
        "Compare container args (`--vm-bytes 200M`) against `resources.limits.memory: 50Mi`.",
        "In the YAML editor, raise `limits.memory` and `requests.memory` to `256Mi`, then apply the manifest."
      ],
      "debriefUk": "Процес `stress` запитував 200 MiB пам'яті, тоді як контейнер мав жорсткий ліміт `50Mi`. Ядро завершило процес сигналом SIGKILL (код 137 — `OOMKilled`). Збільшення ліміту вище за 200 MiB (до `256Mi`) стабілізувало роботу контейнера.",
      "debriefEn": "The `stress` workload allocated 200 MiB while the container memory limit was `50Mi`, triggering SIGKILL (exit code 137, `OOMKilled`). Raising the limit above 200 MiB (to `256Mi`) keeps the Pod running.",
      "quickCommands": [
        "kubectl get pods -n practice",
        "kubectl describe pod oom-pod -n practice",
        "kubectl logs oom-pod -n practice --previous"
      ],
      "initialObjects": [
        {
          "apiVersion": "v1",
          "kind": "Pod",
          "metadata": {
            "name": "oom-pod",
            "namespace": "practice"
          },
          "spec": {
            "containers": [
              {
                "name": "stress",
                "image": "polinux/stress:latest",
                "command": [
                  "stress"
                ],
                "args": [
                  "--vm",
                  "1",
                  "--vm-bytes",
                  "200M",
                  "--vm-hang",
                  "1"
                ],
                "resources": {
                  "limits": {
                    "memory": "50Mi"
                  },
                  "requests": {
                    "memory": "50Mi"
                  }
                }
              }
            ]
          }
        }
      ],
      "runtimeHints": {
        "oom-pod": {
          "required_memory_mi": 200,
          "simulated_logs": "stress: info: [1] dispatching hogs: 0 cpu, 0 io, 1 vm, 0 hdd\nstress: FAIL: [7] (415) <-- worker 7 got signal 9 (Killed)\n"
        }
      },
      "assertions": [
        {
          "kind": "Pod",
          "namespace": "practice",
          "name": "oom-pod",
          "check": "phase_running",
          "label_uk": "Pod `oom-pod` працює без `OOMKilled` (`Running` 1/1)",
          "label_en": "Pod `oom-pod` is `Running` without `OOMKilled`"
        },
        {
          "kind": "Pod",
          "namespace": "practice",
          "name": "oom-pod",
          "check": "memory_limit_min_mi",
          "min_mi": 200,
          "label_uk": "Ліміт пам'яті контейнера `stress` достатній (>= 200Mi)",
          "label_en": "Memory limit for `stress` is sufficient (>= 200Mi)"
        }
      ],
      "upstreamVerifyScript": "#!/bin/bash\nif id 'ubuntu' &>/dev/null; then USER_HOME='/home/ubuntu'; else USER_HOME='/root'; fi\n#!/bin/bash\n# Verify: oom-pod is Running with adequate memory\nfor i in $(seq 1 30); do\n  POD_STATUS=$(kubectl get pod oom-pod -n practice -o jsonpath='{.status.phase}' 2>/dev/null)\n  [ \"$POD_STATUS\" = \"Running\" ] && exit 0\n  sleep 2\ndone\nexit 1",
      "upstreamSolutionScript": "#!/bin/bash\nkubectl delete pod oom-pod -n practice --force --grace-period=0 2>/dev/null\nsleep 2\ncat <<'EOF' | kubectl apply -f -\napiVersion: v1\nkind: Pod\nmetadata:\n  name: oom-pod\n  namespace: practice\nspec:\n  containers:\n  - name: stress\n    image: polinux/stress:latest\n    command: [\"stress\"]\n    args: [\"--vm\", \"1\", \"--vm-bytes\", \"200M\", \"--vm-hang\", \"1\"]\n    resources:\n      limits:\n        memory: \"256Mi\"\n      requests:\n        memory: \"256Mi\"\nEOF\n# Wait for pod to be running\nkubectl wait --for=condition=Ready pod/oom-pod -n practice --timeout=120s 2>/dev/null || true\nkubectl get pod oom-pod -n practice",
      "lesson": {
        "titleEn": "Module 5.2: Application Failures",
        "titleUk": "Модуль 5.2: Збої застосунків",
        "urlEn": "https://kube-dojo.github.io/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#diagnosing-crashloopbackoff-and-exit-evidence",
        "urlUk": "https://kube-dojo.github.io/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#діагностика-crashloopbackoff-та-доказів-завершення",
        "killercodaUrl": "https://killercoda.com/kubedojo/scenario/cka-5.2-application-failures",
        "killercodaDuration": "45-55 min",
        "difficulty": "intermediate"
      },
      "dailyUnits": [
        {
          "unitId": "cka-2-1-r2-requests-and-limits",
          "packId": "cka-module-2.1",
          "title": "Requests Place the Pod, Limits Bound It",
          "dailyUrl": "https://kube-dojo.github.io/daily/cka-module-2.1/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/k8s/cka/part2-workloads-scheduling/module-2.1-pods/#creating-pods-quickly-without-losing-control"
        }
      ],
      "provenance": {
        "setupSource": "kubedojo-labs/cka-5.2-application-failures/setup.sh",
        "setupSha256": "37c130673cc3bf42",
        "verifySource": "kubedojo-labs/cka-5.2-application-failures/step3/verify.sh",
        "verifySha256": "29a150b6828d71d4",
        "lessonEnSource": "kube-dojo/src/content/docs/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lessonUkSource": "kube-dojo/src/content/docs/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md"
      }
    },
    {
      "id": "cka-5.2-step4-readiness",
      "labId": "cka-5.2-application-failures",
      "stepNumber": 4,
      "upstreamStepTitle": "Fix failing readiness probe",
      "track": "CKA",
      "failureFamily": "Readiness Probe",
      "estimatedMinutes": 4,
      "titleUk": "Pod у стані Running, але не Ready (порожній Service)",
      "titleEn": "Pod Running but Not Ready (Empty Service Endpoints)",
      "briefUk": "Об'єкт Pod `readiness-pod` у просторі імен `practice` має фазу `Running`, але показує `0/1` готовності, а сервіс `readiness-svc` не має жодної кінцевої адреси в `Endpoints`. Перевірте пробу готовності (`readinessProbe`) і виправте порт перевірки так, щоб сервіс отримав готовий контейнер.",
      "briefEn": "Pod `readiness-pod` in namespace `practice` is `Running` with `0/1` Ready, and `readiness-svc` has no `Endpoints`. Inspect the readiness probe and fix its port so the Pod becomes Ready and joins the Service.",
      "hintsUk": [
        "Перевірте `kubectl get pods -n practice` та `kubectl get endpoints readiness-svc -n practice` — побачите `0/1 Running` і порожній список адрес.",
        "Виконайте `kubectl describe pod readiness-pod -n practice`: проба `readinessProbe` звертається до порту `8080`, тоді як `nginx` слухає на порту `80`.",
        "Змініть `readinessProbe.httpGet.port` з `8080` на `80` у редакторі YAML і застосуйте маніфест."
      ],
      "hintsEn": [
        "Check `kubectl get pods -n practice` and `kubectl get endpoints readiness-svc -n practice` — you will see `0/1 Running` and `<none>` endpoints.",
        "Run `kubectl describe pod readiness-pod -n practice`: `readinessProbe` checks port `8080`, while `nginx` listens on port `80`.",
        "Change `readinessProbe.httpGet.port` from `8080` to `80` in the YAML editor and apply."
      ],
      "debriefUk": "Фаза `Running` означає лише те, що контейнер запущено, але не доводить його готовності приймати трафік. Поки `readinessProbe` зазнавала невдачі на порту `8080`, контролер не додавав IP-адресу Pod до `Endpoints` сервісу `readiness-svc`. Виправлення порту на `80` перевело Pod у `1/1 Ready` і миттєво відновило маршрутизацію.",
      "debriefEn": "Phase `Running` only means the container process started; it does not mean the Pod is Ready for traffic. Because `readinessProbe` hit port `8080` instead of `80`, Kubernetes kept the Pod IP out of `readiness-svc` endpoints.",
      "quickCommands": [
        "kubectl get pods -n practice",
        "kubectl get endpoints readiness-svc -n practice",
        "kubectl describe pod readiness-pod -n practice"
      ],
      "initialObjects": [
        {
          "apiVersion": "v1",
          "kind": "Pod",
          "metadata": {
            "name": "readiness-pod",
            "namespace": "practice",
            "labels": {
              "app": "readiness-test"
            }
          },
          "spec": {
            "containers": [
              {
                "name": "nginx",
                "image": "nginx:1.25",
                "ports": [
                  {
                    "containerPort": 80
                  }
                ],
                "readinessProbe": {
                  "httpGet": {
                    "path": "/",
                    "port": 8080
                  },
                  "initialDelaySeconds": 5,
                  "periodSeconds": 5
                }
              }
            ]
          }
        },
        {
          "apiVersion": "v1",
          "kind": "Service",
          "metadata": {
            "name": "readiness-svc",
            "namespace": "practice"
          },
          "spec": {
            "selector": {
              "app": "readiness-test"
            },
            "ports": [
              {
                "port": 80,
                "targetPort": 80
              }
            ]
          }
        }
      ],
      "runtimeHints": {
        "readiness-pod": {
          "listening_port": 80,
          "simulated_logs": "nginx/1.25.5 ready — listening on 0.0.0.0:80\n"
        }
      },
      "assertions": [
        {
          "kind": "Pod",
          "namespace": "practice",
          "name": "readiness-pod",
          "check": "condition_ready_true",
          "label_uk": "Умова `Ready` для `readiness-pod` дорівнює `True` (1/1)",
          "label_en": "`readiness-pod` condition `Ready` is `True` (1/1)"
        },
        {
          "kind": "Service",
          "namespace": "practice",
          "name": "readiness-svc",
          "check": "has_endpoints",
          "label_uk": "Сервіс `readiness-svc` має готову адресу в `Endpoints`",
          "label_en": "Service `readiness-svc` has a ready address in `Endpoints`"
        }
      ],
      "upstreamVerifyScript": "#!/bin/bash\nif id 'ubuntu' &>/dev/null; then USER_HOME='/home/ubuntu'; else USER_HOME='/root'; fi\n#!/bin/bash\n# Verify: readiness-pod is Ready and service has endpoints\nfor i in $(seq 1 30); do\n  READY=$(kubectl get pod readiness-pod -n practice -o jsonpath='{.status.conditions[?(@.type==\"Ready\")].status}' 2>/dev/null)\n  ENDPOINTS=$(kubectl get endpoints readiness-svc -n practice -o jsonpath='{.subsets[0].addresses[0].ip}' 2>/dev/null)\n  [ \"$READY\" = \"True\" ] && [ -n \"$ENDPOINTS\" ] && exit 0\n  sleep 2\ndone\nexit 1",
      "upstreamSolutionScript": "#!/bin/bash\nkubectl delete pod readiness-pod -n practice --force --grace-period=0 2>/dev/null\nsleep 2\ncat <<'EOF' | kubectl apply -f -\napiVersion: v1\nkind: Pod\nmetadata:\n  name: readiness-pod\n  namespace: practice\n  labels:\n    app: readiness-test\nspec:\n  containers:\n  - name: nginx\n    image: nginx:1.25\n    ports:\n    - containerPort: 80\n    readinessProbe:\n      httpGet:\n        path: /\n        port: 80\n      initialDelaySeconds: 5\n      periodSeconds: 5\nEOF\nkubectl wait --for=condition=Ready pod/readiness-pod -n practice --timeout=60s\nkubectl get endpoints readiness-svc -n practice",
      "lesson": {
        "titleEn": "Module 5.2: Application Failures",
        "titleUk": "Модуль 5.2: Збої застосунків",
        "urlEn": "https://kube-dojo.github.io/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#readiness-liveness-and-probe-caused-failures",
        "urlUk": "https://kube-dojo.github.io/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures/#готовність-життєздатність-та-збої-спричинені-пробами",
        "killercodaUrl": "https://killercoda.com/kubedojo/scenario/cka-5.2-application-failures",
        "killercodaDuration": "45-55 min",
        "difficulty": "intermediate"
      },
      "dailyUnits": [
        {
          "unitId": "k8s-basics-1-3-r1-running-is-not-ready",
          "packId": "kubernetes-basics-module-1.3",
          "title": "Running Is Not the Same as Ready",
          "dailyUrl": "https://kube-dojo.github.io/daily/kubernetes-basics-module-1.3/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.3-pods/#lifecycle-conditions-and-health-signals"
        },
        {
          "unitId": "cka-2-1-r2-probe-consequences",
          "packId": "cka-module-2.1",
          "title": "Choose a Probe by What Failure Does",
          "dailyUrl": "https://kube-dojo.github.io/daily/cka-module-2.1/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/k8s/cka/part2-workloads-scheduling/module-2.1-pods/#probes-readiness-and-runtime-health"
        }
      ],
      "provenance": {
        "setupSource": "kubedojo-labs/cka-5.2-application-failures/setup.sh",
        "setupSha256": "37c130673cc3bf42",
        "verifySource": "kubedojo-labs/cka-5.2-application-failures/step4/verify.sh",
        "verifySha256": "967f4990fb5d5831",
        "lessonEnSource": "kube-dojo/src/content/docs/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md",
        "lessonUkSource": "kube-dojo/src/content/docs/uk/k8s/cka/part5-troubleshooting/module-5.2-application-failures.md"
      }
    },
    {
      "id": "cka-5.6-step1-selector",
      "labId": "cka-5.6-services",
      "stepNumber": 1,
      "upstreamStepTitle": "Fix missing endpoints",
      "track": "CKA",
      "failureFamily": "Service / Selector",
      "estimatedMinutes": 3,
      "titleUk": "Сервіс без Endpoints (невідповідність селектора)",
      "titleEn": "Service Without Endpoints (Selector Mismatch)",
      "briefUk": "Об'єкт Pod `api-server` у просторі імен `practice` здоровий (`1/1 Ready`), але запити до сервісу `api-svc` не доходять. Перевірте `Endpoints`, порівняйте селектор сервісу з мітками Pod і виправте селектор.",
      "briefEn": "Pod `api-server` in namespace `practice` is healthy (`1/1 Ready`), yet traffic to `api-svc` fails. Check `Endpoints`, compare the Service selector with the Pod labels, and fix the selector.",
      "hintsUk": [
        "Виконайте `kubectl get endpoints api-svc -n practice` — список адрес порожній (`<none>`).",
        "Порівняйте `kubectl describe svc api-svc -n practice` та `kubectl get pod api-server -n practice --show-labels`: сервіс шукає `version=v1`, а Pod має мітку `version=v2`.",
        "Виконайте `kubectl patch svc api-svc -n practice -p '{\"spec\":{\"selector\":{\"app\":\"api\",\"version\":\"v2\"}}}'` або виправте `version: v2` у редакторі YAML."
      ],
      "hintsEn": [
        "Run `kubectl get endpoints api-svc -n practice` — endpoints are empty (`<none>`).",
        "Compare `kubectl describe svc api-svc -n practice` with `kubectl get pod api-server -n practice --show-labels`: Service selects `version=v1`, while the Pod carries `version=v2`.",
        "Run `kubectl patch svc api-svc -n practice -p '{\"spec\":{\"selector\":{\"app\":\"api\",\"version\":\"v2\"}}}'` or change `version: v2` in the YAML editor."
      ],
      "debriefUk": "Селектор сервісу вимагає точного збігу кожної пари «ключ: значення». Через розбіжність `version: v1` проти `version: v2` контролер залишив `Endpoints` порожніми. Після узгодження селектора сервіс одразу отримав адресу `api-server`.",
      "debriefEn": "A Service selector requires every label pair to match. Because `version: v1` did not match the Pod's `version: v2`, `api-svc` had zero endpoints until the selector was updated.",
      "quickCommands": [
        "kubectl get endpoints api-svc -n practice",
        "kubectl describe svc api-svc -n practice",
        "kubectl get pods -n practice --show-labels"
      ],
      "initialObjects": [
        {
          "apiVersion": "v1",
          "kind": "Pod",
          "metadata": {
            "name": "api-server",
            "namespace": "practice",
            "labels": {
              "app": "api",
              "version": "v2"
            }
          },
          "spec": {
            "containers": [
              {
                "name": "api-server",
                "image": "nginx:1.25",
                "ports": [
                  {
                    "containerPort": 80
                  }
                ]
              }
            ]
          }
        },
        {
          "apiVersion": "v1",
          "kind": "Service",
          "metadata": {
            "name": "api-svc",
            "namespace": "practice"
          },
          "spec": {
            "selector": {
              "app": "api",
              "version": "v1"
            },
            "ports": [
              {
                "port": 80,
                "targetPort": 80
              }
            ]
          }
        }
      ],
      "runtimeHints": {
        "api-server": {
          "listening_port": 80,
          "simulated_logs": "nginx/1.25.5 listening on 0.0.0.0:80 (api v2)\n"
        }
      },
      "assertions": [
        {
          "kind": "Service",
          "namespace": "practice",
          "name": "api-svc",
          "check": "has_endpoints",
          "label_uk": "Сервіс `api-svc` має щонайменше одну адресу в `Endpoints`",
          "label_en": "Service `api-svc` has at least one ready address in `Endpoints`"
        }
      ],
      "upstreamVerifyScript": "#!/bin/bash\nif id 'ubuntu' &>/dev/null; then USER_HOME='/home/ubuntu'; else USER_HOME='/root'; fi\n#!/bin/bash\n# Verify: api-svc has endpoints\nENDPOINTS=$(kubectl get endpoints api-svc -n practice -o jsonpath='{.subsets[0].addresses[0].ip}' 2>/dev/null)\n[ -n \"$ENDPOINTS\" ] && exit 0 || exit 1",
      "upstreamSolutionScript": "#!/bin/bash\nkubectl patch svc api-svc -n practice -p '{\"spec\":{\"selector\":{\"app\":\"api\",\"version\":\"v2\"}}}'\nsleep 3\nkubectl get endpoints api-svc -n practice",
      "lesson": {
        "titleEn": "Module 5.6: Service Troubleshooting",
        "titleUk": "Модуль 5.6: Усунення несправностей Сервісів",
        "urlEn": "https://kube-dojo.github.io/k8s/cka/part5-troubleshooting/module-5.6-services/#part-2-diagnose-clusterip-from-endpoints-backward",
        "urlUk": "https://kube-dojo.github.io/uk/k8s/cka/part5-troubleshooting/module-5.6-services/#частина-2-діагностуйте-clusterip-рухаючись-назад-від-endpoints",
        "killercodaUrl": "https://killercoda.com/kubedojo/scenario/cka-5.6-services",
        "killercodaDuration": "45 min",
        "difficulty": "intermediate"
      },
      "dailyUnits": [
        {
          "unitId": "k8s-basics-1-5-r2-every-pair-must-match",
          "packId": "kubernetes-basics-module-1.5",
          "title": "Every Label Pair Must Match",
          "dailyUrl": "https://kube-dojo.github.io/daily/kubernetes-basics-module-1.5/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.5-services/#creating-services"
        }
      ],
      "provenance": {
        "setupSource": "kubedojo-labs/cka-5.6-services/setup.sh",
        "setupSha256": "a9e2688bcb1e6bc1",
        "verifySource": "kubedojo-labs/cka-5.6-services/step1/verify.sh",
        "verifySha256": "ab93cc12b5ab8777",
        "lessonEnSource": "kube-dojo/src/content/docs/k8s/cka/part5-troubleshooting/module-5.6-services.md",
        "lessonUkSource": "kube-dojo/src/content/docs/uk/k8s/cka/part5-troubleshooting/module-5.6-services.md"
      }
    },
    {
      "id": "cka-5.6-step2-targetport",
      "labId": "cka-5.6-services",
      "stepNumber": 2,
      "upstreamStepTitle": "Fix port mismatch",
      "track": "CKA",
      "failureFamily": "Service / targetPort",
      "estimatedMinutes": 3,
      "titleUk": "Невідповідність порту targetPort у Сервісі",
      "titleEn": "Service targetPort Mismatch",
      "briefUk": "Сервіс `web-svc` у просторі імен `practice` має готову адресу в `Endpoints`, але HTTP-запит повертає відмову з'єднання (`Connection refused`). Перевірте, на якому порту реально слухає контейнер `web-app`, та узгодьте `targetPort` сервісу `web-svc`.",
      "briefEn": "Service `web-svc` in namespace `practice` has ready `Endpoints`, yet requests fail with `Connection refused`. Check which port container `web-app` actually listens on, then fix `web-svc`'s `targetPort`.",
      "hintsUk": [
        "Перевірте `kubectl get endpoints web-svc -n practice` (побачите `:8080`) і протестуйте запит командою `kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc`.",
        "Порівняйте порт у `kubectl describe svc web-svc -n practice` (`TargetPort: 8080`) із портом у `kubectl describe pod web-app -n practice` (`Port: 80/TCP`).",
        "Змініть `targetPort` на `80` через `kubectl patch svc web-svc -n practice --type='json' -p='[{\"op\":\"replace\",\"path\":\"/spec/ports/0/targetPort\",\"value\":80}]'` або в редакторі YAML."
      ],
      "hintsEn": [
        "Check `kubectl get endpoints web-svc -n practice` (shows `:8080`) and test connectivity with `kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc`.",
        "Compare `kubectl describe svc web-svc -n practice` (`TargetPort: 8080`) against `kubectl describe pod web-app -n practice` (`Port: 80/TCP`).",
        "Patch `targetPort` to `80` with `kubectl patch svc web-svc -n practice --type='json' -p='[{\"op\":\"replace\",\"path\":\"/spec/ports/0/targetPort\",\"value\":80}]'` or edit the YAML manifest."
      ],
      "debriefUk": "Наявність записів у `Endpoints` доводить лише збіг селектора та готовність Pod, але не гарантує, що процес слухає саме на `targetPort`. Сервіс скеровував трафік на порт `8080`, тоді як `nginx` слухав на порту `80`. Виправлення `targetPort: 80` відновило зв'язок.",
      "debriefEn": "Populated `Endpoints` only proves selector and readiness alignment, not that the container listens on `targetPort`. Updating `targetPort` from `8080` to `80` aligns the Service with `nginx`.",
      "quickCommands": [
        "kubectl get endpoints web-svc -n practice",
        "kubectl describe svc web-svc -n practice",
        "kubectl describe pod web-app -n practice",
        "kubectl run test --image=curlimages/curl --rm -it --restart=Never -n practice -- curl -s http://web-svc"
      ],
      "initialObjects": [
        {
          "apiVersion": "v1",
          "kind": "Pod",
          "metadata": {
            "name": "web-app",
            "namespace": "practice",
            "labels": {
              "app": "web-app"
            }
          },
          "spec": {
            "containers": [
              {
                "name": "web-app",
                "image": "nginx:1.25",
                "ports": [
                  {
                    "containerPort": 80
                  }
                ]
              }
            ]
          }
        },
        {
          "apiVersion": "v1",
          "kind": "Service",
          "metadata": {
            "name": "web-svc",
            "namespace": "practice"
          },
          "spec": {
            "selector": {
              "app": "web-app"
            },
            "ports": [
              {
                "port": 80,
                "targetPort": 8080
              }
            ]
          }
        }
      ],
      "runtimeHints": {
        "web-app": {
          "listening_port": 80,
          "simulated_logs": "nginx/1.25.5 listening on 0.0.0.0:80 (web-app)\n"
        }
      },
      "assertions": [
        {
          "kind": "Service",
          "namespace": "practice",
          "name": "web-svc",
          "check": "target_port_equals",
          "port": 80,
          "label_uk": "`spec.ports[0].targetPort` сервісу `web-svc` дорівнює `80`",
          "label_en": "`web-svc` `spec.ports[0].targetPort` equals `80`"
        },
        {
          "kind": "Service",
          "namespace": "practice",
          "name": "web-svc",
          "check": "traffic_reachable",
          "label_uk": "Трафік до `http://web-svc` доходить до контейнера `web-app`",
          "label_en": "Traffic to `http://web-svc` reaches container `web-app`"
        }
      ],
      "upstreamVerifyScript": "#!/bin/bash\nif id 'ubuntu' &>/dev/null; then USER_HOME='/home/ubuntu'; else USER_HOME='/root'; fi\n#!/bin/bash\n# Verify: web-svc targetPort is 80\nTARGET_PORT=$(kubectl get svc web-svc -n practice -o jsonpath='{.spec.ports[0].targetPort}' 2>/dev/null)\n[ \"$TARGET_PORT\" = \"80\" ] && exit 0 || exit 1",
      "upstreamSolutionScript": "#!/bin/bash\nkubectl patch svc web-svc -n practice --type='json' -p='[{\"op\":\"replace\",\"path\":\"/spec/ports/0/targetPort\",\"value\":80}]'\nsleep 2\nkubectl get svc web-svc -n practice",
      "lesson": {
        "titleEn": "Module 5.6: Service Troubleshooting",
        "titleUk": "Модуль 5.6: Усунення несправностей Сервісів",
        "urlEn": "https://kube-dojo.github.io/k8s/cka/part5-troubleshooting/module-5.6-services/#part-2-diagnose-clusterip-from-endpoints-backward",
        "urlUk": "https://kube-dojo.github.io/uk/k8s/cka/part5-troubleshooting/module-5.6-services/#частина-2-діагностуйте-clusterip-рухаючись-назад-від-endpoints",
        "killercodaUrl": "https://killercoda.com/kubedojo/scenario/cka-5.6-services",
        "killercodaDuration": "45 min",
        "difficulty": "intermediate"
      },
      "dailyUnits": [
        {
          "unitId": "k8s-basics-1-5-r2-client-port-backend-port",
          "packId": "kubernetes-basics-module-1.5",
          "title": "Client Port, Backend Port",
          "dailyUrl": "https://kube-dojo.github.io/daily/kubernetes-basics-module-1.5/",
          "lessonAnchorUrl": "https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.5-services/#creating-services"
        }
      ],
      "provenance": {
        "setupSource": "kubedojo-labs/cka-5.6-services/setup.sh",
        "setupSha256": "a9e2688bcb1e6bc1",
        "verifySource": "kubedojo-labs/cka-5.6-services/step2/verify.sh",
        "verifySha256": "deccde0f97660ad4",
        "lessonEnSource": "kube-dojo/src/content/docs/k8s/cka/part5-troubleshooting/module-5.6-services.md",
        "lessonUkSource": "kube-dojo/src/content/docs/uk/k8s/cka/part5-troubleshooting/module-5.6-services.md"
      }
    }
  ]
};
