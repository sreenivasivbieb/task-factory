// Copyright 2007-2010 Baptiste Lepilleur and The JsonCpp Authors
// Distributed under MIT license, or public domain if desired and
// recognized in your jurisdiction.
// See file LICENSE for detail or copy at http://jsoncpp.sourceforge.net/LICENSE

#ifndef JSON_JSONLINES_H_INCLUDED
#define JSON_JSONLINES_H_INCLUDED

#if !defined(JSON_IS_AMALGAMATION)
#include "reader.h"
#include "value.h"
#include "writer.h"
#endif // if !defined(JSON_IS_AMALGAMATION)
#include <memory>
#include <string>
#include <vector>

namespace Json {

/// True if \p line holds only spaces and tabs (or nothing).
inline bool isBlankJsonLine(const String& line) {
  return line.find_first_not_of(" \t") == String::npos;
}

/** \brief Parses JSON Lines (one JSON value per line).
 *
 * Lines are separated by '\n'; a trailing '\r' is dropped; blank lines are
 * skipped. On the first invalid line, returns false and sets \p errs to
 * "line N: <reader message>" (N is 1-based); \p out then holds the values of
 * the lines before it.
 */
inline bool parseJsonLines(const String& text, std::vector<Value>& out,
                           String* errs = nullptr) {
  out.clear();
  if (errs != nullptr)
    errs->clear();
  CharReaderBuilder builder;
  builder["allowComments"] = false;
  builder["failIfExtra"] = true;
  std::unique_ptr<CharReader> reader(builder.newCharReader());
  size_t lineNumber = 0;
  size_t start = 0;
  for (;;) {
    const size_t newline = text.find('\n', start);
    const size_t stop = newline == String::npos ? text.size() : newline;
    String line = text.substr(start, stop - start);
    ++lineNumber;
    if (!line.empty() && line.back() == '\r')
      line.pop_back();
    if (!isBlankJsonLine(line)) {
      Value value;
      String message;
      if (!reader->parse(line.data(), line.data() + line.size(), &value,
                         &message)) {
        if (errs != nullptr)
          *errs = "line " + std::to_string(lineNumber) + ": " + message;
        return false;
      }
      out.push_back(value);
    }
    if (newline == String::npos)
      return true;
    start = newline + 1;
  }
}

/// Writes each value on its own line (compact, no comments), each followed
/// by '\n'.
inline String writeJsonLines(const std::vector<Value>& values) {
  StreamWriterBuilder builder;
  builder["indentation"] = "";
  builder["commentStyle"] = "None";
  String out;
  for (const Value& value : values) {
    out += writeString(builder, value);
    out += '\n';
  }
  return out;
}

} // namespace Json

#endif // JSON_JSONLINES_H_INCLUDED
