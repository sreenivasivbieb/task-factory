// Hidden tests for Json::computeStats / Json::ValueStats.
#include <json/json.h>

#include <cstdio>
#include <memory>
#include <stdexcept>
#include <string>

#define CHECK(cond)                                                            \
  do {                                                                         \
    if (!(cond))                                                               \
      throw std::runtime_error(std::string("CHECK failed: ") + #cond +         \
                               " (line " + std::to_string(__LINE__) + ")");    \
  } while (0)

#define CHECK_EQ(actual, expected)                                             \
  do {                                                                         \
    if (!((actual) == (expected)))                                             \
      throw std::runtime_error(std::string("CHECK_EQ failed: ") + #actual +    \
                               " == " + #expected + " (got " +                 \
                               std::to_string(actual) + ", line " +            \
                               std::to_string(__LINE__) + ")");                \
  } while (0)

static Json::Value J(const std::string& text) {
  Json::CharReaderBuilder builder;
  Json::Value out;
  std::string errs;
  std::unique_ptr<Json::CharReader> reader(builder.newCharReader());
  if (!reader->parse(text.data(), text.data() + text.size(), &out, &errs))
    throw std::runtime_error("bad test JSON: " + errs + " in " + text);
  return out;
}

static void test_default_is_zero() {
  const Json::ValueStats s;
  CHECK_EQ(s.nulls, 0u);
  CHECK_EQ(s.booleans, 0u);
  CHECK_EQ(s.ints, 0u);
  CHECK_EQ(s.uints, 0u);
  CHECK_EQ(s.reals, 0u);
  CHECK_EQ(s.strings, 0u);
  CHECK_EQ(s.arrays, 0u);
  CHECK_EQ(s.objects, 0u);
  CHECK_EQ(s.members, 0u);
  CHECK_EQ(s.elements, 0u);
  CHECK_EQ(s.maxDepth, 0u);
  CHECK_EQ(s.stringBytes, 0u);
  CHECK_EQ(s.keyBytes, 0u);
  CHECK_EQ(s.total(), 0u);
  CHECK_EQ(s.scalars(), 0u);
}

static void test_scalar_roots() {
  CHECK_EQ(Json::computeStats(Json::Value()).nulls, 1u);
  CHECK_EQ(Json::computeStats(Json::Value(true)).booleans, 1u);
  CHECK_EQ(Json::computeStats(Json::Value(-3)).ints, 1u);
  CHECK_EQ(Json::computeStats(Json::Value(3u)).uints, 1u);
  CHECK_EQ(Json::computeStats(Json::Value(2.5)).reals, 1u);
  const Json::ValueStats s = Json::computeStats(Json::Value("hello"));
  CHECK_EQ(s.strings, 1u);
  CHECK_EQ(s.stringBytes, 5u);
  CHECK_EQ(s.total(), 1u);
  CHECK_EQ(s.scalars(), 1u);
  CHECK_EQ(s.maxDepth, 0u);
}

static void test_each_scalar_type_counts_once() {
  const Json::ValueStats s = Json::computeStats(Json::Value(true));
  CHECK_EQ(s.nulls, 0u);
  CHECK_EQ(s.ints, 0u);
  CHECK_EQ(s.uints, 0u);
  CHECK_EQ(s.reals, 0u);
  CHECK_EQ(s.strings, 0u);
  CHECK_EQ(s.arrays, 0u);
  CHECK_EQ(s.objects, 0u);
}

static void test_mixed_array_counts() {
  Json::Value arr(Json::arrayValue);
  arr.append(Json::Value());
  arr.append(Json::Value(false));
  arr.append(Json::Value(true));
  arr.append(Json::Value(1));
  arr.append(Json::Value(-2));
  arr.append(Json::Value(7));
  arr.append(Json::Value(5u));
  arr.append(Json::Value(1.25));
  arr.append(Json::Value("ab"));
  const Json::ValueStats s = Json::computeStats(arr);
  CHECK_EQ(s.nulls, 1u);
  CHECK_EQ(s.booleans, 2u);
  CHECK_EQ(s.ints, 3u);
  CHECK_EQ(s.uints, 1u);
  CHECK_EQ(s.reals, 1u);
  CHECK_EQ(s.strings, 1u);
  CHECK_EQ(s.arrays, 1u);
  CHECK_EQ(s.objects, 0u);
  CHECK_EQ(s.elements, 9u);
  CHECK_EQ(s.members, 0u);
  CHECK_EQ(s.total(), 10u);
  CHECK_EQ(s.scalars(), 9u);
  CHECK_EQ(s.stringBytes, 2u);
  CHECK_EQ(s.maxDepth, 1u);
}

