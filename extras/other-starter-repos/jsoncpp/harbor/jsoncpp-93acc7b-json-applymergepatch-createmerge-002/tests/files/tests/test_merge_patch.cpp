// Hidden tests for Json::applyMergePatch / Json::createMergePatch (RFC 7386).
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

static Json::Value applied(const std::string& target, const std::string& patch) {
  Json::Value t = J(target);
  Json::applyMergePatch(t, J(patch));
  return t;
}

static void roundtrip(const Json::Value& source, const Json::Value& target) {
  const Json::Value patch = Json::createMergePatch(source, target);
  Json::Value copy = source;
  Json::applyMergePatch(copy, patch);
  if (!(copy == target))
    throw std::runtime_error("roundtrip failed for target " + target.toStyledString());
}

// RFC 7386 Appendix A, cases 1-7
static void test_rfc_member_cases() {
  CHECK_EQ(applied(R"({"a":"b"})", R"({"a":"c"})"), J(R"({"a":"c"})"));
  CHECK_EQ(applied(R"({"a":"b"})", R"({"b":"c"})"), J(R"({"a":"b","b":"c"})"));
  CHECK_EQ(applied(R"({"a":"b"})", R"({"a":null})"), J(R"({})"));
  CHECK_EQ(applied(R"({"a":"b","b":"c"})", R"({"a":null})"), J(R"({"b":"c"})"));
  CHECK_EQ(applied(R"({"a":["b"]})", R"({"a":"c"})"), J(R"({"a":"c"})"));
  CHECK_EQ(applied(R"({"a":"c"})", R"({"a":["b"]})"), J(R"({"a":["b"]})"));
  CHECK_EQ(applied(R"({"a":{"b":"c"}})", R"({"a":{"b":"d","c":null}})"), J(R"({"a":{"b":"d"}})"));
}

// RFC 7386 Appendix A, cases 8-15
static void test_rfc_replacement_cases() {
  CHECK_EQ(applied(R"({"a":[{"b":"c"}]})", R"({"a":[1]})"), J(R"({"a":[1]})"));
  CHECK_EQ(applied(R"(["a","b"])", R"(["c","d"])"), J(R"(["c","d"])"));
  CHECK_EQ(applied(R"({"a":"b"})", R"(["c"])"), J(R"(["c"])"));
  CHECK_EQ(applied(R"({"a":"foo"})", "null"), Json::Value());
  CHECK_EQ(applied(R"({"a":"foo"})", R"("bar")"), Json::Value("bar"));
  CHECK_EQ(applied(R"({"e":null})", R"({"a":1})"), J(R"({"e":null,"a":1})"));
  CHECK_EQ(applied(R"([1,2])", R"({"a":"b","c":null})"), J(R"({"a":"b"})"));
  CHECK_EQ(applied(R"({})", R"({"a":{"bb":{"ccc":null}}})"), J(R"({"a":{"bb":{}}})"));
}

static void test_apply_to_null_and_scalar_targets() {
  Json::Value t;
  Json::applyMergePatch(t, J(R"({"x":1,"y":null})"));
  CHECK_EQ(t, J(R"({"x":1})"));
  Json::Value s(42);
  Json::applyMergePatch(s, J(R"({"k":"v"})"));
  CHECK_EQ(s, J(R"({"k":"v"})"));
  Json::Value n(7);
  Json::applyMergePatch(n, Json::Value(8));
  CHECK_EQ(n.asInt(), 8);
}

static void test_apply_empty_patch_keeps_target() {
  CHECK_EQ(applied(R"({"a":1,"b":{"c":2}})", "{}"), J(R"({"a":1,"b":{"c":2}})"));
  CHECK_EQ(applied("[1,2,3]", "{}"), J("{}"));
}

static void test_apply_deep_nested_merge() {
  const Json::Value out = applied(R"({"a":{"b":{"c":1,"d":2},"e":3},"f":4})",
                                  R"({"a":{"b":{"c":10,"d":null,"z":[1]},"e":null}})");
  CHECK_EQ(out, J(R"({"a":{"b":{"c":10,"z":[1]}},"f":4})"));
}

