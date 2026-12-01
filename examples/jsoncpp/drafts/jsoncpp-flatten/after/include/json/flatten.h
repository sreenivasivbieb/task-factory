// Copyright 2007-2010 Baptiste Lepilleur and The JsonCpp Authors
// Distributed under MIT license, or public domain if desired and
// recognized in your jurisdiction.
// See file LICENSE for detail or copy at http://jsoncpp.sourceforge.net/LICENSE

#ifndef JSON_FLATTEN_H_INCLUDED
#define JSON_FLATTEN_H_INCLUDED

#if !defined(JSON_IS_AMALGAMATION)
#include "value.h"
#endif // if !defined(JSON_IS_AMALGAMATION)
#include <string>
#include <vector>

namespace Json {

/// Recursive worker of Json::flatten; \p atRoot marks the top-level call.
inline void flattenInto(const Value& node, const String& prefix, bool atRoot,
                        const String& separator, Value& out) {
  if (node.isObject() && !node.empty()) {
    for (const String& name : node.getMemberNames()) {
      if (name.find(separator) != String::npos)
        throw RuntimeError("flatten: key '" + name +
                           "' contains the separator");
      flattenInto(node[name], atRoot ? name : prefix + separator + name, false,
                  separator, out);
    }
    return;
  }
  if (node.isArray() && !node.empty()) {
    for (ArrayIndex i = 0; i < node.size(); ++i) {
      const String index = std::to_string(i);
      flattenInto(node[i], atRoot ? index : prefix + separator + index, false,
                  separator, out);
    }
    return;
  }
  out[prefix] = node;
}

/** \brief Flattens nested objects and arrays into one object of leaves.
 *
 * Each leaf (a scalar, null, or an empty array/object) is stored under the
 * path of object keys and array indices joined by \p separator.
 */
inline Value flatten(const Value& root, const String& separator = ".") {
  if (separator.empty())
    throw LogicError("flatten: separator must not be empty");
  Value out(objectValue);
  if (root.isObject() && root.empty())
    return out;
  flattenInto(root, String(), true, separator, out);
  return out;
}

/// Splits \p path at every occurrence of \p separator.
inline std::vector<String> splitFlatPath(const String& path,
                                         const String& separator) {
  std::vector<String> parts;
  size_t start = 0;
  for (;;) {
    const size_t at = path.find(separator, start);
    if (at == String::npos) {
      parts.push_back(path.substr(start));
      return parts;
    }
    parts.push_back(path.substr(start, at - start));
    start = at + separator.size();
  }
}

/** \brief Rebuilds nested objects from a flattened object.
 *
 * Every path segment becomes an object key (arrays are not rebuilt). The
 * single key "" stands for a non-object root value.
 */
inline Value unflatten(const Value& flat, const String& separator = ".") {
  if (separator.empty())
    throw LogicError("unflatten: separator must not be empty");
  if (!flat.isObject())
    throw LogicError("unflatten: input must be an object");
  if (flat.isMember("")) {
    if (flat.size() != 1)
      throw RuntimeError("unflatten: the root key \"\" must be the only key");
    return flat[""];
  }
  Value root(objectValue);
  for (const String& path : flat.getMemberNames()) {
    const std::vector<String> parts = splitFlatPath(path, separator);
    Value* current = &root;
    for (size_t i = 0; i + 1 < parts.size(); ++i) {
      if (!current->isMember(parts[i])) {
        current = &((*current)[parts[i]] = Value(objectValue));
        continue;
      }
      Value& child = (*current)[parts[i]];
      if (!child.isObject())
        throw RuntimeError("unflatten: conflicting paths at '" + path + "'");
      current = &child;
    }
    const String& last = parts.back();
    if (current->isMember(last))
      throw RuntimeError("unflatten: conflicting paths at '" + path + "'");
    (*current)[last] = flat[path];
  }
  return root;
}

} // namespace Json

#endif // JSON_FLATTEN_H_INCLUDED
