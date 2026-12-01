// Hidden tests for Json::Pointer (RFC 6901).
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

static Json::Value parse(const std::string& text) {
  Json::CharReaderBuilder builder;
  Json::Value out;
  std::string errs;
  std::unique_ptr<Json::CharReader> reader(builder.newCharReader());
  if (!reader->parse(text.data(), text.data() + text.size(), &out, &errs))
    throw std::runtime_error("bad test JSON: " + errs);
  return out;
}

static Json::Value doc() {
  return parse(R"({"foo":["bar","baz"],"":0,"a/b":1,"c%d":2,"e^f":3,"g|h":4,"i\\j":5,"k\"l":6," ":7,"m~n":8,"nested":{"list":[{"id":10},{"id":11}]}})");
}

static std::vector<std::string> toks(const Json::Pointer& p) {
  return std::vector<std::string>(p.tokens().begin(), p.tokens().end());
}

static void test_parse_empty_and_default() {
  CHECK(Json::Pointer("").tokens().empty());
  CHECK(Json::Pointer().tokens().empty());
  CHECK_EQ(Json::Pointer().toString(), std::string(""));
}

static void test_parse_tokens_and_empty_tokens() {
  CHECK_EQ(toks(Json::Pointer("/foo/0")), (std::vector<std::string>{"foo", "0"}));
  CHECK_EQ(toks(Json::Pointer("/")), (std::vector<std::string>{""}));
  CHECK_EQ(toks(Json::Pointer("/a//b")), (std::vector<std::string>{"a", "", "b"}));
  CHECK_EQ(toks(Json::Pointer("/a/")), (std::vector<std::string>{"a", ""}));
}

static void test_parse_escapes() {
  CHECK_EQ(toks(Json::Pointer("/a~1b")), (std::vector<std::string>{"a/b"}));
  CHECK_EQ(toks(Json::Pointer("/m~0n")), (std::vector<std::string>{"m~n"}));
  CHECK_EQ(toks(Json::Pointer("/~01")), (std::vector<std::string>{"~1"}));
  CHECK_EQ(toks(Json::Pointer("/~10")), (std::vector<std::string>{"/0"}));
  CHECK_EQ(toks(Json::Pointer("/~0~1~1~0")), (std::vector<std::string>{"~//~"}));
}

static void test_parse_errors() {
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("a/b"));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("#/a"));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/a~"));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/a~2"));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/~a"));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("~"));
}

static std::string parseError(const std::string& text) {
  try {
    Json::Pointer p(text);
  } catch (const Json::RuntimeError& e) {
    return e.what();
  }
  return "<no error>";
}

static void test_parse_error_messages() {
  CHECK(parseError("a/b").find("must be empty or start with '/'") != std::string::npos);
  CHECK(parseError("/a~").find("dangling '~'") != std::string::npos);
  CHECK(parseError("/x/~").find("dangling '~'") != std::string::npos);
  CHECK(parseError("/a~2").find("invalid escape") != std::string::npos);
  CHECK(parseError("/~x/b").find("invalid escape") != std::string::npos);
  CHECK(parseError("/a~2").find("dangling") == std::string::npos);
  CHECK(parseError("/a~").find("invalid escape") == std::string::npos);
  CHECK_EQ(parseError("/ok~0~1"), std::string("<no error>"));
}

static void test_escape_and_to_string_roundtrip() {
  CHECK_EQ(Json::Pointer::escape("a/b~c"), std::string("a~1b~0c"));
  CHECK_EQ(Json::Pointer::escape("plain"), std::string("plain"));
  CHECK_EQ(Json::Pointer::escape("~/"), std::string("~0~1"));
  CHECK_EQ(Json::Pointer("/a~1b/~0/x").toString(), std::string("/a~1b/~0/x"));
  CHECK_EQ(Json::Pointer("/").toString(), std::string("/"));
  const Json::Pointer p("/~01/a~1b//z");
  CHECK_EQ(toks(Json::Pointer(p.toString())), toks(p));
}