static void test_apply_remove_missing_is_noop() {
  CHECK_EQ(applied(R"({"a":1})", R"({"zz":null})"), J(R"({"a":1})"));
}

static void test_apply_nested_array_patch_keeps_nulls() {
  CHECK_EQ(applied(R"({"a":1})", R"({"list":[null,{"k":null}]})"), J(R"({"a":1,"list":[null,{"k":null}]})"));
}

static void test_has_null_member() {
  CHECK(!Json::mergePatchHasNullMember(Json::Value()));
  CHECK(!Json::mergePatchHasNullMember(Json::Value(3)));
  CHECK(!Json::mergePatchHasNullMember(J(R"({"a":1,"b":{"c":"x"}})")));
  CHECK(Json::mergePatchHasNullMember(J(R"({"a":null})")));
  CHECK(Json::mergePatchHasNullMember(J(R"({"a":1,"b":{"c":{"d":null}}})")));
  CHECK(!Json::mergePatchHasNullMember(J(R"({"a":[null,{"b":null}]})")));
  CHECK(!Json::mergePatchHasNullMember(J(R"([{"a":null}])")));
}

static void test_create_identical_is_empty() {
  const Json::Value doc = J(R"({"a":1,"b":{"c":[1,2]},"d":"x"})");
  CHECK_EQ(Json::createMergePatch(doc, doc), J("{}"));
  CHECK_EQ(Json::createMergePatch(J("{}"), J("{}")), J("{}"));
}

static void test_create_add_change_remove() {
  const Json::Value src = J(R"({"keep":1,"change":2,"drop":3})");
  const Json::Value dst = J(R"({"keep":1,"change":20,"add":[4]})");
  CHECK_EQ(Json::createMergePatch(src, dst), J(R"({"change":20,"drop":null,"add":[4]})"));
  roundtrip(src, dst);
}

static void test_create_nested_minimal() {
  const Json::Value src = J(R"({"a":{"b":{"c":1,"d":2},"e":3},"f":4})");
  const Json::Value dst = J(R"({"a":{"b":{"c":1,"d":5},"e":3},"f":4})");
  CHECK_EQ(Json::createMergePatch(src, dst), J(R"({"a":{"b":{"d":5}}})"));
  roundtrip(src, dst);
}

static void test_create_type_change_replaces() {
  const Json::Value src = J(R"({"a":{"x":1},"b":[1],"c":"s"})");
  const Json::Value dst = J(R"({"a":[1,2],"b":{"y":2},"c":{"z":{"w":1}}})");
  CHECK_EQ(Json::createMergePatch(src, dst), dst);
  roundtrip(src, dst);
}

static void test_create_non_object_roots() {
  CHECK_EQ(Json::createMergePatch(J("[1,2]"), J("[3]")), J("[3]"));
  CHECK_EQ(Json::createMergePatch(Json::Value(5), J(R"({"a":1})")), J(R"({"a":1})"));
  CHECK_EQ(Json::createMergePatch(J(R"({"a":1})"), Json::Value("s")), Json::Value("s"));
  CHECK_EQ(Json::createMergePatch(J(R"({"a":1})"), Json::Value()), Json::Value());
  roundtrip(J(R"({"a":1})"), Json::Value());
  roundtrip(Json::Value(5), J(R"({"a":{"b":2}})"));
}

static void test_create_new_nested_object_member() {
  const Json::Value src = J(R"({"a":1})");
  const Json::Value dst = J(R"({"a":1,"n":{"m":{"k":true}}})");
  CHECK_EQ(Json::createMergePatch(src, dst), J(R"({"n":{"m":{"k":true}}})"));
  roundtrip(src, dst);
}

static void test_create_keeps_existing_null() {
  const Json::Value src = J(R"({"a":null,"b":1})");
  const Json::Value dst = J(R"({"a":null,"b":2})");
  CHECK_EQ(Json::createMergePatch(src, dst), J(R"({"b":2})"));
}

