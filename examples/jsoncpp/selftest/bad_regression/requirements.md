# `Json::computeStats`: structural statistics of a `Json::Value`

Services that accept user JSON often need cheap structural limits (maximum
nesting depth, number of keys, total string size) before processing a document.
Add a one-pass statistics helper.

## Where

- New public header **`include/json/stats.h`** (include guard
  `JSON_STATS_H_INCLUDED`), everything in `namespace Json`.
- `include/json/json.h` must include it, so `#include <json/json.h>` is enough.
- Header-only is fine. Do not change any build file (`CMakeLists.txt`,
  `meson.build`, …). The header must compile cleanly with
  `-Wall -Wextra -Wconversion -Wshadow -Wpedantic`.

## API

```cpp
namespace Json {
struct ValueStats {
  ArrayIndex nulls = 0, booleans = 0, ints = 0, uints = 0, reals = 0,
             strings = 0, arrays = 0, objects = 0;   // one per node, by Value::type()
  ArrayIndex members = 0;      // total members over all objects
  ArrayIndex elements = 0;     // total elements over all arrays
  unsigned   maxDepth = 0;     // nesting depth (see below)
  size_t     stringBytes = 0;  // bytes in string values
  size_t     keyBytes = 0;     // bytes in object member names
  ArrayIndex total() const;    // sum of the eight per-type counters
  ArrayIndex scalars() const;  // total() - arrays - objects
};
unsigned   accumulateStats(const Value& node, ValueStats& stats);
ValueStats computeStats(const Value& root);
unsigned   maxDepth(const Value& root);
}
```

Every field of a default-constructed `ValueStats` is `0`. Fields are declared
as public data members with the names, types and order above (each with a
`= 0` default member initializer).

### `ValueStats Json::computeStats(const Value& root)`

Visits every value of the tree rooted at `root` exactly once (the root
included) and returns:

- **per-type counters**: each visited node increments exactly one of `nulls`,
  `booleans`, `ints`, `uints`, `reals`, `strings`, `arrays`, `objects`,
  chosen by `node.type()` (`nullValue`, `booleanValue`, `intValue`,
  `uintValue`, `realValue`, `stringValue`, `arrayValue`, `objectValue`). Note
  that `Json::Value(5u)` has type `uintValue` and `Json::Value(5)` has type
  `intValue`; parsed non-negative integers that fit in `Int64` are `intValue`.
- `members`: the sum of `size()` over all objects; `elements`: the sum of
  `size()` over all arrays.
- `stringBytes`: the total length in bytes of all **string values**, embedded
  NUL bytes included (member names are not counted here).
- `keyBytes`: the total length in bytes of all **object member names**.
- `maxDepth`: `0` when `root` is not an array or object; otherwise the depth
  of a container is `1 + max(depth of its elements/members)`, where scalars
  have depth `0` and an empty container has depth `1`. Example: `[]` → 1,
  `{"a":[1]}` → 2, `[[[]], 1]` → 3.

### `unsigned Json::accumulateStats(const Value& node, ValueStats& stats)`

The recursive worker: adds the counts of the subtree at `node` to `stats`
(it never resets fields) and returns the depth of `node` as defined above.
It does not modify `stats.maxDepth`. `computeStats(root)` is equivalent to
default-constructing a `ValueStats`, then setting `maxDepth` to the result of
`accumulateStats(root, stats)`.

### `ValueStats::total()`, `ValueStats::scalars()`, `Json::maxDepth()`

- `total()` returns `nulls + booleans + ints + uints + reals + strings +
  arrays + objects` (the number of visited nodes).
- `scalars()` returns `total() - arrays - objects`.
- `Json::maxDepth(root)` returns `computeStats(root).maxDepth`.

None of these functions throw for any input.