static void test_rfc_examples_resolve() {
  const Json::Value d = doc();
  CHECK_EQ(Json::Pointer("").resolve(d), d);
  CHECK_EQ(Json::Pointer("/foo").resolve(d), parse(R"(["bar","baz"])"));
  CHECK_EQ(Json::Pointer("/foo/0").resolve(d).asString(), std::string("bar"));
  CHECK_EQ(Json::Pointer("/").resolve(d).asInt(), 0);
  CHECK_EQ(Json::Pointer("/a~1b").resolve(d).asInt(), 1);
  CHECK_EQ(Json::Pointer("/c%d").resolve(d).asInt(), 2);
  CHECK_EQ(Json::Pointer("/i\\j").resolve(d).asInt(), 5);
  CHECK_EQ(Json::Pointer("/k\"l").resolve(d).asInt(), 6);
  CHECK_EQ(Json::Pointer("/ ").resolve(d).asInt(), 7);
  CHECK_EQ(Json::Pointer("/m~0n").resolve(d).asInt(), 8);
}

static void test_find_nested_and_root_identity() {
  const Json::Value d = doc();
  CHECK(Json::Pointer("").find(d) == &d);
  const Json::Value* id = Json::Pointer("/nested/list/1/id").find(d);
  CHECK(id != nullptr);
  CHECK_EQ(id->asInt(), 11);
  CHECK(Json::Pointer("/nested/list/0/id").find(d) == &d["nested"]["list"][0]["id"]);
}

static void test_find_missing_returns_null() {
  const Json::Value d = doc();
  CHECK(Json::Pointer("/nope").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/0/x").find(d) == nullptr);
  CHECK(Json::Pointer("/nested/list/0/id/deeper").find(d) == nullptr);
  CHECK(Json::Pointer("/a~1b/x").find(Json::Value()) == nullptr);
}

static void test_find_array_index_boundaries() {
  const Json::Value d = doc();
  CHECK(Json::Pointer("/foo/1").find(d) != nullptr);
  CHECK_EQ(Json::Pointer("/foo/1").find(d)->asString(), std::string("baz"));
  CHECK(Json::Pointer("/foo/2").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/-").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/01").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/00").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/-1").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/+1").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/1a").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/99999999999").find(d) == nullptr);
  CHECK(Json::Pointer("/foo/4294967296").find(d) == nullptr);
}

static void test_find_zero_index_and_large_array() {
  Json::Value arr(Json::arrayValue);
  for (int i = 0; i < 12; ++i)
    arr.append(i * 3);
  CHECK_EQ(Json::Pointer("/0").find(arr)->asInt(), 0);
  CHECK_EQ(Json::Pointer("/10").find(arr)->asInt(), 30);
  CHECK_EQ(Json::Pointer("/11").find(arr)->asInt(), 33);
  CHECK(Json::Pointer("/12").find(arr) == nullptr);
}

static void test_object_member_named_like_index() {
  const Json::Value obj = parse(R"({"0":"zero","01":"lead","-":"dash"})");
  CHECK_EQ(Json::Pointer("/0").resolve(obj).asString(), std::string("zero"));
  CHECK_EQ(Json::Pointer("/01").resolve(obj).asString(), std::string("lead"));
  CHECK_EQ(Json::Pointer("/-").resolve(obj).asString(), std::string("dash"));
}

static void test_resolve_missing_throws() {
  const Json::Value d = doc();
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/missing").resolve(d));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/foo/5").resolve(d));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/foo/0/0").resolve(d));
}

static void test_make_creates_objects_from_null() {
  Json::Value root;
  Json::Pointer("/a/b/c").make(root) = 42;
  CHECK_EQ(root, parse(R"({"a":{"b":{"c":42}}})"));
  Json::Pointer("/a/x").make(root) = "y";
  CHECK_EQ(root["a"]["x"].asString(), std::string("y"));
  CHECK_EQ(root["a"]["b"]["c"].asInt(), 42);
}

static void test_make_existing_returns_same_value() {
  Json::Value d = doc();
  Json::Value& v = Json::Pointer("/foo/1").make(d);
  CHECK(&v == &d["foo"][1]);
  CHECK_EQ(d["foo"].size(), 2u);
  Json::Value root;
  CHECK(&Json::Pointer("").make(root) == &root);
  CHECK(root.isNull());
}

static void test_make_array_append_rules() {
  Json::Value d = parse(R"({"list":[1,2]})");
  Json::Pointer("/list/-").make(d) = 3;
  CHECK_EQ(d["list"], parse("[1,2,3]"));
  Json::Pointer("/list/3").make(d) = 4;
  CHECK_EQ(d["list"], parse("[1,2,3,4]"));
  Json::Pointer("/list/0").make(d) = 100;
  CHECK_EQ(d["list"], parse("[100,2,3,4]"));
  Json::Pointer("/list/-/k").make(d) = true;
  CHECK_EQ(d["list"][4], parse(R"({"k":true})"));
}

