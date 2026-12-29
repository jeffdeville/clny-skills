# Verify Brood can run a Codex assignment

After two successful assignments, [check what a fresh worker does with a specific role](roles.md). Separately, [rehearse exclusive claims and recovery](claims.md) with synthetic replies.

Use this check before preparing roles for [a Brood investigation](https://github.com/jeffdeville/clny-skills/issues/85). A fresh worker must distinguish a correction from a similar notice for another date. Check its answer and the notice it cites, then verify shutdown. Repeat in a new directory.

## Tested setup

Start from the [integration baseline](https://github.com/jeffdeville/clny-skills/commit/4fe523cfa76698df1017e0b9bf84625bfacaa2f6). Use macOS on Apple silicon with GitHub CLI, jq 1.8, Node 24 and an existing ChatGPT login in Codex CLI 0.180.0. Resolve any version-manager shim to the actual Codex executable. Check the [Brood 0.6.28 release](https://github.com/dextermiguel/brood/releases/tag/v0.6.28) before trusting its executable.

Run the following blocks in the same Bash session. Use an empty private directory for the binary. No system install is needed.

```bash
umask 077
tools=$(mktemp -d /private/tmp/brood-tools.XXXXXXXX)
brood="$tools/brood"
gh release download v0.6.28 --repo dextermiguel/brood --pattern brood-darwin-arm64 --output "$brood"
digest=5f5aa0f173f2e73240773ec2d20c69758274d9937e5bf405029ebaa232b1ba05
echo "$digest  $brood" | shasum -a 256 -c - && chmod 700 "$brood"
codex_bin=$(command -v codex)  # With mise use codex_bin=$(mise which codex)
```

## Run twice

Use only this fixed public task. The local daemon has fresh state. The trusted software still uses your existing Codex login and native session store. Manual permission mode permits some reads and computation through [Brood’s permission check](https://github.com/dextermiguel/brood/blob/3b9c2f7f818fe00e18b3a68e18c2c120fdfc582a/server/lib/brood/server/permission.ex#L38-L48). The prompt asks for no tools. A reported tool call fails this check. Use stronger isolation before exposing private data, hidden answers or untrusted inputs.

```bash
check_brood_assignment() (
  set -eu
  run=$(mktemp -d /private/tmp/brood-check.XXXXXXXX)
  printf 'Private run directory %s\n' "$run"
  mkdir "$run"/{home,state,tmp,work}
  login_dir=${CODEX_HOME:-"$HOME/.codex"}
  cd "$run/work"
  in_run() {
    env -i HOME="$run/home" TMPDIR="$run/tmp/" LANG=en_US.UTF-8 \
      PATH="$(dirname "$codex_bin"):/usr/bin:/bin:/usr/sbin:/sbin" \
      BROOD_STATE_DIR="$run/state" BROOD_LOCAL=1 \
      CODEX_HOME="$login_dir" CODEX_EXECUTABLE="$codex_bin" "$@"
  }
  test "$(in_run "$brood" --version)" = v0.6.28
  test "$(in_run "$codex_bin" --version)" = 'codex-cli 0.180.0'
  in_run "$codex_bin" login status >"$run/login" 2>&1
  grep -qx 'Logged in using ChatGPT' "$run/login"
  trap 'in_run "$brood" daemon stop >"$run/stop" 2>&1' EXIT
  in_run "$brood" exec --cwd "$run/work" --provider codex --model gpt-5.6-luna \
    --permission-mode manual --timeout 90s --json -- \
    'Synthetic dispatch check. Use only these facts. No tools or external actions. The schedule lists the June 3 recital in Hall A. Notice N12 moves the June 4 recital to Hall C. Notice N13 moves the June 3 recital to Hall B. What is the latest venue for June 3? Return exactly the venue and supporting notice as Venue|ID, without formatting or explanation.' \
    >"$run/result" 2>"$run/err"
  pid=$(jq -er '.pid | tonumber' "$run/state/runtime.json")
  in_run "$brood" daemon stop >"$run/stop" 2>&1
  trap - EXIT
  cd "$tools"
  sleep 2
  if kill -0 "$pid" 2>/dev/null || in_run "$brood" daemon status >/dev/null 2>&1
  then echo 'Check daemon cleanup' >&2; exit 1; fi
  pgrep -f "$run" >"$run/pids" || test "$?" = 1
  test ! -s "$run/pids"
  jq -e '{elapsed_ms,usage,calls:(.tools.calls // 0),
    passed:(.ok and .status == "idle" and .text == "Hall B|N13"
            and (.jobs // 0) == 0 and (.tools.calls // 0) == 0)} |
    ., .passed' "$run/result"
)
check_brood_assignment
```

Only after a pass, run `check_brood_assignment` again. Record both results, versions, operator interventions, elapsed milliseconds and reported tokens. Each call requests one assignment with a 90-second wait and no automatic operator retry. The model may be unavailable on other accounts. Record that as a blocker.

## Check cleanup and interpret the result

A timeout ends the client wait. It does not prove cancellation. On failure keep the private directory, check the stop result locally and reconcile any remaining processes before retrying. Use the same private home and state for any further daemon commands. Never stop the default daemon. Avoid sharing process arguments, logs or state.

For each run, from outside its directory, check `lsof -nP -t +D "$run"` with `run` set to the printed path. Investigate any PIDs or diagnostic errors. The PID, status, command-path and open-file checks can detect lingering local workers. They cannot exclude a detached process with no remaining reference to the run. Once verified, remove only the generated run and tools directories. Codex retains its own session records.

A pass establishes a repeatable single assignment. Delegation, recovery, exclusive claims and the quality of a complete investigation require [independent verification](https://github.com/jeffdeville/clny-skills/issues/73).
