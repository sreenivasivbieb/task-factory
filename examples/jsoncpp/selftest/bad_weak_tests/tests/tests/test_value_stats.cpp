// Weak hidden test: only checks that computeStats exists.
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

static void test_exists() {
  const Json::ValueStats s = Json::computeStats(Json::Value());
  (void)s;
  CHECK(true);
}

int main() {
  int failed = 0;
  for (auto t : {T{"test_exists", test_exists}}) {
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
