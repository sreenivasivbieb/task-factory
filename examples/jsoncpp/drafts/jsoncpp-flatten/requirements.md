# `Json::flatten` / `Json::unflatten`: nested values ⇄ separator-keyed maps

Configuration systems, CSV exporters and key/value stores want a document as a
flat map of `"path.to.leaf" → value`. Add helpers that flatten a `Json::Value`
into such a map and rebuild nested objects from one.

## Where

- New public header **`include/json/flatten.h`** (include guard
  `JSON_FLATTEN_H_INCLUDED`), everything in `namespace Json`.
- `include/json/json.h` must include it, so `#include <json/json.h>` is enough.
- Header-only is fine. Do not change any build file (`CMakeLists.txt`,
  `meson.build`, …). The header must compile cleanly with
  `-Wall -Wextra -Wconversion -Wshadow -Wpedantic`.

## API

```cpp
namespace Json {
Value flatten(const Value& root, const String& separator = ".");
Value unflatten(const Value& flat, const String& separator = ".");
// helpers used by the two functions above (also public):
void flattenInto(const Value& node, const String& prefix, bool atRoot,
                 const String& separator, Value& out);
std::vector<String> splitFlatPath(const String& path, const String& separator);
}
```

### `Value Json::flatten(const Value& root, const String& separator = ".")`

Returns an **object** whose members are the leaves of `root`:

- A **leaf** is any value that is not a non-empty container: null, bool,
  numbers, strings, an empty array `[]` and an empty object `{}`. Leaves are
  copied unchanged (empty containers stay empty containers).
- The key of a leaf is its path: object member names and array indices
  (decimal, `0`-based, e.g. `"2"`) joined with `separator`, e.g.
  `{"a":{"b":[10,{"c":true}]}}` → `{"a.b.0":10, "a.b.1.c":true}`.
- Edge cases of the root:
  - an empty object root gives `{}`;
  - any other leaf root (scalar, null, `[]`) gives `{"": root}`;
  - members are visited in `getMemberNames()` order; the empty member name
    `""` is a valid key segment (`{"":{"x":1}}` → `{".x":1}` with `"."`).
- Errors:
  - `separator` is empty → **`Json::LogicError`**;
  - an object member name that contains `separator` (at any depth) →
    **`Json::RuntimeError`** (the result would be ambiguous).

### `Value Json::unflatten(const Value& flat, const String& separator = ".")`

Rebuilds nested **objects** from a flat object (the inverse of `flatten` for
documents without arrays):

- Errors first: empty `separator` → **`Json::LogicError`**; `flat` not an
  object → **`Json::LogicError`**.
- If `flat` has the member `""`: it must be the only member (otherwise
  **`Json::RuntimeError`**), and the result is a copy of `flat[""]`.
- Otherwise the result starts as an empty object. Keys are processed in
  `getMemberNames()` (sorted) order; each key is split at **every** occurrence
  of `separator` into segments (empty segments are kept, so `"a..b"` has
  segments `a`, ``, `b`). Every segment is an **object key** — numeric segments
  do not create arrays. Missing intermediate objects are created and the leaf
  value is copied to the last segment.
- Conflicts throw **`Json::RuntimeError`**:
  - an intermediate segment already holds a non-object value (including
    `null`), e.g. `{"a":1,"a.b":2}` or `{"a":null,"a.b":2}`;
  - the last segment already exists, e.g. `{"a.b":1,"a.b.c":2}` (the second
    key needs `a.b` as an object) — in general any key that would overwrite a
    value set by another key.
- A leaf that is an object (e.g. the `{}` that `flatten` emits for empty
  objects) may be extended by longer keys: `{"a":{},"a.b":1}` → `{"a":{"b":1}}`.
- `unflatten({})` is `{}`.

### `std::vector<String> Json::splitFlatPath(path, separator)`

Splits `path` at every occurrence of the non-empty `separator`, returning all
pieces in order (`splitFlatPath("a::b::", "::")` → `{"a","b",""}`; a path
without the separator gives a single piece).
