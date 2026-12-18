#!/usr/bin/env bash
# Claude Code statusline — learn-ukrainian project.
#
# Reads Claude Code status JSON from stdin and renders:
#   [MODEL] [ctx: UK/BK (N%)] cwd-basename [wt:worktree-name] (branch*)
#   [effort: level] [think] [5h: N%] [7d: N%] [$cost]
#
# Segments:
#   [MODEL]        .model.display_name, omitted if missing
#   [ctx: UK/BK (N%)] context window — placed immediately after MODEL so
#                    usage is the first thing visible on the line. Bold +
#                    color-coded: green<50, yellow 50-79, red 80+.
#                    U=used Ktokens, B=budget Ktokens, N=percent used.
#                    Used tokens prefer official Claude Code fields:
#                      1) .context_window.total_input_tokens;
#                      2) input/cache fields inside .context_window.current_usage;
#                      3) legacy direct token keys;
#                      4) latest assistant input/cache usage from transcript JSONL.
#                    Output tokens are never added to current-context usage.
#                    Capacity prefers .context_window.context_window_size, then
#                    the canonical per-session record. There is no universal 1M
#                    or auto-compaction fallback; unknown capacity stays hidden.
#                    Percentage prefers used/budget whenever both are positive
#                    integers so Claude Code's auto-compact used_percentage is
#                    never misread as a share of a 1M model window.
#   [post-compact: XK] first main-session post-compaction assistant request
#                    input/cache size after the latest compact_boundary; hidden
#                    when no compaction or post-compaction request occurred.
#   cwd-basename   basename(.workspace.current_dir), pwd fallback
#   [wt:...]       basename(.workspace.git_worktree), omitted if not in a worktree
#   (branch*)      git branch (--no-optional-locks, subsecond) + `*` if dirty
#   [effort: ...]  .effort.level — low/medium default, high/xhigh bold,
#                    max red. Omitted for pre-2.1.119 clients.
#   [think]        .thinking.enabled — emitted only when true. Omitted for
#                    pre-2.1.119 clients.
#   [acct: A/B]    CLAUDE_CONFIG_DIR, matched to the default directory or the
#                    registered B directory; unknown directories are omitted.
#   [5h: N% left]  .rate_limits.five_hour.used_percentage — remaining budget,
#                    yellow below 40%, red below 20%; absent fields omitted.
#   [7d: N% left]  .rate_limits.seven_day.used_percentage — same as 5h.
#   [$cost]        .cost.total_cost_usd, formatted to 2 decimals, shown only
#                    when the input JSON provides the field. Kept last/low-
#                    emphasis: for Claude Max subscribers the 5h/7d rate-limit
#                    windows above remain the actionable subscription signal;
#                    this is supplementary session telemetry, shown whenever
#                    the schema includes it and dropped silently otherwise.
#
# Schema reference: https://code.claude.com/docs/en/statusline.md
#
# Graceful degradation:
#   - If `jq` is not installed, script exits silently (empty status line).
#   - Any missing / null JSON field is dropped from output silently.
#   - Claude Code <2.1.119 does not provide effort/thinking fields; those
#     segments are omitted silently.
#   - If any git op fails, branch segment is omitted.
#
# Design notes:
#   - ANSI escapes use printf '%b' at render time so terminals that don't
#     support color still render the text (codes just show as literals in
#     the rare case the terminal is truly ancient — acceptable fallback).
#   - Script is intentionally cheap: no network, no external state, only
#     `git` + `jq` + `printf`. Statusline fires on every event.
#
# Debug: uncomment the tee line below to capture incoming JSON at
#        /tmp/.statusline-input.json for schema inspection.

set -u

command -v jq >/dev/null 2>&1 || exit 0

