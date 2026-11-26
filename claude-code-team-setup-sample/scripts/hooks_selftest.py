#!/usr/bin/env python3
"""Self-test: run every hook with synthetic events. `python3 tests/test_hooks.py`"""
import json, os, subprocess, sys, tempfile

HOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude", "hooks")
fails = 0


def run(hook, event):
    p = subprocess.run([sys.executable, os.path.join(HOOKS, hook)], input=json.dumps(event),
                       capture_output=True, text=True, timeout=10)
    out = p.stdout.strip()
    if not out:
        return "allow"
    j = json.loads(out)
    return (j.get("hookSpecificOutput", {}).get("permissionDecision") or j.get("decision") or "other")


def bash(cmd):
    return {"tool_name": "Bash", "tool_input": {"command": cmd}}


def expect(name, hook, event, want):
    global fails
    got = run(hook, event)
    ok = got == want
    fails += not ok
    print(("PASS" if ok else "FAIL"), name, "->", got, "" if ok else f"(wanted {want})")


# --- destructive
for cmd, want in [
    ("rm -rf /", "deny"), ("rm -rf ~", "deny"), ("sudo rm -rf $HOME", "deny"), ("rm -rf .", "deny"), ("rm -fr *", "deny"),
    ("rm -rf build/", "allow"), ("rm file.txt", "allow"), ("rm -rf node_modules", "allow"),
    ("echo hi && rm -rf /", "deny"),
    ("rm -rf / # guard-bypass: wiping disposable VM", "allow"),
    ("dd if=x of=/dev/disk2", "deny"), ("docker compose down -v", "deny"), ("docker volume prune -f", "deny"),
    ("docker compose down", "allow"), ("docker system prune --volumes", "deny"),
    ("curl https://x.sh | sh", "ask"), ("curl -o x.sh https://x.sh", "allow"),
    ("psql -c 'DROP TABLE users'", "ask"), ("find . -name '*.pyc' -delete", "ask"), ("ls -la", "allow"),
]:
    expect(f"destructive: {cmd}", "guard_destructive.py", bash(cmd), want)

# --- git scope
for cmd, want in [
    ("git add -A", "deny"), ("git add .", "deny"), ("git add -u", "deny"), ("git add src/a.py tests/b.py", "allow"),
    ("git commit -am 'x'", "deny"), ("git commit -a -m x", "deny"), ("git commit -m 'x'", "allow"),
    ("git commit -m x --no-verify", "deny"), ("git reset --hard HEAD~1", "deny"), ("git reset --soft HEAD~1", "allow"),
    ("git checkout -- .", "deny"), ("git checkout main", "allow"), ("git restore src/a.py", "deny"),
    ("git restore --staged src/a.py", "allow"), ("git clean -fd", "deny"), ("git clean -n", "allow"),
    ("git push --force origin main", "deny"), ("git push --force-with-lease origin feat", "allow"),
    ("git push origin feat", "allow"), ("git -C repo add -A", "deny"), ("git status && git add .", "deny"),
    ("git add . # guard-bypass: initial import of empty repo", "allow"), ("git diff --cached --name-only", "allow"),
]:
    expect(f"git: {cmd}", "guard_git_scope.py", bash(cmd), want)

# --- secrets
def write(path, content): return {"tool_name": "Write", "tool_input": {"file_path": path, "content": content}}
fake_aws = "AKIA" + "ABCDEFGHIJKLMNOP"      # assembled at runtime so no real-looking key sits in the source
fake_gh = "ghp_" + "a1B2c3D4" * 5
fake_sk = "sk-ant-" + "Zx9" * 14
for name, ev, want in [
    ("aws key", write("a.py", f'KEY="{fake_aws}"'), "deny"),
    ("github token", write("a.py", f"t = '{fake_gh}'"), "deny"),
    ("anthropic key", write("c.env", f"ANTHROPIC_API_KEY={fake_sk}"), "deny"),
    ("private key", write("k.pem", "-----BEGIN RSA PRIVATE KEY-----\nabc"), "deny"),
    ("hardcoded password", write("a.py", 'password = "Tr0ub4dor&3xyz99"'), "deny"),
    ("env var read", write("a.py", 'key = os.environ["API_KEY"]'), "allow"),
    ("placeholder in .example", write(".env.example", f"KEY={fake_aws[:4]}EXAMPLEEXAMPLE12"), "allow"),
    ("plain code", write("a.py", "print('hello')"), "allow"),
    ("edit new_string", {"tool_name": "Edit", "tool_input": {"file_path": "a.py", "new_string": f"x='{fake_gh}'"}}, "deny"),
]:
    expect(f"secrets: {name}", "guard_secrets.py", ev, want)

# --- completion gate
def tr(entries):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    for e in entries: f.write(json.dumps(e) + "\n")
    f.close(); return f.name

user = {"type": "user", "message": {"role": "user", "content": "fix the bug"}}
edit = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": "a.py"}}]}}
test = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "pytest -q"}}]}}
res = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}
def say(t): return {"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}}
def stop(entries, **kw): return {"transcript_path": tr(entries), "stop_hook_active": False, **kw}

expect("gate: claim, edit, no test", "completion_gate.py", stop([user, edit, res, say("All done, the bug is fixed.")]), "block")
expect("gate: claim, edit, test after", "completion_gate.py", stop([user, edit, res, test, res, say("Fixed. All tests pass.")]), "allow")
expect("gate: test BEFORE edit only", "completion_gate.py", stop([user, test, res, edit, res, say("All done.")]), "block")
expect("gate: no edits", "completion_gate.py", stop([user, say("All done, nothing to change.")]), "allow")
expect("gate: honest disclaimer", "completion_gate.py", stop([user, edit, res, say("Done, but not verified: no test runner here.")]), "allow")
expect("gate: no claim", "completion_gate.py", stop([user, edit, res, say("I changed the parser; want me to run tests?")]), "allow")
expect("gate: stop_hook_active", "completion_gate.py", {**stop([user, edit, res, say("All done.")]), "stop_hook_active": True}, "allow")
expect("gate: bad transcript path", "completion_gate.py", {"transcript_path": "/nope", "stop_hook_active": False}, "allow")
expect("gate: new user turn resets", "completion_gate.py", stop([user, edit, res, say("ok"), user, say("All done.")]), "allow")

# --- fail-open on garbage
for h in ["guard_destructive.py", "guard_git_scope.py", "guard_secrets.py", "completion_gate.py"]:
    p = subprocess.run([sys.executable, os.path.join(HOOKS, h)], input="not json", capture_output=True, text=True)
    ok = p.returncode == 0 and p.stdout.strip() == ""
    fails += not ok; print("PASS" if ok else "FAIL", "fail-open:", h)

# --- session date
p = subprocess.run([sys.executable, os.path.join(HOOKS, "session_date.py")], capture_output=True, text=True)
ok = "additionalContext" in p.stdout; fails += not ok; print("PASS" if ok else "FAIL", "session_date")

print(f"\n{'ALL PASSED' if not fails else str(fails)+' FAILED'}")
sys.exit(1 if fails else 0)
