# JSON Merge Patch (RFC 7386) for jsoncpp

Add support for **JSON Merge Patch** (RFC 7386): applying a merge patch to a
document, and computing the merge patch that turns one document into another.

## Where

- New public header **`include/json/merge_patch.h`** (include guard
  `JSON_MERGE_PATCH_H_INCLUDED`), everything in `namespace Json`.
- `include/json/json.h` must include it, so `#include <json/json.h>` is enough.
- Header-only is fine. Do not change any build file (`CMakeLists.txt`,
  `meson.build`, …). The header must compile cleanly with
  `-Wall -Wextra -Wconversion -Wshadow -Wpedantic`.

## API

```cpp
namespace Json {
void  applyMergePatch(Value& target, const Value& patch);
bool  mergePatchHasNullMember(const Value& value);
Value createMergePatch(const Value& source, const Value& target);
}
```

### `void Json::applyMergePatch(Value& target, const Value& patch)`

Modifies `target` in place, exactly as RFC 7386 section 2:

- If `patch` is **not an object** (null, bool, number, string or array), `target`
  becomes a copy of `patch` (a `null` patch therefore makes `target` null).
- Otherwise, if `target` is not an object it is first replaced by an empty
  object; then, for every member `name` of `patch`:
  - if the patch member is **null**, `name` is removed from `target` (no-op if
    absent);
  - otherwise `applyMergePatch(target[name], patchMember)` is applied
    recursively (so a missing member is created; a nested object patch applied
    to a missing or non-object member starts from an empty object and its own
    null members are dropped).
- Arrays are never merged element-wise: an array in the patch replaces the
  target value wholesale. Members of `target` not mentioned in `patch` are kept.

### `bool Json::mergePatchHasNullMember(const Value& value)`

Returns `true` if `value` is an object that has a null-valued member, directly
or inside nested **objects** at any depth. Arrays are not searched (a null
inside an array, or an array of objects with null members, does not count).
Non-objects (including `null` itself) return `false`.

### `Value Json::createMergePatch(const Value& source, const Value& target)`

Returns a merge patch `p` such that applying `p` to a copy of `source` yields a
value equal to `target`:

- If `source` or `target` is not an object, the result is a copy of `target`.
  In that case, if `mergePatchHasNullMember(target)` is true, throw
  **`Json::LogicError`** (applying an object patch would drop those nulls).
- If both are objects, the result is an object containing **only** what is
  needed:
  - every member of `source` that is absent from `target` maps to `null`;
  - every member of `target` whose value is equal (`==`) to the same member of
    `source` is omitted;
  - a member present in both whose values are both objects maps to the
    recursive `createMergePatch(sourceMember, targetMember)`;
  - any other new or changed member maps to a copy of the target value.
- Errors — throw **`Json::LogicError`**:
  - a member of `target` that is **null** and is not already null in `source`
    (merge patches cannot set a member to null);
  - a new or changed member value that is not merged recursively and for which
    `mergePatchHasNullMember` is true.

Identical documents give an empty object patch `{}` when both are objects.