static void test_parsed_number_types() {
  const Json::ValueStats s = Json::computeStats(J("[5, -1, 1.5, 18446744073709551615, 0]"));
  CHECK_EQ(s.ints, 3u);
  CHECK_EQ(s.uints, 1u);
  CHECK_EQ(s.reals, 1u);
}

static void test_object_members_and_key_bytes() {
  const Json::ValueStats s = Json::computeStats(J(R"({"a":1,"bcd":"xy","ef":{"g":null}})"));
  CHECK_EQ(s.objects, 2u);
  CHECK_EQ(s.members, 4u);
  CHECK_EQ(s.keyBytes, 7u);
  CHECK_EQ(s.stringBytes, 2u);
  CHECK_EQ(s.nulls, 1u);
  CHECK_EQ(s.ints, 1u);
  CHECK_EQ(s.strings, 1u);
  CHECK_EQ(s.total(), 5u);
  CHECK_EQ(s.scalars(), 3u);
  CHECK_EQ(s.maxDepth, 2u);
}

static void test_depth_definitions() {
  CHECK_EQ(Json::maxDepth(J("[]")), 1u);
  CHECK_EQ(Json::maxDepth(J("{}")), 1u);
  CHECK_EQ(Json::maxDepth(J("[1,2,3]")), 1u);
  CHECK_EQ(Json::maxDepth(J(R"({"a":[1]})")), 2u);
  CHECK_EQ(Json::maxDepth(J("[[[]],1]")), 3u);
  CHECK_EQ(Json::maxDepth(J("[1,[[]]]")), 3u);
  CHECK_EQ(Json::maxDepth(J("[[1],[[2]],[3]]")), 3u);
  CHECK_EQ(Json::maxDepth(Json::Value(4)), 0u);
  CHECK_EQ(Json::maxDepth(Json::Value()), 0u);
}

static void test_depth_deep_chain() {
  Json::Value root(Json::arrayValue);
  Json::Value* cur = &root;
  for (int i = 0; i < 25; ++i)
    cur = &cur->append(Json::Value(Json::arrayValue));
  const Json::ValueStats s = Json::computeStats(root);
  CHECK_EQ(s.maxDepth, 26u);
  CHECK_EQ(s.arrays, 26u);
  CHECK_EQ(s.elements, 25u);
  CHECK_EQ(s.total(), 26u);
  CHECK_EQ(s.scalars(), 0u);
}

static void test_depth_from_object_siblings() {
  CHECK_EQ(Json::maxDepth(J(R"({"a":1,"b":{"c":{"d":{}}},"e":[]})")), 4u);
  CHECK_EQ(Json::maxDepth(J(R"({"z":{"y":[[1]]},"a":[]})")), 4u);
}

static void test_empty_containers() {
  const Json::ValueStats s = Json::computeStats(J(R"({"a":[],"b":{}})"));
  CHECK_EQ(s.objects, 2u);
  CHECK_EQ(s.arrays, 1u);
  CHECK_EQ(s.members, 2u);
  CHECK_EQ(s.elements, 0u);
  CHECK_EQ(s.keyBytes, 2u);
  CHECK_EQ(s.maxDepth, 2u);
  CHECK_EQ(s.total(), 3u);
  CHECK_EQ(s.scalars(), 0u);
}

static void test_string_bytes_with_embedded_nul() {
  Json::Value arr(Json::arrayValue);
  arr.append(Json::Value(std::string("a\0b", 3)));
  arr.append(Json::Value(""));
  arr.append(Json::Value("xyz"));
  const Json::ValueStats s = Json::computeStats(arr);
  CHECK_EQ(s.strings, 3u);
  CHECK_EQ(s.stringBytes, 6u);
}

static void test_key_bytes_with_embedded_nul_and_empty() {
  Json::Value obj(Json::objectValue);
  obj[std::string("k\0ey", 4)] = 1;
  obj[""] = 2;
  obj["long_key_name"] = "v";
  const Json::ValueStats s = Json::computeStats(obj);
  CHECK_EQ(s.keyBytes, 17u);
  CHECK_EQ(s.members, 3u);
  CHECK_EQ(s.stringBytes, 1u);
}

static void test_utf8_bytes_not_characters() {
  const Json::ValueStats s = Json::computeStats(J(R"({"é":"€"})"));
  CHECK_EQ(s.keyBytes, 2u);
  CHECK_EQ(s.stringBytes, 3u);
}

