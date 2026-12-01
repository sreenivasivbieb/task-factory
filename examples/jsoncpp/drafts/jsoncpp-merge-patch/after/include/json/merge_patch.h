// Copyright 2007-2010 Baptiste Lepilleur and The JsonCpp Authors
// Distributed under MIT license, or public domain if desired and
// recognized in your jurisdiction.
// See file LICENSE for detail or copy at http://jsoncpp.sourceforge.net/LICENSE

#ifndef JSON_MERGE_PATCH_H_INCLUDED
#define JSON_MERGE_PATCH_H_INCLUDED

#if !defined(JSON_IS_AMALGAMATION)
#include "value.h"
#endif // if !defined(JSON_IS_AMALGAMATION)

namespace Json {

/** \brief Applies an RFC 7386 JSON Merge Patch to \p target in place.
 *
 * A non-object patch replaces the target. An object patch turns a non-object
 * target into an empty object, then for each member: null removes the member,
 * anything else is merged recursively into it.
 */
inline void applyMergePatch(Value& target, const Value& patch) {
  if (!patch.isObject()) {
    target = patch;
    return;
  }
  if (!target.isObject())
    target = Value(objectValue);
  for (const String& name : patch.getMemberNames()) {
    const Value& item = patch[name];
    if (item.isNull())
      target.removeMember(name);
    else
      applyMergePatch(target[name], item);
  }
}

/// True if \p value is an object that has a null member at any object depth
/// (arrays are not searched: merge patches replace arrays wholesale).
inline bool mergePatchHasNullMember(const Value& value) {
  if (!value.isObject())
    return false;
  for (const String& name : value.getMemberNames()) {
    const Value& item = value[name];
    if (item.isNull() || mergePatchHasNullMember(item))
      return true;
  }
  return false;
}

/** \brief Computes a merge patch that turns \p source into \p target.
 *
 * applyMergePatch(copy of source, result) yields target. Throws LogicError when
 * target needs a null member that a merge patch cannot express.
 */
inline Value createMergePatch(const Value& source, const Value& target) {
  if (!source.isObject() || !target.isObject()) {
    if (mergePatchHasNullMember(target))
      throw LogicError("merge patch cannot express a null member");
    return target;
  }
  Value patch(objectValue);
  for (const String& name : source.getMemberNames()) {
    if (!target.isMember(name))
      patch[name] = Value(nullValue);
  }
  for (const String& name : target.getMemberNames()) {
    const Value& to = target[name];
    const Value* from = source.find(name);
    if (from != nullptr && *from == to)
      continue;
    if (to.isNull())
      throw LogicError("merge patch cannot set member '" + name + "' to null");
    if (from != nullptr && from->isObject() && to.isObject()) {
      patch[name] = createMergePatch(*from, to);
    } else {
      if (mergePatchHasNullMember(to))
        throw LogicError("merge patch cannot express a null member");
      patch[name] = to;
    }
  }
  return patch;
}

} // namespace Json

#endif // JSON_MERGE_PATCH_H_INCLUDED
