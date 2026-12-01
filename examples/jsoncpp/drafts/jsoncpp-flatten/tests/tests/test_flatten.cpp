// Hidden tests for Json::flatten / Json::unflatten.
#include <json/json.h>

#include <cstdio>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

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
                               " == " + #expected + " (line " +                \
                               std::to_string(__LINE__) + ")");                \
  } while (0)

#define CHECK_THROWS(ExcType, expr)                                            \
  do {                                                                         \
    bool thrown_ = false;                                                      \
    try {                                                                      \
      (void)(expr);                                                            \
    } catch (const ExcType&) {                                                 \
      thrown_ = true;                                                          \
    }                                                                          \
    if (!thrown_)                                                              \
      throw std::runtime_error(std::string("expected ") + #ExcType +           \
                               " from " + #expr + " (line " +                  \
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

static void test_flatten_nested_objects() {
  CHECK_EQ(Json::flatten(J(R"({"a":{"b":{"c":1},"d":"x"},"e":true})")),
           J(R"({"a.b.c":1,"a.d":"x","e":true})"));
}

static void test_flatten_arrays_use_indices() {
  CHECK_EQ(Json::flatten(J(R"({"a":{"b":[10,{"c":true}]}})")), J(R"({"a.b.0":10,"a.b.1.c":true})"));
  const Json::Value flat = Json::flatten(J(R"({"l":[0,1,2,3,4,5,6,7,8,9,10,11]})"));
  CHECK_EQ(flat.size(), 12u);
  CHECK_EQ(flat["l.0"].asInt(), 0);
  CHECK_EQ(flat["l.11"].asInt(), 11);
  CHECK(!flat.isMember("l.12"));
}

static void test_flatten_root_array() {
  CHECK_EQ(Json::flatten(J(R"([1,[2,3],{"k":4}])")), J(R"({"0":1,"1.0":2,"1.1":3,"2.k":4})"));
}

static void test_flatten_empty_containers_are_leaves() {
  CHECK_EQ(Json::flatten(J(R"({"a":[],"b":{},"c":{"d":[]}})")), J(R"({"a":[],"b":{},"c.d":[]})"));
}

static void test_flatten_null_and_scalars_kept() {
  const Json::Value flat = Json::flatten(J(R"({"n":null,"f":1.5,"s":"","z":0,"b":false})"));
  CHECK_EQ(flat, J(R"({"n":null,"f":1.5,"s":"","z":0,"b":false})"));
  CHECK(flat["n"].isNull());
  CHECK(flat.isMember("n"));
}

static void test_flatten_root_leaf_cases() {
  CHECK_EQ(Json::flatten(J("{}")), J("{}"));
  CHECK_EQ(Json::flatten(J("{}")).size(), 0u);
  CHECK_EQ(Json::flatten(Json::Value(7)), J(R"({"":7})"));
  CHECK_EQ(Json::flatten(Json::Value()), J(R"({"":null})"));
  CHECK_EQ(Json::flatten(J("[]")), J(R"({"":[]})"));
  CHECK_EQ(Json::flatten(Json::Value("s")), J(R"({"":"s"})"));
}

static void test_flatten_custom_separators() {
  const Json::Value doc = J(R"({"a":{"b":[1,{"c":2}]}})");
  CHECK_EQ(Json::flatten(doc, "/"), J(R"({"a/b/0":1,"a/b/1/c":2})"));
  CHECK_EQ(Json::flatten(doc, "::"), J(R"({"a::b::0":1,"a::b::1::c":2})"));
  CHECK_EQ(Json::flatten(J(R"({"x.y":{"z":1}})"), "/"), J(R"({"x.y/z":1})"));
}

static void test_flatten_empty_member_name() {
  CHECK_EQ(Json::flatten(J(R"({"":{"x":1},"y":{"":2}})")), J(R"({".x":1,"y.":2})"));
}

static void test_flatten_key_with_separator_throws() {
  CHECK_THROWS(Json::RuntimeError, Json::flatten(J(R"({"a.b":1})")));
  CHECK_THROWS(Json::RuntimeError, Json::flatten(J(R"({"ok":{"deep":{"x.y":1}}})")));
  CHECK_THROWS(Json::RuntimeError, Json::flatten(J(R"({"a::b":1})"), "::"));
  CHECK_EQ(Json::flatten(J(R"({"a:b":1})"), "::"), J(R"({"a:b":1})"));
}

static void test_flatten_empty_separator_logic_error() {
  CHECK_THROWS(Json::LogicError, Json::flatten(J(R"({"a":1})"), ""));
  CHECK_THROWS(Json::LogicError, Json::flatten(J("{}"), ""));
  CHECK_THROWS(Json::LogicError, Json::flatten(Json::Value(1), ""));
}

static void test_split_flat_path() {
  CHECK_EQ(Json::splitFlatPath("a.b.c", "."), (std::vector<std::string>{"a", "b", "c"}));
  CHECK_EQ(Json::splitFlatPath("a::b::", "::"), (std::vector<std::string>{"a", "b", ""}));
  CHECK_EQ(Json::splitFlatPath("plain", "."), (std::vector<std::string>{"plain"}));
  CHECK_EQ(Json::splitFlatPath("a..b", "."), (std::vector<std::string>{"a", "", "b"}));
  CHECK_EQ(Json::splitFlatPath(".x", "."), (std::vector<std::string>{"", "x"}));
  CHECK_EQ(Json::splitFlatPath("", "."), (std::vector<std::string>{""}));
}

static void test_unflatten_basic() {
  CHECK_EQ(Json::unflatten(J(R"({"a.b.c":1,"a.d":"x","e":true})")), J(R"({"a":{"b":{"c":1},"d":"x"},"e":true})"));
}

static void test_unflatten_numeric_segments_are_keys() {
  CHECK_EQ(Json::unflatten(J(R"({"l.0":"a","l.1":"b"})")), J(R"({"l":{"0":"a","1":"b"}})"));
}

static void test_unflatten_custom_separator_and_empty_segments() {
  CHECK_EQ(Json::unflatten(J(R"({"a::b":1,"a::c::d":2})"), "::"), J(R"({"a":{"b":1,"c":{"d":2}}})"));
  CHECK_EQ(Json::unflatten(J(R"({"a..b":1})")), J(R"({"a":{"":{"b":1}}})"));
  CHECK_EQ(Json::unflatten(J(R"({"a.b":1})"), "/"), J(R"({"a.b":1})"));
}

static void test_unflatten_root_key() {
  CHECK_EQ(Json::unflatten(J(R"({"":5})")), Json::Value(5));
  CHECK_EQ(Json::unflatten(J(R"({"":[1,2]})")), J("[1,2]"));
  CHECK_THROWS(Json::RuntimeError, Json::unflatten(J(R"({"":1,"a":2})")));
  CHECK_EQ(Json::unflatten(J("{}")), J("{}"));
}

static void test_unflatten_errors() {
  CHECK_THROWS(Json::LogicError, Json::unflatten(J("[1]")));
  CHECK_THROWS(Json::LogicError, Json::unflatten(Json::Value(3)));
  CHECK_THROWS(Json::LogicError, Json::unflatten(J(R"({"a":1})"), ""));
}

static void test_unflatten_conflicts() {
  CHECK_THROWS(Json::RuntimeError, Json::unflatten(J(R"({"a":1,"a.b":2})")));
  CHECK_THROWS(Json::RuntimeError, Json::unflatten(J(R"({"a":null,"a.b":2})")));
  CHECK_THROWS(Json::RuntimeError, Json::unflatten(J(R"({"a.b":1,"a.b.c":2})")));
  CHECK_THROWS(Json::RuntimeError, Json::unflatten(J(R"({"a":[1],"a.b":2})")));
}

static void test_unflatten_extends_empty_object_leaf() {
  CHECK_EQ(Json::unflatten(J(R"({"a":{},"a.b":1})")), J(R"({"a":{"b":1}})"));
}

static void test_roundtrip_object_documents() {
  const char* docs[] = {
      R"({"a":{"b":{"c":1},"d":"x"},"e":true})",
      R"({"cfg":{"db":{"host":"h","port":5432,"opts":{}},"cache":[]},"n":null})",
      R"({"x":{"y":{"z":{"w":{"v":0.25}}}}})",
  };
  for (const char* text : docs) {
    const Json::Value doc = J(text);
    CHECK_EQ(Json::unflatten(Json::flatten(doc)), doc);
    CHECK_EQ(Json::unflatten(Json::flatten(doc, "/"), "/"), doc);
  }
  CHECK_EQ(Json::unflatten(Json::flatten(Json::Value(9))), Json::Value(9));
}

static void test_flatten_does_not_modify_input() {
  const Json::Value doc = J(R"({"a":{"b":[1,2]}})");
  const Json::Value copy = doc;
  (void)Json::flatten(doc);
  CHECK_EQ(doc, copy);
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
  run("flatten_nested_objects", test_flatten_nested_objects);
  run("flatten_arrays_use_indices", test_flatten_arrays_use_indices);
  run("flatten_root_array", test_flatten_root_array);
  run("flatten_empty_containers_are_leaves", test_flatten_empty_containers_are_leaves);
  run("flatten_null_and_scalars_kept", test_flatten_null_and_scalars_kept);
  run("flatten_root_leaf_cases", test_flatten_root_leaf_cases);
  run("flatten_custom_separators", test_flatten_custom_separators);
  run("flatten_empty_member_name", test_flatten_empty_member_name);
  run("flatten_key_with_separator_throws", test_flatten_key_with_separator_throws);
  run("flatten_empty_separator_logic_error", test_flatten_empty_separator_logic_error);
  run("split_flat_path", test_split_flat_path);
  run("unflatten_basic", test_unflatten_basic);
  run("unflatten_numeric_segments_are_keys", test_unflatten_numeric_segments_are_keys);
  run("unflatten_custom_separator_and_empty_segments", test_unflatten_custom_separator_and_empty_segments);
  run("unflatten_root_key", test_unflatten_root_key);
  run("unflatten_errors", test_unflatten_errors);
  run("unflatten_conflicts", test_unflatten_conflicts);
  run("unflatten_extends_empty_object_leaf", test_unflatten_extends_empty_object_leaf);
  run("roundtrip_object_documents", test_roundtrip_object_documents);
  run("flatten_does_not_modify_input", test_flatten_does_not_modify_input);
  std::fflush(stdout);
  return failures == 0 ? 0 : 1;
}