static void test_accumulate_adds_without_reset() {
  Json::ValueStats s;
  const unsigned d1 = Json::accumulateStats(J("[1,2]"), s);
  const unsigned d2 = Json::accumulateStats(J(R"({"a":{"b":"cc"}})"), s);
  CHECK_EQ(d1, 1u);
  CHECK_EQ(d2, 2u);
  CHECK_EQ(s.arrays, 1u);
  CHECK_EQ(s.objects, 2u);
  CHECK_EQ(s.ints, 2u);
  CHECK_EQ(s.strings, 1u);
  CHECK_EQ(s.elements, 2u);
  CHECK_EQ(s.members, 2u);
  CHECK_EQ(s.stringBytes, 2u);
  CHECK_EQ(s.keyBytes, 2u);
  CHECK_EQ(s.maxDepth, 0u);
  CHECK_EQ(s.total(), 6u);
}

static void test_accumulate_scalar_returns_zero() {
  Json::ValueStats s;
  CHECK_EQ(Json::accumulateStats(Json::Value("x"), s), 0u);
  CHECK_EQ(Json::accumulateStats(Json::Value(), s), 0u);
  CHECK_EQ(s.total(), 2u);
}

static void test_large_document() {
  Json::Value root(Json::objectValue);
  for (int i = 0; i < 50; ++i) {
    Json::Value item(Json::objectValue);
    item["id"] = i;
    item["tags"] = Json::Value(Json::arrayValue);
    item["tags"].append("t");
    item["tags"].append(i % 2 == 0);
    root["items"].append(item);
  }
  const Json::ValueStats s = Json::computeStats(root);
  CHECK_EQ(s.objects, 51u);
  CHECK_EQ(s.arrays, 51u);
  CHECK_EQ(s.ints, 50u);
  CHECK_EQ(s.booleans, 50u);
  CHECK_EQ(s.strings, 50u);
  CHECK_EQ(s.members, 101u);
  CHECK_EQ(s.elements, 150u);
  CHECK_EQ(s.stringBytes, 50u);
  CHECK_EQ(s.keyBytes, 5u + 50u * 6u);
  CHECK_EQ(s.maxDepth, 4u);
  CHECK_EQ(s.total(), 252u);
  CHECK_EQ(s.scalars(), 150u);
}

static void test_compute_does_not_modify_input() {
  const Json::Value doc = J(R"({"a":[1,{"b":2}]})");
  const Json::Value copy = doc;
  (void)Json::computeStats(doc);
  CHECK(doc == copy);
}

static void test_total_and_scalars_arithmetic() {
  Json::ValueStats s;
  s.nulls = 1;
  s.booleans = 2;
  s.ints = 3;
  s.uints = 4;
  s.reals = 5;
  s.strings = 6;
  s.arrays = 7;
  s.objects = 8;
  CHECK_EQ(s.total(), 36u);
  CHECK_EQ(s.scalars(), 21u);
}

static int failures = 0;

static void run(const char* name, void (*fn)()) {
  try {
    fn();
    std::printf("[PASS] %s\n", name);
  } catch (const std::exception& e) {
    ++failures;
    std::printf("[FAIL] %s: %s\n", name, e.what());
  } catch (...) {
    ++failures;
    std::printf("[FAIL] %s: unknown exception\n", name);
  }
}

int main() {
  run("default_is_zero", test_default_is_zero);
  run("scalar_roots", test_scalar_roots);
  run("each_scalar_type_counts_once", test_each_scalar_type_counts_once);
  run("mixed_array_counts", test_mixed_array_counts);
  run("parsed_number_types", test_parsed_number_types);
  run("object_members_and_key_bytes", test_object_members_and_key_bytes);
  run("depth_definitions", test_depth_definitions);
  run("depth_deep_chain", test_depth_deep_chain);
  run("depth_from_object_siblings", test_depth_from_object_siblings);
  run("empty_containers", test_empty_containers);
  run("string_bytes_with_embedded_nul", test_string_bytes_with_embedded_nul);
  run("key_bytes_with_embedded_nul_and_empty", test_key_bytes_with_embedded_nul_and_empty);
  run("utf8_bytes_not_characters", test_utf8_bytes_not_characters);
  run("accumulate_adds_without_reset", test_accumulate_adds_without_reset);
  run("accumulate_scalar_returns_zero", test_accumulate_scalar_returns_zero);
  run("large_document", test_large_document);
  run("compute_does_not_modify_input", test_compute_does_not_modify_input);
  run("total_and_scalars_arithmetic", test_total_and_scalars_arithmetic);
  std::fflush(stdout);
  return failures == 0 ? 0 : 1;
}
