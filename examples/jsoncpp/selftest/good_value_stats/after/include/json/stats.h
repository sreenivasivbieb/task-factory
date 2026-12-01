// Copyright 2007-2010 Baptiste Lepilleur and The JsonCpp Authors
// Distributed under MIT license, or public domain if desired and
// recognized in your jurisdiction.
// See file LICENSE for detail or copy at http://jsoncpp.sourceforge.net/LICENSE

#ifndef JSON_STATS_H_INCLUDED
#define JSON_STATS_H_INCLUDED

#if !defined(JSON_IS_AMALGAMATION)
#include "value.h"
#endif // if !defined(JSON_IS_AMALGAMATION)
#include <cstddef>

namespace Json {

/// Structural statistics of a Json::Value tree (see Json::computeStats).
struct ValueStats {
  ArrayIndex nulls = 0;
  ArrayIndex booleans = 0;
  ArrayIndex ints = 0;
  ArrayIndex uints = 0;
  ArrayIndex reals = 0;
  ArrayIndex strings = 0;
  ArrayIndex arrays = 0;
  ArrayIndex objects = 0;
  /// Total number of members over all objects.
  ArrayIndex members = 0;
  /// Total number of elements over all arrays.
  ArrayIndex elements = 0;
  /// Nesting depth: 0 for a scalar root, 1 for a container without
  /// containers inside, and so on.
  unsigned maxDepth = 0;
  /// Bytes in all string values (embedded NULs included).
  size_t stringBytes = 0;
  /// Bytes in all object member names.
  size_t keyBytes = 0;

  /// Number of values counted (every node of the tree, root included).
  ArrayIndex total() const {
    return nulls + booleans + ints + uints + reals + strings + arrays + objects;
  }
  /// Number of scalar values (null, booleans, numbers and strings).
  ArrayIndex scalars() const { return total() - arrays - objects; }
};

/// Visits \p node, accumulating into \p stats; returns the depth of \p node.
inline unsigned accumulateStats(const Value& node, ValueStats& stats) {
  switch (node.type()) {
  case nullValue:
    ++stats.nulls;
    return 0;
  case booleanValue:
    ++stats.booleans;
    return 0;
  case intValue:
    ++stats.ints;
    return 0;
  case uintValue:
    ++stats.uints;
    return 0;
  case realValue:
    ++stats.reals;
    return 0;
  case stringValue: {
    ++stats.strings;
    char const* begin = nullptr;
    char const* end = nullptr;
    if (node.getString(&begin, &end))
      stats.stringBytes += static_cast<size_t>(end - begin);
    return 0;
  }
  case arrayValue: {
    ++stats.arrays;
    stats.elements += node.size();
    unsigned deepest = 0;
    for (ArrayIndex i = 0; i < node.size(); ++i) {
      const unsigned d = accumulateStats(node[i], stats);
      if (d > deepest)
        deepest = d;
    }
    return deepest + 1;
  }
  case objectValue: {
    ++stats.objects;
    stats.members += node.size();
    unsigned deepest = 0;
    for (auto it = node.begin(); it != node.end(); ++it) {
      stats.keyBytes += it.name().size();
      const unsigned d = accumulateStats(*it, stats);
      if (d > deepest)
        deepest = d;
    }
    return deepest + 1;
  }
  }
  return 0;
}

/// Computes structural statistics of the whole tree rooted at \p root.
inline ValueStats computeStats(const Value& root) {
  ValueStats stats;
  stats.maxDepth = accumulateStats(root, stats);
  return stats;
}

/// Shorthand for computeStats(root).maxDepth.
inline unsigned maxDepth(const Value& root) {
  return computeStats(root).maxDepth;
}

} // namespace Json

#endif // JSON_STATS_H_INCLUDED
