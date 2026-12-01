// Hidden tests for Json::parseJsonLines / Json::writeJsonLines.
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

static Json::Value J(const std::string& text) {
  Json::CharReaderBuilder builder;
  Json::Value out;
  std::string errs;
  std::unique_ptr<Json::CharReader> reader(builder.newCharReader());
  if (!reader->parse(text.data(), text.data() + text.size(), &out, &errs))
    throw std::runtime_error("bad test JSON: " + errs + " in " + text);
  return out;
}

static bool startsWith(const std::string& s, const std::string& prefix) {
  return s.compare(0, prefix.size(), prefix) == 0;
}

static void test_is_blank_line() {
  CHECK(Json::isBlankJsonLine(""));
  CHECK(Json::isBlankJsonLine("   "));
  CHECK(Json::isBlankJsonLine("\t \t"));
  CHECK(!Json::isBlankJsonLine("1"));
  CHECK(!Json::isBlankJsonLine("  x  "));
  CHECK(!Json::isBlankJsonLine("\r"));
  CHECK(!Json::isBlankJsonLine(" \n"));
}

static void test_parse_basic_lines() {
  std::vector<Json::Value> out;
  std::string errs = "untouched";
  CHECK(Json::parseJsonLines("{\"a\":1}\n[1,2]\n\"s\"\n42\ntrue\nnull\n", out, &errs));
  CHECK_EQ(out.size(), 6u);
  CHECK_EQ(out[0], J(R"({"a":1})"));
  CHECK_EQ(out[1], J("[1,2]"));
  CHECK_EQ(out[2].asString(), std::string("s"));
  CHECK_EQ(out[3].asInt(), 42);
  CHECK(out[4].asBool());
  CHECK(out[5].isNull());
  CHECK_EQ(errs, std::string(""));
}

static void test_last_line_without_newline() {
  std::vector<Json::Value> a;
  std::vector<Json::Value> b;
  CHECK(Json::parseJsonLines("1\n2\n3", a));
  CHECK(Json::parseJsonLines("1\n2\n3\n", b));
  CHECK_EQ(a.size(), 3u);
  CHECK(a == b);
  CHECK_EQ(a[2].asInt(), 3);
}

static void test_blank_lines_skipped() {
  std::vector<Json::Value> out;
  CHECK(Json::parseJsonLines("\n\n  \n1\n\t\n \t \n2\n\n", out));
  CHECK_EQ(out.size(), 2u);
  CHECK_EQ(out[0].asInt(), 1);
  CHECK_EQ(out[1].asInt(), 2);
}

static void test_crlf_line_endings() {
  std::vector<Json::Value> out;
  CHECK(Json::parseJsonLines("{\"k\":\"v\"}\r\n[true]\r\n\r\n7\r\n", out));
  CHECK_EQ(out.size(), 3u);
  CHECK_EQ(out[0]["k"].asString(), std::string("v"));
  CHECK_EQ(out[1], J("[true]"));
  CHECK_EQ(out[2].asInt(), 7);
}

static void test_empty_and_blank_only_text() {
  std::vector<Json::Value> out;
  out.push_back(Json::Value(1));
  CHECK(Json::parseJsonLines("", out));
  CHECK(out.empty());
  CHECK(Json::parseJsonLines("\n \n\t\n", out));
  CHECK(out.empty());
}

static void test_out_is_cleared_first() {
  std::vector<Json::Value> out{Json::Value("old"), Json::Value(2)};
  CHECK(Json::parseJsonLines("5\n", out));
  CHECK_EQ(out.size(), 1u);
  CHECK_EQ(out[0].asInt(), 5);
}

static void test_error_line_number_first_line() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("{bad\n1\n", out, &errs));
  CHECK(startsWith(errs, "line 1: "));
  CHECK(errs.size() > std::string("line 1: ").size());
  CHECK(out.empty());
}

static void test_error_line_number_counts_blank_lines() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("1\n\n   \n2\n[oops\n3\n", out, &errs));
  CHECK(startsWith(errs, "line 5: "));
  CHECK_EQ(out.size(), 2u);
  CHECK_EQ(out[0].asInt(), 1);
  CHECK_EQ(out[1].asInt(), 2);
}

static void test_error_line_number_with_crlf() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("1\r\n2\r\nnope\r\n", out, &errs));
  CHECK(startsWith(errs, "line 3: "));
  CHECK_EQ(out.size(), 2u);
}

static void test_error_on_last_line_without_newline() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("1\n2\n{", out, &errs));
  CHECK(startsWith(errs, "line 3: "));
  CHECK_EQ(out.size(), 2u);
}