static void test_create_null_member_errors() {
  CHECK_THROWS(Json::LogicError, Json::createMergePatch(J(R"({"a":1})"), J(R"({"a":null})")));
  CHECK_THROWS(Json::LogicError, Json::createMergePatch(J(R"({})"), J(R"({"a":null})")));
  CHECK_THROWS(Json::LogicError, Json::createMergePatch(J(R"({"a":1})"), J(R"({"a":{"b":null}})")));
  CHECK_THROWS(Json::LogicError, Json::createMergePatch(Json::Value(1), J(R"({"a":null})")));
  CHECK_THROWS(Json::LogicError, Json::createMergePatch(J("[]"), J(R"({"a":{"b":null}})")));
}

static void test_create_nested_null_via_recursion_errors() {
  CHECK_THROWS(Json::LogicError,
               Json::createMergePatch(J(R"({"a":{"b":1}})"), J(R"({"a":{"b":null}})")));
}

static void test_create_arrays_with_nulls_are_fine() {
  const Json::Value src = J(R"({"a":[1]})");
  const Json::Value dst = J(R"({"a":[null,{"k":null}]})");
  CHECK_EQ(Json::createMergePatch(src, dst), dst);
  roundtrip(src, dst);
}

static void test_roundtrip_many() {
  const char* docs[] = {
      R"({"title":"Goodbye!","author":{"givenName":"John","familyName":"Doe"},"tags":["example","sample"],"content":"This will be unchanged"})",
      R"({"title":"Hello!","author":{"givenName":"John"},"tags":["example"],"content":"This will be unchanged","phoneNumber":"+01-123-456-7890"})",
      R"({"x":{"y":{"z":[1,2,{"q":3}]}},"w":false})",
      R"({"x":{"y":{}},"w":0})",
      R"({})",
  };
  for (const char* a : docs)
    for (const char* b : docs)
      roundtrip(J(a), J(b));
}

static void test_rfc_example_document() {
  const Json::Value src = J(R"({"title":"Goodbye!","author":{"givenName":"John","familyName":"Doe"},"tags":["example","sample"],"content":"This will be unchanged"})");
  const Json::Value patch = J(R"({"title":"Hello!","phoneNumber":"+01-234-567-8910","author":{"familyName":null},"tags":["example"]})");
  Json::Value doc = src;
  Json::applyMergePatch(doc, patch);
  CHECK_EQ(doc, J(R"({"title":"Hello!","author":{"givenName":"John"},"tags":["example"],"content":"This will be unchanged","phoneNumber":"+01-234-567-8910"})"));
  CHECK_EQ(Json::createMergePatch(src, doc), patch);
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
  run("rfc_member_cases", test_rfc_member_cases);
  run("rfc_replacement_cases", test_rfc_replacement_cases);
  run("apply_to_null_and_scalar_targets", test_apply_to_null_and_scalar_targets);
  run("apply_empty_patch_keeps_target", test_apply_empty_patch_keeps_target);
  run("apply_deep_nested_merge", test_apply_deep_nested_merge);
  run("apply_remove_missing_is_noop", test_apply_remove_missing_is_noop);
  run("apply_nested_array_patch_keeps_nulls", test_apply_nested_array_patch_keeps_nulls);
  run("has_null_member", test_has_null_member);
  run("create_identical_is_empty", test_create_identical_is_empty);
  run("create_add_change_remove", test_create_add_change_remove);
  run("create_nested_minimal", test_create_nested_minimal);
  run("create_type_change_replaces", test_create_type_change_replaces);
  run("create_non_object_roots", test_create_non_object_roots);
  run("create_new_nested_object_member", test_create_new_nested_object_member);
  run("create_keeps_existing_null", test_create_keeps_existing_null);
  run("create_null_member_errors", test_create_null_member_errors);
  run("create_nested_null_via_recursion_errors", test_create_nested_null_via_recursion_errors);
  run("create_arrays_with_nulls_are_fine", test_create_arrays_with_nulls_are_fine);
  run("roundtrip_many", test_roundtrip_many);
  run("rfc_example_document", test_rfc_example_document);
  std::fflush(stdout);
  return failures == 0 ? 0 : 1;
}
