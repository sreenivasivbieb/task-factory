# JSON Lines (NDJSON) support for jsoncpp

Logs, data exports and streaming APIs commonly use **JSON Lines**: one complete
JSON value per line. jsoncpp can parse one document at a time, but has no
helper to read or write JSON Lines with useful (line-numbered) errors. Add one.

## Where

- New public header **`include/json/jsonlines.h`** (include guard
  `JSON_JSONLINES_H_INCLUDED`), everything in `namespace Json`.
- `include/json/json.h` must include it, so `#include <json/json.h>` is enough.
- Header-only is fine. Do not change any build file (`CMakeLists.txt`,
  `meson.build`, …). The header must compile cleanly with
  `-Wall -Wextra -Wconversion -Wshadow -Wpedantic`.

## API

```cpp
namespace Json {
bool   isBlankJsonLine(const String& line);
bool   parseJsonLines(const String& text, std::vector<Value>& out,
                      String* errs = nullptr);
String writeJsonLines(const std::vector<Value>& values);
}
```

### `bool Json::isBlankJsonLine(const String& line)`

`true` if `line` is empty or contains only spaces (`' '`) and tabs (`'\t'`);
any other character (including `'\r'`) makes it non-blank.

### `bool Json::parseJsonLines(const String& text, std::vector<Value>& out, String* errs = nullptr)`

- First clears `out`, and clears `*errs` when `errs` is not null.
- Splits `text` into lines at every `'\n'`. Lines are numbered from **1**. The
  piece after the last `'\n'` is also a line (so a trailing newline produces a
  final empty line, and text without a trailing newline still has its last
  line parsed). If a line ends with `'\r'`, that one `'\r'` is removed first
  (CRLF input works).
- Lines for which `isBlankJsonLine` is true are skipped (but still counted for
  numbering).
- Every other line must contain **exactly one** JSON value. It is parsed with a
  `Json::CharReaderBuilder` reader using the default settings except
  `allowComments = false` and `failIfExtra = true` — so comments and a second
  value on the same line are errors; a scalar (number, string, `true`, `null`)
  is a valid line; a value split across several lines is an error on its first
  line.
- Parsed values are appended to `out` in order and `true` is returned.
- On the **first** line that fails to parse: stop, return `false`, leave in
  `out` the values of the lines before it, and, when `errs` is not null, set
  `*errs` to `"line " + N + ": " + <the reader's error message>` where `N` is
  that line's number in decimal (e.g. `"line 3: * Line 1, Column 3 ..."`).
- An empty `text`, or text with only blank lines, returns `true` with an empty
  `out`. Never throws for any input.

### `String Json::writeJsonLines(const std::vector<Value>& values)`

Returns the concatenation, for each value in order, of the value written with
`Json::writeString` using a `Json::StreamWriterBuilder` whose
`"indentation"` setting is `""` and `"commentStyle"` is `"None"`, followed by
one `'\n'`. With these settings jsoncpp writes each value on a single line with
no spaces (`{"a":1,"b":[true,null]}`), escapes control characters inside
strings (a newline in a string is written as `\n`), and drops comments.
An empty vector gives the empty string.

Writing then parsing round-trips: `parseJsonLines(writeJsonLines(v), out)`
returns `true` and `out == v`.