static void test_make_errors() {
  Json::Value d = parse(R"({"list":[1,2],"s":"str","n":5})");
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/list/3").make(d));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/list/x").make(d));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/list/01").make(d));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/s/a").make(d));
  CHECK_THROWS(Json::RuntimeError, Json::Pointer("/n/0").make(d));
  CHECK_EQ(d["list"].size(), 2u);
}

static void test_remove_object_member() {
  Json::Value d = doc();
  CHECK(Json::Pointer("/a~1b").remove(d));
  CHECK(!d.isMember("a/b"));
  CHECK(Json::Pointer("/nested/list/0/id").remove(d));
  CHECK_EQ(d["nested"]["list"][0], Json::Value(Json::objectValue));
  CHECK(!Json::Pointer("/a~1b").remove(d));
}

static void test_remove_array_element_shifts() {
  Json::Value d = parse(R"({"list":[10,20,30]})");
  CHECK(Json::Pointer("/list/1").remove(d));
  CHECK_EQ(d["list"], parse("[10,30]"));
  CHECK(Json::Pointer("/list/1").remove(d));
  CHECK_EQ(d["list"], parse("[10]"));
  CHECK(!Json::Pointer("/list/1").remove(d));
  CHECK(Json::Pointer("/list/0").remove(d));
  CHECK_EQ(d["list"].size(), 0u);
}

static void test_remove_false_cases() {
  Json::Value d = parse(R"({"list":[1,2],"s":"x"})");
  const Json::Value before = d;
  CHECK(!Json::Pointer("/missing/x").remove(d));
  CHECK(!Json::Pointer("/list/2").remove(d));
  CHECK(!Json::Pointer("/list/-").remove(d));
  CHECK(!Json::Pointer("/list/01").remove(d));
  CHECK(!Json::Pointer("/s/0").remove(d));
  CHECK(!Json::Pointer("/nope").remove(d));
  CHECK_EQ(d, before);
}

static void test_remove_root_throws_logic_error() {
  Json::Value d = doc();
  CHECK_THROWS(Json::LogicError, Json::Pointer("").remove(d));
  CHECK_THROWS(Json::LogicError, Json::Pointer().remove(d));
  CHECK(Json::Pointer("/").remove(d));
  CHECK(!d.isMember(""));
}

static void test_find_on_scalar_root() {
  const Json::Value s("text");
  CHECK(Json::Pointer("").find(s) == &s);
  CHECK(Json::Pointer("/0").find(s) == nullptr);
  CHECK(Json::Pointer("/x").find(Json::Value(3)) == nullptr);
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
  run("parse_empty_and_default", test_parse_empty_and_default);
  run("parse_tokens_and_empty_tokens", test_parse_tokens_and_empty_tokens);
  run("parse_escapes", test_parse_escapes);
  run("parse_errors", test_parse_errors);
  run("parse_error_messages", test_parse_error_messages);
  run("escape_and_to_string_roundtrip", test_escape_and_to_string_roundtrip);
  run("rfc_examples_resolve", test_rfc_examples_resolve);
  run("find_nested_and_root_identity", test_find_nested_and_root_identity);
  run("find_missing_returns_null", test_find_missing_returns_null);
  run("find_array_index_boundaries", test_find_array_index_boundaries);
  run("find_zero_index_and_large_array", test_find_zero_index_and_large_array);
  run("object_member_named_like_index", test_object_member_named_like_index);
  run("resolve_missing_throws", test_resolve_missing_throws);
  run("make_creates_objects_from_null", test_make_creates_objects_from_null);
  run("make_existing_returns_same_value", test_make_existing_returns_same_value);
  run("make_array_append_rules", test_make_array_append_rules);
  run("make_errors", test_make_errors);
  run("remove_object_member", test_remove_object_member);
  run("remove_array_element_shifts", test_remove_array_element_shifts);
  run("remove_false_cases", test_remove_false_cases);
  run("remove_root_throws_logic_error", test_remove_root_throws_logic_error);
  run("find_on_scalar_root", test_find_on_scalar_root);
  std::fflush(stdout);
  return failures == 0 ? 0 : 1;
}
