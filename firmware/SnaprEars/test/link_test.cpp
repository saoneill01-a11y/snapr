// Mac test for the link lines:  c++ -std=c++17 -O1 -I.. link_test.cpp ../link.cpp -o /tmp/link_test && /tmp/link_test
// Every kind of line is written, sent through the reader a character at a time and read back; then damaged lines,
// lines cut in two, rubbish between lines and a line that is too long must all be thrown away without upsetting
// the lines after them.
#include "link.h"
#include <cstdio>
#include <cstring>
#include <string>
using namespace snaprlink;

static int problems = 0;
#define CHECK(c, ...) do { if (!(c)) { problems++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static int feedAll(Reader &r, const std::string &s, std::string *last = nullptr) {
  int lines = 0;
  for (char c : s) if (r.feed(c)) { lines++; if (last) *last = r.line(); }
  return lines;
}

int main() {
  char b[300];
  Reader r;
  std::string got;

  Hit h = {123456, -231, 4075, 0x0F, 73, 1, -152, 34, 12, {0, 5310, -1, 12999}, 260, 1, 86399, 999999, 5};
  CHECK(write(b, sizeof b, h) > 0, "hit doesn't fit");
  CHECK(feedAll(r, b, &got) == 1, "hit line not read: %s", b);
  Hit h2 = {};
  CHECK(read(got.c_str(), h2) && !memcmp(&h, &h2, sizeof h), "hit came back different: %s", got.c_str());
  printf("hit:     %s", b);

  Status s = {{0, 3, 0}, 7, -152, 34, 12, -5, 0x05, 1000000, 999999, 65535, 1, 1, 0xBEEF};
  write(b, sizeof b, s);
  CHECK(feedAll(r, b, &got) == 1, "status line not read");
  Status s2 = {};
  CHECK(read(got.c_str(), s2) && !memcmp(&s, &s2, sizeof s), "status came back different: %s", got.c_str());
  printf("status:  %s", b);

  Config c = {610, 914, -55, 3059, -9, 4, 1, {{-305, 457}, {305, 457}, {-305, -457}, {305, -457}}};
  write(b, sizeof b, c);
  CHECK(feedAll(r, b, &got) == 1, "config line not read");
  Config c2 = {};
  CHECK(read(got.c_str(), c2) && !memcmp(&c, &c2, sizeof c), "config came back different: %s", got.c_str());
  CHECK(configSum(c) == configSum(c2) && configSum(c) != 0, "config sums differ");
  c2.tempTenthC++;
  CHECK(configSum(c) != configSum(c2), "a changed setting gives the same sum");
  printf("config:  %s", b);

  Gps g = {1, 86399, 14};
  write(b, sizeof b, g);
  CHECK(feedAll(r, b, &got) == 1, "gps line not read");
  Gps g2 = {};
  CHECK(read(got.c_str(), g2) && !memcmp(&g, &g2, sizeof g), "gps came back different");
  printf("gps:     %s", b);

  Command x = {'T', 51, -76};
  write(b, sizeof b, x);
  CHECK(feedAll(r, b, &got) == 1, "command line not read");
  Command x2 = {};
  CHECK(read(got.c_str(), x2) && x2.what == 'T' && x2.a == 51 && x2.b == -76, "command came back different");
  printf("command: %s", b);

  Reply y = {'Z', 1};
  write(b, sizeof b, y);
  CHECK(feedAll(r, b, &got) == 1, "reply line not read");
  Reply y2 = {};
  CHECK(read(got.c_str(), y2) && y2.what == 'Z' && y2.ok == 1, "reply came back different");

  // the wrong kind of line is refused by each reader
  write(b, sizeof b, g);
  feedAll(r, b, &got);
  CHECK(!read(got.c_str(), h2) && !read(got.c_str(), s2) && !read(got.c_str(), c2), "a gps line was read as another kind");

  // damage: one character changed, in every place
  write(b, sizeof b, h);
  std::string good = b;
  int slipped = 0;
  for (size_t i = 1; i + 1 < good.size(); i++) {
    std::string bad = good;
    bad[i] = bad[i] == '7' ? '8' : '7';
    Reader q;
    if (feedAll(q, bad, &got) == 1 && got != std::string(good).substr(1, good.size() - 5)) slipped++;
  }
  CHECK(slipped == 0, "%d damaged lines were taken as good", slipped);

  // a line cut off, rubbish, then a good line: only the good one comes through
  Reader q;
  std::string mess = good.substr(0, 30) + "\x01\xff garbage $" + good.substr(0, 12) + "\n" + good + "junk\n" + good;
  CHECK(feedAll(q, mess) == 2, "after rubbish: %d good lines, expected 2", feedAll(q, mess));
  // far too long a line doesn't break the next one
  Reader q2;
  std::string longLine = "$H," + std::string(600, '1') + "\n" + good;
  CHECK(feedAll(q2, longLine) == 1 && q2.bad >= 1, "a line that is too long upset the reader");
  // a missing field is refused
  CHECK(!read("G,1,86399", g2), "a gps line with a field missing was read");
  CHECK(!read("G,1,86399,14,7", g2), "a gps line with a field too many was read");

  printf(problems ? "\n%d PROBLEMS\n" : "\nALL GOOD\n", problems);
  return problems ? 1 : 0;
}
