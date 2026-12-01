// Copyright 2007-2010 Baptiste Lepilleur and The JsonCpp Authors
// Distributed under MIT license, or public domain if desired and
// recognized in your jurisdiction.
// See file LICENSE for detail or copy at http://jsoncpp.sourceforge.net/LICENSE

#ifndef JSON_POINTER_H_INCLUDED
#define JSON_POINTER_H_INCLUDED

#if !defined(JSON_IS_AMALGAMATION)
#include "value.h"
#endif // if !defined(JSON_IS_AMALGAMATION)
#include <vector>

namespace Json {

/** \brief RFC 6901 JSON Pointer.
 *
 * A pointer is either the empty string (the whole document) or a sequence of
 * reference tokens, each prefixed by '/'. Inside a token "~1" stands for '/'
 * and "~0" stands for '~'.
 */
class Pointer {
public:
  /// The empty pointer, which refers to the whole document.
  Pointer() = default;

  /// Parses \p text. Throws RuntimeError if the syntax is invalid.
  explicit Pointer(const String& text) {
    if (text.empty())
      return;
    if (text[0] != '/')
      throw RuntimeError("JSON pointer must be empty or start with '/': " +
                         text);
    String token;
    for (size_t i = 1; i <= text.size(); ++i) {
      if (i == text.size() || text[i] == '/') {
        tokens_.push_back(token);
        token.clear();
        continue;
      }
      const char c = text[i];
      if (c != '~') {
        token += c;
        continue;
      }
      if (i + 1 >= text.size())
        throw RuntimeError("JSON pointer has a dangling '~': " + text);
      const char next = text[i + 1];
      if (next == '0')
        token += '~';
      else if (next == '1')
        token += '/';
      else
        throw RuntimeError("JSON pointer has an invalid escape: " + text);
      ++i;
    }
  }

  /// The unescaped reference tokens, in order.
  const std::vector<String>& tokens() const { return tokens_; }

  /// Escapes one reference token ("~" -> "~0", "/" -> "~1").
  static String escape(const String& token) {
    String out;
    for (const char c : token) {
      if (c == '~')
        out += "~0";
      else if (c == '/')
        out += "~1";
      else
        out += c;
    }
    return out;
  }

  /// The pointer's string form: "/" + escape(token) for each token.
  String toString() const {
    String out;
    for (const String& token : tokens_)
      out += "/" + escape(token);
    return out;
  }

  /// The referenced value, or nullptr if it does not exist.
  const Value* find(const Value& root) const {
    const Value* current = &root;
    for (const String& token : tokens_) {
      if (current->isObject()) {
        current = current->find(token);
        if (current == nullptr)
          return nullptr;
      } else if (current->isArray()) {
        ArrayIndex index = 0;
        if (!parseIndex(token, index) || index >= current->size())
          return nullptr;
        current = &(*current)[index];
      } else {
        return nullptr;
      }
    }
    return current;
  }

  /// The referenced value. Throws RuntimeError if it does not exist.
  const Value& resolve(const Value& root) const {
    const Value* found = find(root);
    if (found == nullptr)
      throw RuntimeError("JSON pointer does not resolve: " + toString());
    return *found;
  }

  /// The referenced value, creating missing parts of the path.
  Value& make(Value& root) const {
    Value* current = &root;
    for (const String& token : tokens_) {
      if (current->isNull())
        *current = Value(objectValue);
      if (current->isObject()) {
        current = &(*current)[token];
      } else if (current->isArray()) {
        if (token == "-") {
          current = &current->append(Value());
          continue;
        }
        ArrayIndex index = 0;
        if (!parseIndex(token, index) || index > current->size())
          throw RuntimeError("JSON pointer index out of range: " + toString());
        if (index == current->size())
          current = &current->append(Value());
        else
          current = &(*current)[index];
      } else {
        throw RuntimeError("JSON pointer traverses a scalar: " + toString());
      }
    }
    return *current;
  }

  /// Removes the referenced value. Returns false if it does not exist.
  /// Throws LogicError for the empty (root) pointer.
  bool remove(Value& root) const {
    if (tokens_.empty())
      throw LogicError("cannot remove the root of a JSON document");
    Pointer parentPointer;
    parentPointer.tokens_.assign(tokens_.begin(), tokens_.end() - 1);
    const Value* found = parentPointer.find(root);
    if (found == nullptr)
      return false;
    Value* parent = const_cast<Value*>(found);
    const String& last = tokens_.back();
    Value removed;
    if (parent->isObject())
      return parent->removeMember(last, &removed);
    if (parent->isArray()) {
      ArrayIndex index = 0;
      if (!parseIndex(last, index) || index >= parent->size())
        return false;
      return parent->removeIndex(index, &removed);
    }
    return false;
  }

private:
  // a canonical array index: "0" or digits without a leading zero
  static bool parseIndex(const String& token, ArrayIndex& index) {
    if (token.empty() || token.size() > 10)
      return false;
    if (token.size() > 1 && token[0] == '0')
      return false;
    unsigned long long value = 0;
    for (const char c : token) {
      if (c < '0' || c > '9')
        return false;
      value = value * 10 + static_cast<unsigned long long>(c - '0');
    }
    if (value > static_cast<unsigned long long>(Value::maxUInt))
      return false;
    index = static_cast<ArrayIndex>(value);
    return true;
  }

  std::vector<String> tokens_;
};

} // namespace Json

#endif // JSON_POINTER_H_INCLUDED
