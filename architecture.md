# Architecture — Synapse Protocol

## Storage: Single TreeMap Pattern

GenLayer's storage engine only supports **one `TreeMap` initialization per contract**. Attempting to initialize multiple `TreeMap()` instances crashes at deploy time:

```
AssertionError: Is right the same storage type? `TreeMap` <- `TreeMap`
```

All logical state is namespaced inside a single `TreeMap[str, str]`:

```
"owner"        → contract deployer address
"gateway"      → authorized gateway address
"req:req-001"  → JSON record for request req-001
"req:req-002"  → JSON record for request req-002
```

---

## Type Constraints

| Context | Allowed | Not Allowed |
|---|---|---|
| Class-level annotations | `TreeMap[K,V]`, `u256`, `str`, `bool` | `int`, `float`, `dict`, `Address` |
| Method parameters | `str`, `u256`, `bool` | `float`, `dict`, `Address` |
| Write method returns | `typing.Any` | Specific types |
| View method returns | `str`, `u256`, `bool` | `dict`, `list` |

`Address` is stored as `str` and compared with `str(gl.message.sender_address)`.

---

## Consensus: strict_eq

`gl.eq_principle.strict_eq()` requires **all validator nodes to return identical output**.

The inner `reason()` function returns a parsed dict (not a re-serialized string), which is what `strict_eq` operates on. This avoids whitespace or key-ordering variance issues.

The prompt mandates strict JSON output:

```
It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters...
```

---

## Gateway Authorization Pattern

```
Owner deploys → owner = gateway = deployer address
Owner calls set_gateway(newAddr) → gateway = newAddr
Only gateway can call request_ai_reasoning()
```

This allows cross-chain messaging protocols to act as the gateway, routing requests from other chains through a single trusted relayer.

---

## Request Lifecycle

```
request_ai_reasoning() called by gateway
        │
        ├── Auth check: sender == gateway?
        ├── Duplicate check: "req:{id}" in state?
        ├── Store PENDING record
        │
        └── strict_eq(reason)
                │
                ├── AGREE → status=COMPLETED, store result
                └── FAIL  → status=FAILED, store error

get_verified_response(id) → read stored JSON
get_request_status(id)    → read status field only
```

---

## Why `reason()` Returns a Dict, Not a String

The original broken version returned a re-serialized JSON string from `reason()`. This caused `strict_eq` to compare strings, which could fail due to minor formatting differences between validator nodes.

The correct pattern returns the **parsed dict** from `json.loads()` — `strict_eq` then compares the structured data directly, which is deterministic regardless of JSON formatting.

```python
# WRONG
def reason() -> str:
    raw = gl.nondet.exec_prompt(prompt)
    return json.dumps(json.loads(raw), sort_keys=True)  # still risky

# CORRECT
def reason() -> typing.Any:
    raw = gl.nondet.exec_prompt(prompt).replace("```json","").replace("```","")
    return json.loads(raw)  # return parsed dict, strict_eq handles comparison
```
