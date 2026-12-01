// Tests of existing Json::Value behaviour only.
#include <json/json.h>

#include <cstdio>
#include <stdexcept>
#include <string>

#define CHECK(cond)                                                            \
  do {                                                                         \
    if (!(cond))                                                               \
      throw std::runtime_error(std::string("CHECK failed: ") + #cond);         \
  } while (0)

struct T { const char* name; void (*fn)(); };

static void test_array_size() {
  Json::Value v(Json::arrayValue);
  v.append(1);
  v.append(2);
  CHECK(v.size() == 2u);
}

static void test_object_member() {
  Json::Value v;
  v["a"] = 1;
  CHECK(v.isMember("a"));
}

int main() {
  int failed = 0;
  for (auto t : {T{"test_array_size", test_array_size}, T{"test_object_member", test_object_member}}) {
    try {
      t.fn();
      std::printf("[PASS] %s\n", t.name);
    } catch (const std::exception& e) {
      std::printf("[FAIL] %s: %s\n", t.name, e.what());
      ++failed;
    }
  }
  return failed ? 1 : 0;
}