# Use the release selected by the launcher's trusted project interpreter.
bootstrap_python="${LEARN_UKRAINIAN_PYTHON:-${LEARN_UKRAINIAN_PRIMARY_REPO_ROOT:+$LEARN_UKRAINIAN_PRIMARY_REPO_ROOT/.venv/bin/python}}"
case "$bootstrap_python" in /*) ;; *) exit 0 ;; esac
context_lib="$("$bootstrap_python" -I -c 'from lu_machinery.common.repo_root import machinery_path; print(machinery_path("agents_extensions/shared/hooks/context-rollover-lib.sh"))' 2>/dev/null)" || exit 0
# shellcheck disable=SC1090
source "$context_lib" 2>/dev/null || exit 0

input=$(</dev/stdin)
# printf '%s' "$input" > /tmp/.statusline-input.json  # debug

json_get() {
  printf '%s' "$input" | jq -r "$1 // empty" 2>/dev/null
}

# ── Segments ────────────────────────────────────────────────────

model=$(json_get '.model.display_name')

# Read only the account binding, never the login directory's contents.
account_seg=""
config_dir=${CLAUDE_CONFIG_DIR:-${HOME}/.claude}
if [[ "$config_dir" = "$HOME/.claude" || "$config_dir" -ef "$HOME/.claude" ]]; then
  account_seg="[acct: A]"
else
  config_home=${XDG_CONFIG_HOME:-$HOME/.config}
  [[ "$config_home" = /* ]] || config_home="$HOME/.config"
  bindings=${LU_CLAUDE_ACCOUNTS_FILE-$config_home/learn-ukrainian/claude_accounts.json}
  if [[ -f "$bindings" && -r "$bindings" ]]; then
    account_b=$(jq -r 'select(.schema_version == 1) | .accounts.b.config_dir
      | select(type == "string" and startswith("/") and (test("[[:cntrl:]]") | not))' \
      "$bindings" 2>/dev/null) || account_b=""
    if [[ -n "$account_b" && ( "$config_dir" = "$account_b" || "$config_dir" -ef "$account_b" ) ]]; then
      account_seg="[acct: B]"
    fi
  fi
fi

cwd=$(json_get '.workspace.current_dir')
[ -z "$cwd" ] && cwd=$(json_get '.cwd')
[ -z "$cwd" ] && cwd=$(pwd)
cwd_name=$(basename "$cwd")

worktree=$(json_get '.workspace.git_worktree')
wt_seg=""
[ -n "$worktree" ] && wt_seg="[wt:$(basename "$worktree")]"

# Branch + dirty marker.
# --no-optional-locks: never blocks on / contends for the repo lock, since
# the statusline fires on every event and must stay subsecond regardless of
# what other git operations (hooks, other agents) are doing concurrently.
branch_seg=""
if git --no-optional-locks -C "$cwd" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  branch=$(git --no-optional-locks -C "$cwd" symbolic-ref --quiet --short HEAD 2>/dev/null \
           || git --no-optional-locks -C "$cwd" rev-parse --short HEAD 2>/dev/null \
           || true)
  dirty=""
  [ -n "$(git --no-optional-locks -C "$cwd" status --porcelain 2>/dev/null)" ] && dirty="*"
  [ -n "$branch" ] && branch_seg="($branch$dirty)"
fi

# Official Claude Code identity and context fields.
session_id=$(json_get '.session_id')
transcript_path=$(json_get '.transcript_path')
observed_model_id=$(json_get '.model.id')
observed_window=$(json_get '.context_window.context_window_size')
ctx_budget="$observed_window"
ctx_used=$(json_get '.context_window.total_input_tokens')
if [ -z "$ctx_used" ]; then
  usage_json=$(json_get '.context_window.current_usage | select(type == "object")')
  if [ -n "$usage_json" ]; then
    ctx_used=$(context_latest_usage_tokens "" "$usage_json")
    [ "$ctx_used" = "0" ] && ctx_used=""
  fi
fi
# The harness's own live figure, before any compatibility fallback below; it is
# what the context hooks read back from the session record. No usable figure
# (none yet, none since /compact, or malformed) is recorded as 0, so it
# replaces the cached figure instead of leaving it to stand in.
live_used="${ctx_used:-0}"
[[ "$live_used" =~ ^[0-9]+$ ]] || live_used=0

is_positive_integer() {
  case "${1:-}" in
    ""|*[!0-9]*) return 1 ;;
    *) [ "$1" -gt 0 ] ;;
  esac
}

# The release's hook resolver selects the product and shared private state.
PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$cwd}"
SESSION_RECORD=""
PYTHON_BIN=""
if context_machinery_bootstrap "$PROJECT_DIR" 2>/dev/null; then
  PYTHON_BIN="$CONTEXT_PROJECT_PYTHON"
  SESSION_RECORD="$MACHINERY_DIR/lu_machinery/lib/session_record.py"
fi
record_json=""
if [ -n "$session_id" ] && [ -n "$PYTHON_BIN" ] && [ -x "$PYTHON_BIN" ] && [ -f "$SESSION_RECORD" ]; then
  record_json=$("$PYTHON_BIN" "$SESSION_RECORD" get --session-id "$session_id" 2>/dev/null || true)

  # Persist only changed official observations. This makes the record the shared
  # denominator for hooks and Monitor telemetry without rewriting it per event.
  stored_model=$(printf '%s' "$record_json" | jq -r '.observed_model_id // empty' 2>/dev/null)
  stored_window=$(printf '%s' "$record_json" | jq -r '.observed_context_window_tokens // empty' 2>/dev/null)
  stored_transcript=$(printf '%s' "$record_json" | jq -r '.transcript_path // empty' 2>/dev/null)
  stored_used=$(printf '%s' "$record_json" | jq -r '.observed_context_used_tokens // empty' 2>/dev/null)
  stored_used_at=$(printf '%s' "$record_json" | jq -r '.observed_context_used_at_epoch // 0' 2>/dev/null)
  update_args=(update --session-id "$session_id" --provenance statusline)
  update_needed=0
  if [ -n "$observed_model_id" ] && [ "$observed_model_id" != "$stored_model" ]; then
    update_args+=(--observed-model "$observed_model_id" --observed-model-provenance statusline.model.id)
    update_needed=1
  fi
  if is_positive_integer "$observed_window" && [ "$observed_window" != "$stored_window" ]; then
    update_args+=(--observed-context-window "$observed_window" --observed-context-window-provenance statusline.context_window.context_window_size)
    update_needed=1
  fi
  if [ -n "$transcript_path" ] && [ "${transcript_path#/}" != "$transcript_path" ] \
     && [ "$transcript_path" != "$stored_transcript" ]; then
    update_args+=(--transcript-path "$transcript_path" --transcript-path-provenance statusline.transcript_path)
    update_needed=1
  fi
  # Live usage is recorded at once when it changes and at least once a minute when
  # it does not, so the record holds this run's figure stamped at most 60 seconds
  # ago; context_live_usage (context-rollover-lib.sh) explains why that suffices.
  printf -v now_epoch '%(%s)T' -1
  case "$stored_used_at" in ''|*[!0-9]*) stored_used_at=0 ;; esac
  if [ "$live_used" != "$stored_used" ] || [ $((now_epoch - stored_used_at)) -ge 60 ]; then
    update_args+=(--observed-context-used "$live_used")
    update_needed=1
  fi
  if [ "$update_needed" -eq 1 ]; then
    if [ -z "$record_json" ] && [ -n "${LEARN_UKRAINIAN_REQUESTED_PROFILE_ID:-}" ]; then
      update_args+=(--profile-id "$LEARN_UKRAINIAN_REQUESTED_PROFILE_ID")
    fi
    "$PYTHON_BIN" "$SESSION_RECORD" "${update_args[@]}" >/dev/null 2>&1 || true
    record_json=$("$PYTHON_BIN" "$SESSION_RECORD" get --session-id "$session_id" 2>/dev/null || true)
  fi
fi

declared_model=$(printf '%s' "$record_json" | jq -r '.expected_model_id // .effective_model_id // empty' 2>/dev/null)
declared_window=$(printf '%s' "$record_json" | jq -r '.expected_context_window_tokens // .effective_context_window_tokens // empty' 2>/dev/null)
actual_window=$(printf '%s' "$record_json" | jq -r '.actual_context_window_tokens // empty' 2>/dev/null)
model_mismatch=$(printf '%s' "$record_json" | jq -r '.model_mismatch // false' 2>/dev/null)
window_mismatch=$(printf '%s' "$record_json" | jq -r '.window_mismatch // false' 2>/dev/null)
effective_profile_id=""
expected_profile_id=""
if [ -n "$record_json" ]; then
  effective_profile_id=$(printf '%s' "$record_json" | jq -r '.effective_profile_id // empty' 2>/dev/null)
  expected_profile_id=$(printf '%s' "$record_json" | jq -r '.expected_profile_id // empty' 2>/dev/null)
fi
[ -z "$ctx_budget" ] && ctx_budget="$actual_window"
[ -z "$observed_model_id" ] && observed_model_id=$(printf '%s' "$record_json" | jq -r '.observed_model_id // .effective_model_id // empty' 2>/dev/null)

is_native_claude=0
if [ "$effective_profile_id" = "native_claude" ] || [ "$expected_profile_id" = "native_claude" ]; then
  is_native_claude=1
elif [ -z "$effective_profile_id" ] || [ "$effective_profile_id" = "fallback" ]; then
  case "${observed_model_id,,}" in
    *claude*|opus|sonnet|haiku|opus-*|sonnet-*|haiku-*) is_native_claude=1 ;;
    "")
      case "${model,,}" in
        *claude*|*opus*|*sonnet*|*haiku*) is_native_claude=1 ;;
      esac
      ;;
  esac
fi

mismatch_seg=""
if [ "$model_mismatch" = "true" ]; then
  mismatch_seg="\033[31m[MISMATCH MODEL: ${observed_model_id:-unknown} vs ${declared_model:-unknown}]\033[0m"
fi
if [ "$window_mismatch" = "true" ]; then
  mismatch_seg="${mismatch_seg:+$mismatch_seg }\033[31m[MISMATCH WINDOW: ${ctx_budget:-unknown} vs ${declared_window:-unknown}]\033[0m"
fi

ctx_seg=""
raw_ctx_pct=$(json_get '.context_window.used_percentage')
ctx_pct=""

# Compatibility fallbacks for older Claude Code clients.
[ -z "$ctx_used" ] && ctx_used=$(json_get '.context_window.used_tokens')
[ -z "$ctx_used" ] && ctx_used=$(json_get '.context_window.input_tokens')
[ -z "$ctx_used" ] && ctx_used=$(json_get '.context_window.tokens.used')
if [ -z "$ctx_used" ] && [ -n "$transcript_path" ] && [ -f "$transcript_path" ]; then
  ctx_used=$(context_latest_usage_tokens "$transcript_path")
  [ "$ctx_used" = "0" ] && ctx_used=""
fi

# Prefer the exact ratio when both used and model budget are trustworthy
# positive integers: Claude Code's .context_window.used_percentage is relative
# to the ~400K auto-compact threshold rather than the 1M model window.
if is_positive_integer "$ctx_used" && is_positive_integer "$ctx_budget"; then
  ctx_pct=$(( ctx_used * 100 / ctx_budget ))
elif [ -n "$raw_ctx_pct" ]; then
  ctx_pct="$raw_ctx_pct"
fi

if [ -n "$ctx_pct" ]; then
  ctx_int=$(printf '%.0f' "$ctx_pct" 2>/dev/null) || ctx_int=""
  if [ -n "$ctx_int" ]; then
    if   [ "$ctx_int" -ge 80 ]; then ctx_color="\033[1;31m"   # red, bold
    elif [ "$ctx_int" -ge 50 ]; then ctx_color="\033[1;33m"   # yellow, bold
    else                             ctx_color="\033[1;32m"   # green, bold
    fi
    if is_positive_integer "$ctx_used" && is_positive_integer "$ctx_budget"; then
      ctx_used_k=$(( (ctx_used + 500) / 1000 ))
      ctx_budget_k=$(( (ctx_budget + 500) / 1000 ))
      ctx_seg="${ctx_color}[ctx: ${ctx_used_k}K/${ctx_budget_k}K (${ctx_int}%)]\033[0m"
    else
      ctx_seg="${ctx_color}[ctx: ${ctx_int}%]\033[0m"
    fi
  fi
fi

# Execution mode segment
mode_seg=""
mode=$(json_get '.mode // .execution_mode // .agent_mode // .task_mode')
if [ -n "$mode" ]; then
  case "$mode" in
    plan)         mode_seg="\033[1;33m[mode: ${mode}]\033[0m" ;;
    accept-edits) mode_seg="\033[1;32m[mode: ${mode}]\033[0m" ;;
    *)            mode_seg="[mode: ${mode}]" ;;
  esac
fi

# ── Steps & Compactions Telemetry ─────────────────────────────
steps_seg=""
compacts_seg=""
post_compact_seg=""
handoff_seg=""
steps_count=0
compacts_count=0
post_compact_base=0

# Fallback transcript resolution for AGY / Antigravity CLI / Claude Code paths
if [ -n "$transcript_path" ] && [ ! -f "$transcript_path" ]; then
  alt_path=$(printf '%s' "$transcript_path" | sed 's#/\.gemini/antigravity/#/.gemini/antigravity-cli/#')
  [ -f "$alt_path" ] && transcript_path="$alt_path"
fi
if [ -z "$transcript_path" ] || [ ! -f "$transcript_path" ]; then
  if [ -n "$session_id" ]; then
    for cand in \
      "$HOME/.gemini/antigravity-cli/brain/$session_id/.system_generated/logs/transcript.jsonl" \
      "$HOME/.gemini/antigravity/brain/$session_id/.system_generated/logs/transcript.jsonl" \
      "$HOME/.claude/transcripts/$session_id.jsonl"; do
      if [ -f "$cand" ]; then
        transcript_path="$cand"
        break
      fi
    done
  fi
fi

if [ -n "$transcript_path" ] && [ -f "$transcript_path" ] && [ -r "$transcript_path" ]; then
  steps_count=$(wc -l < "$transcript_path" 2>/dev/null | tr -d ' ')
  if is_positive_integer "$steps_count"; then
    steps_seg="[steps: ${steps_count}]"
  else
    steps_count=0
  fi

  # Single-pass streaming scan: pre-filter raw lines before JSON parsing so
  # large transcripts stay fast and malformed lines never abort the scan.
  transcript_stats=$(jq -Rrn --arg sid "${session_id:-}" '
    def safe_tokens:
      (if type == "number" then .
       elif type == "string" then
         if test("\\A[0-9]+(\\.[0-9]+)?\\z") then (tonumber? // 0) else 0 end
       else 0 end)
      | if isnan or (isfinite | not) or . > 1000000000000000 then 0
        else [., 0] | max | floor end;
    def usage_input_tokens:
      (if (.iterations | type) == "array" then
         ([.iterations[] | select(type == "object" and .type == "message")] | last) // .
       else . end)
      | ((.input_tokens | safe_tokens)
         + (.cache_read_input_tokens | safe_tokens)
         + (.cache_creation_input_tokens | safe_tokens))
      | floor;
    def main_session_row:
      (.isSidechain == true | not)
      and (.parent_tool_use_id == null or .parent_tool_use_id == "")
      and (.parentToolUseId == null or .parentToolUseId == "")
      and ($sid == "" or ((.sessionId | type) != "string") or .sessionId == "" or .sessionId == $sid);
    def is_compact_boundary:
      .type == "system" and .subtype == "compact_boundary" and main_session_row;
    def is_legacy_compact:
      .type == "compact" or .type == "COMPACT" or .type == "CONTEXT_COMPACT" or .subtype == "compact"
      or (.type == "SYSTEM_MESSAGE" and (.content | type == "string")
          and (.content | test("history compacted|context window compacted|auto-compacted"; "i")));
    reduce inputs as $line (
      {compacts: 0, awaiting: false, post_base: 0};
      if ($line | test("compact_boundary|\"compact\"|\"COMPACT\"|\"CONTEXT_COMPACT\"|\"SYSTEM_MESSAGE\""))
         or (.awaiting and ($line | contains("\"assistant\""))) then
        ($line | try fromjson catch null) as $obj
        | if ($obj | type) != "object" then .
          elif ($obj | is_compact_boundary) then
            {compacts: (.compacts + 1), awaiting: true, post_base: 0}
          elif ($obj | is_legacy_compact) then
            {compacts: (.compacts + 1), awaiting: false, post_base: 0}
          elif .awaiting
               and $obj.type == "assistant"
               and ($obj | main_session_row)
               and (($obj.message | type) == "object")
               and ($obj.message.model != "<synthetic>")
               and (($obj.message.usage | type) == "object") then
            ($obj.message.usage | usage_input_tokens) as $tok
            | if $tok > 0 then
                {compacts: .compacts, awaiting: false, post_base: $tok}
              else . end
          else . end
      else . end
    )
    | "\(.compacts) \(.post_base)"
  ' "$transcript_path" 2>/dev/null || true)
  strict_compacts=0
  post_compact_raw=0
  read -r strict_compacts post_compact_raw <<< "${transcript_stats:-0 0}"
  if is_positive_integer "${strict_compacts:-}"; then
    compacts_count="$strict_compacts"
    if [ "$compacts_count" -ge 2 ]; then
      compacts_seg="\033[31m[compacts: ${compacts_count}]\033[0m"
    else
      compacts_seg="\033[33m[compacts: ${compacts_count}]\033[0m"
    fi
  fi
  if [ "$compacts_count" -ge 1 ] && is_positive_integer "${post_compact_raw:-}"; then
    post_compact_base="$post_compact_raw"
    if [ "$post_compact_base" -ge 1000 ]; then
      post_compact_label="$(( (post_compact_base + 500) / 1000 ))K"
    else
      post_compact_label="${post_compact_base}"
    fi
    post_compact_seg="[post-compact: ${post_compact_label}]"
  fi
fi

if [ -z "$steps_seg" ]; then
  direct_steps=$(json_get '.steps // .step_count // .step')
  if is_positive_integer "$direct_steps"; then
    steps_seg="[steps: ${direct_steps}]"
  fi
fi

# Handoff recommendation badge.
# Native-Claude seats auto-compact well inside their 1M window (~400K);
# Claude Code's .context_window.used_percentage is relative to that
# auto-compact threshold, so never let raw used_percentage or ordinary
# auto-compactions fire a false 725K+/HANDOFF badge on native-Claude seats.
handoff_seg=""
if [ "$is_native_claude" -eq 1 ]; then
  if is_positive_integer "$ctx_used" && [ "$ctx_used" -ge 850000 ]; then
    handoff_seg="\033[1;41;37m[HANDOFF NOW]\033[0m"
  elif is_positive_integer "$ctx_used" && [ "$ctx_used" -ge 725000 ]; then
    handoff_seg="\033[1;33m[HANDOFF SUGGESTED (725K+)]\033[0m"
  fi
else
  if { is_positive_integer "$ctx_used" && [ "$ctx_used" -ge 850000 ]; } \
     || { [ -n "${ctx_int:-}" ] && is_positive_integer "$ctx_int" && [ "$ctx_int" -ge 85 ]; } \
     || [ "$compacts_count" -ge 2 ]; then
    handoff_seg="\033[1;41;37m[HANDOFF NOW]\033[0m"
  elif { is_positive_integer "$ctx_used" && [ "$ctx_used" -ge 725000 ]; } \
       || { [ -n "${ctx_int:-}" ] && is_positive_integer "$ctx_int" && [ "$ctx_int" -ge 70 ]; } \
       || [ "$compacts_count" -ge 1 ]; then
    handoff_seg="\033[1;33m[HANDOFF SUGGESTED (725K+)]\033[0m"
  fi
fi
# Effort level
effort_seg=""
effort_level=$(json_get '.effort.level')
if [ -n "$effort_level" ]; then
  case "$effort_level" in
    high|xhigh) effort_seg="\033[1m[effort: ${effort_level}]\033[0m" ;;
    max)        effort_seg="\033[31m[effort: ${effort_level}]\033[0m" ;;
    *)          effort_seg="[effort: ${effort_level}]" ;;
  esac
fi

# Thinking mode
thinking_seg=""
thinking_enabled=$(json_get '.thinking.enabled')
[ "$thinking_enabled" = "true" ] && thinking_seg="[think]"

# Rate-limit segment helper: always show a numeric window's remaining budget.
# Accepts a label (e.g. "5h", "7d") and a jq path, returns coloured
# segment on stdout or empty string.
rate_limit_seg() {
  local label=$1 path=$2 pct
  pct=$(json_get "$path | select(type == \"number\") | 100 - . | [0, .] | max | [100, .] | min | round")
  [ -z "$pct" ] && return 0
  if   [ "$pct" -lt 20 ]; then printf '\033[31m[%s: %d%% left]\033[0m' "$label" "$pct"
  elif [ "$pct" -lt 40 ]; then printf '\033[33m[%s: %d%% left]\033[0m' "$label" "$pct"
  else                        printf '[%s: %d%% left]' "$label" "$pct"
  fi
}

rl5h_seg=$(rate_limit_seg "5h" ".rate_limits.five_hour.used_percentage")
rl7d_seg=$(rate_limit_seg "7d" ".rate_limits.seven_day.used_percentage")

# Session cost — some Claude Code schema versions include .cost.total_cost_usd,
# others omit it entirely. Degrade to empty silently either way; never error.
cost_seg=""
cost_usd=$(json_get '.cost.total_cost_usd')
if [ -n "$cost_usd" ]; then
  cost_fmt=$(printf '%.2f' "$cost_usd" 2>/dev/null) || cost_fmt=""
  [ -n "$cost_fmt" ] && cost_seg="[\$${cost_fmt}]"
fi

# ── Assemble ────────────────────────────────────────────────────

parts=()
[ -n "$model" ]        && parts+=("[$model]")
[ -n "$account_seg" ]  && parts+=("$account_seg")
[ -n "$rl5h_seg" ]     && parts+=("$rl5h_seg")
[ -n "$rl7d_seg" ]     && parts+=("$rl7d_seg")
[ -n "$ctx_seg" ]      && parts+=("$ctx_seg")
parts+=("$cwd_name")
[ -n "$wt_seg" ]       && parts+=("$wt_seg")
[ -n "$branch_seg" ]   && parts+=("$branch_seg")
[ -n "$mode_seg" ]     && parts+=("$mode_seg")
[ -n "$steps_seg" ]    && parts+=("$steps_seg")
[ -n "$compacts_seg" ] && parts+=("$compacts_seg")
[ -n "$post_compact_seg" ] && parts+=("$post_compact_seg")
[ -n "$handoff_seg" ]  && parts+=("$handoff_seg")
[ -n "$mismatch_seg" ] && parts+=("$mismatch_seg")
[ -n "$effort_seg" ]   && parts+=("$effort_seg")
[ -n "$thinking_seg" ] && parts+=("$thinking_seg")
[ -n "$cost_seg" ]     && parts+=("$cost_seg")

# %b interprets the ANSI escape codes embedded in coloured segments.
printf '%b\n' "${parts[*]}"