static void test_double_digit_line_numbers() {
  std::string text;
  for (int i = 0; i < 11; ++i)
    text += std::to_string(i) + "\n";
  text += "]\n";
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines(text, out, &errs));
  CHECK(startsWith(errs, "line 12: "));
  CHECK_EQ(out.size(), 11u);
  CHECK_EQ(out[10].asInt(), 10);
}

static void test_extra_value_on_line_is_error() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("1 2\n", out, &errs));
  CHECK(startsWith(errs, "line 1: "));
  CHECK(!Json::parseJsonLines("{\"a\":1}{\"b\":2}\n", out, &errs));
  CHECK(!Json::parseJsonLines("[1] [2]", out));
}

static void test_comments_are_errors() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("1 // note\n", out, &errs));
  CHECK(startsWith(errs, "line 1: "));
  CHECK(!Json::parseJsonLines("2\n/* c */ 3\n", out, &errs));
  CHECK(startsWith(errs, "line 2: "));
  CHECK_EQ(out.size(), 1u);
}

static void test_value_split_across_lines_is_error() {
  std::vector<Json::Value> out;
  std::string errs;
  CHECK(!Json::parseJsonLines("{\n\"a\": 1\n}\n", out, &errs));
  CHECK(startsWith(errs, "line 1: "));
}

static void test_null_errs_pointer_is_allowed() {
  std::vector<Json::Value> out;
  CHECK(!Json::parseJsonLines("x\n", out, nullptr));
  CHECK(!Json::parseJsonLines("x\n", out));
  CHECK(Json::parseJsonLines("1\n", out, nullptr));
  CHECK_EQ(out.size(), 1u);
}

static void test_errs_cleared_on_success() {
  std::vector<Json::Value> out;
  std::string errs = "previous error";
  CHECK(Json::parseJsonLines("1\n2\n", out, &errs));
  CHECK(errs.empty());
}

static void test_write_compact_format() {
  std::vector<Json::Value> values{J(R"({"a":1,"b":[true,null]})"), J("[1,2]"), Json::Value("s"),
                                  Json::Value(3), Json::Value()};
  CHECK_EQ(Json::writeJsonLines(values), std::string("{\"a\":1,\"b\":[true,null]}\n[1,2]\n\"s\"\n3\nnull\n"));
}

static void test_write_empty_vector() {
  CHECK_EQ(Json::writeJsonLines({}), std::string(""));
}

static void test_write_escapes_newlines_and_drops_comments() {
  Json::Value commented(5);
  commented.setComment(std::string("// hello"), Json::commentBefore);
  std::vector<Json::Value> values{Json::Value("two\nlines"), commented};
  const std::string text = Json::writeJsonLines(values);
  CHECK_EQ(text, std::string("\"two\\nlines\"\n5\n"));
}

static void test_roundtrip() {
  std::vector<Json::Value> values{J(R"({"k":{"n":[1,{"x":"y"}]},"z":-2.5})"), Json::Value("a\tb\nc"),
                                  J("[]"), J("{}"), Json::Value(false)};
  std::vector<Json::Value> back;
  std::string errs;
  CHECK(Json::parseJsonLines(Json::writeJsonLines(values), back, &errs));
  CHECK(back == values);
  CHECK(errs.empty());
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
  run("is_blank_line", test_is_blank_line);
  run("parse_basic_lines", test_parse_basic_lines);
  run("last_line_without_newline", test_last_line_without_newline);
  run("blank_lines_skipped", test_blank_lines_skipped);
  run("crlf_line_endings", test_crlf_line_endings);
  run("empty_and_blank_only_text", test_empty_and_blank_only_text);
  run("out_is_cleared_first", test_out_is_cleared_first);
  run("error_line_number_first_line", test_error_line_number_first_line);
  run("error_line_number_counts_blank_lines", test_error_line_number_counts_blank_lines);
  run("error_line_number_with_crlf", test_error_line_number_with_crlf);
  run("error_on_last_line_without_newline", test_error_on_last_line_without_newline);
  run("double_digit_line_numbers", test_double_digit_line_numbers);
  run("extra_value_on_line_is_error", test_extra_value_on_line_is_error);
  run("comments_are_errors", test_comments_are_errors);
  run("value_split_across_lines_is_error", test_value_split_across_lines_is_error);
  run("null_errs_pointer_is_allowed", test_null_errs_pointer_is_allowed);
  run("errs_cleared_on_success", test_errs_cleared_on_success);
  run("write_compact_format", test_write_compact_format);
  run("write_empty_vector", test_write_empty_vector);
  run("write_escapes_newlines_and_drops_comments", test_write_escapes_newlines_and_drops_comments);
  run("roundtrip", test_roundtrip);
  std::fflush(stdout);
  return failures == 0 ? 0 : 1;
}
