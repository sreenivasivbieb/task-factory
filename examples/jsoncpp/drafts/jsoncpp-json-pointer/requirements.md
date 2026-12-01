# `Json::Pointer`: RFC 6901 JSON Pointer support

jsoncpp can address members with `Json::Path` (".a[0].b" syntax), but it has
no support for the standard **JSON Pointer** syntax (RFC 6901, `"/a/0/b"`) used
by JSON Patch, JSON Schema and OpenAPI. Add it.

## Where

- New public header **`include/json/pointer.h`** (include guard
  `JSON_POINTER_H_INCLUDED`), declaring everything in `namespace Json`.
- `include/json/json.h` must include it, so `#include <json/json.h>` is enough
  to use `Json::Pointer`.
- Header-only is fine. Do not change any build file (`CMakeLists.txt`,
  `meson.build`, …). The header must compile cleanly with
  `-Wall -Wextra -Wconversion -Wshadow -Wpedantic`.

## API: `class Json::Pointer`

```cpp
namespace Json {
class Pointer {
public:
  Pointer();                                   // the empty pointer (whole document)
  explicit Pointer(const String& text);        // parse
  const std::vector<String>& tokens() const;   // unescaped reference tokens
  static String escape(const String& token);
  String toString() const;
  const Value* find(const Value& root) const;
  const Value& resolve(const Value& root) const;
  Value& make(Value& root) const;
  bool remove(Value& root) const;
};
}
```

### Parsing: `explicit Pointer(const String& text)`

- `""` is the empty pointer: zero tokens; it refers to the whole document.
- Otherwise `text` must start with `'/'`; it is split at every `'/'` into
  reference tokens (so `"/"` has one empty token `""`, and `"/a//b"` has tokens
  `"a"`, `""`, `"b"`).
- Inside a token, `"~1"` decodes to `'/'` and `"~0"` decodes to `'~'`. Decoding
  is left to right in a single pass, so `"~01"` decodes to `"~1"` (not `"/"`).
- Errors (throw **`Json::RuntimeError`**; its `what()` must contain the quoted
  phrase so callers can tell the cases apart):
  - non-empty text not starting with `'/'` (e.g. `"a/b"`) — `"must be empty or
    start with '/'"`;
  - a `'~'` that is the last character (e.g. `"/a~"`) — `"dangling '~'"`;
  - a `'~'` followed by anything other than `'0'` or `'1'` (e.g. `"/a~2"`) —
    `"invalid escape"`.
- `Pointer()` is the empty pointer, the same as `Pointer("")`.

### `tokens()`, `escape()`, `toString()`

- `tokens()` returns the decoded tokens in order.
- `escape(token)` replaces every `'~'` with `"~0"` and every `'/'` with `"~1"`.
- `toString()` returns the concatenation of `"/" + escape(token)` for each
  token (`""` for the empty pointer). `Pointer(p.toString()).tokens() ==
  p.tokens()` always holds.

### Array indices

When a token is applied to an **array**, it is a valid index only if it is
`"0"` or a non-empty sequence of ASCII digits with no leading zero (`"01"`,
`"+1"`, `"-1"`, `" 1"`, `""` are not indices), and its value fits in
`Json::ArrayIndex`. Other tokens never match an array element (in `find`), with
the special `make` rules below for `"-"`.

### `const Value* find(const Value& root) const`

Walks the tokens from `root`: on an object, the token is a member name; on an
array, the token must be a valid index **smaller than the array size**. Returns
a pointer to the referenced value, or `nullptr` if any step does not exist
(missing member, invalid or out-of-range index, `"-"`, or a token applied to a
scalar or null). The empty pointer returns `&root`. Never throws.

### `const Value& resolve(const Value& root) const`

Like `find`, but returns a reference and throws **`Json::RuntimeError`** when
the value does not exist.

### `Value& make(Value& root) const`

Walks the tokens from `root`, creating what is missing, and returns a reference
to the referenced value:

- a **null** value on the way (including `root`) is first replaced by an empty
  object;
- on an object, the token is a member name (created as null if missing);
- on an array, `"-"` appends a new null element and refers to it; a valid index
  equal to the array size also appends a new null element; a valid index
  smaller than the size refers to the existing element; any other token (an
  index greater than the size, or a non-index) throws **`Json::RuntimeError`**;
- applying a token to a scalar (bool, number, string) throws
  **`Json::RuntimeError`**.

The empty pointer returns `root` itself unchanged (even if it is null).

### `bool remove(Value& root) const`

- The empty pointer throws **`Json::LogicError`** (the root cannot be removed).
- Otherwise finds the parent of the referenced value (as `find` would for all
  tokens but the last). If the parent is an object containing the last token
  as a member, that member is removed and `true` is returned. If the parent is
  an array and the last token is a valid index smaller than its size, that
  element is removed (later elements shift down) and `true` is returned.
- In every other case (missing parent, missing member, invalid or
  out-of-range index, scalar parent) nothing changes and `false` is returned.
