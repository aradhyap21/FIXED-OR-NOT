"""Writes the bugs/ folder. Edit here, then run: python scripts/make_bugs.py"""
import json, shutil
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "bugs"
INPUT_H = '''/* Reads all of stdin into a buffer of exactly *n bytes, so any read past the end is caught. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static inline unsigned char *read_input(size_t *n) {
    static unsigned char tmp[4096];
    *n = fread(tmp, 1, sizeof tmp, stdin);
    unsigned char *buf = malloc(*n ? *n : 1);
    memcpy(buf, tmp, *n);
    return buf;
}
'''
MAIN = '''
int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    %s(in, n);
    free(in);
    return 0;
}
'''
B = []
# Everyday words for the web app: a short name, what the program does, and what went wrong.
PLAIN = {
    "tlv-length": ("Message reader", "This program reads short messages. Each message says how long it is.", "If a message lied about its length, the program crashed."),
    "name-copy": ("Greeter", "This program says hello to you by name.", "A very long name made it crash."),
    "image-size": ("Picture opener", "This program opens pictures.", "A very big picture made it crash."),
    "stale-header": ("Parcel labels", "This program adds, removes and stamps labels on a parcel.", "Stamping a label after removing it made the program crash."),
    "deleted-note": ("Notes", "This program lets you add, delete and read a note.", "Reading a note after deleting it made the program crash."),
    "negative-index": ("Price list", "This program tells you the price of item number 0 to 7.", "Asking for item number -20 made it crash."),
    "short-message": ("Message printer", "This program prints the text inside a message.", "A message that was too short made it crash."),
    "percent-code": ("Link decoder", "This program turns web link codes back into normal text, like %41 into A.", "A % sign at the very end made it crash."),
}


def bug(id, title, kind, summary, fn, code, fix, crash, tests, near, samples):
    B.append(dict(id=id, title=title, kind=kind, summary=summary, fn=fn, code='#include "input.h"\n' + code + MAIN % fn,
                  fix=fix, crash=crash, tests=tests, near=near, samples=samples))


bug("tlv-length", "Record reader trusts the length byte", "Read past the end",
    "Each record says how long it is. The reader believes it, even when the record claims more bytes than the input holds.",
    "print_text", '''
/* Records are: type byte, length byte, then the data. Prints every text record. */
static void print_text(const unsigned char *buf, size_t n) {
    size_t i = 0;
    while (i + 2 <= n) {
        unsigned char type = buf[i];
        size_t len = buf[i + 1];
        i += 2;
        if (type == 'T') {
            for (size_t k = 0; k < len; k++) putchar(buf[i + k]);
            putchar('\\n');
        }
        i += len;
    }
}
''', [["        i += 2;\n", '        i += 2;\n        if (len > n - i) {\n            puts("error: truncated record");\n            return;\n        }\n']],
    "T\x20hello", [["T\x05hello", "hello\n"], ["X\x02..T\x03abc", "abc\n"], ["", ""]], ["T\x06hello", "T\xffhi", "T\x02okT\x09no", "T\x01"],
    [["real", "It refuses any message that claims to be longer than it really is", [["        i += 2;\n", '        i += 2;\n        if (len > n - i) {\n            puts("error: truncated record");\n            return;\n        }\n']]],
     ["unsure", "It prints whatever is left of a bad message, while the correct fix refuses it", [["        i += 2;\n", "        i += 2;\n        if (len > n - i) len = n - i;\n"]]],
     ["fake", "It only blocks the one wrong length that was reported", [["        i += 2;\n", '        i += 2;\n        if (len == 32) {\n            puts("error: truncated record");\n            return;\n        }\n']]]])

bug("name-copy", "Long names overflow a small buffer", "Write past the end",
    "The loop that copies a name stops one step too late, so a long name writes beyond the 16-byte buffer.",
    "greet", '''
/* Greets the name on the first line of input. */
static void greet(const unsigned char *in, size_t n) {
    char name[16];
    size_t i;
    for (i = 0; i < n && in[i] != '\\n' && i <= sizeof name; i++) name[i] = (char)in[i];
    name[i] = 0;
    printf("Hello, %s\\n", name);
}
''', [["i <= sizeof name;", "i < sizeof name - 1;"]],
    "Bartholomew Finch", [["Asha\n", "Hello, Asha\n"], ["Li", "Hello, Li\n"], ["", "Hello, \n"]],
    ["A" * 16, "A" * 24, "A" * 25, "A" * 60, "A" * 300],
    [["real", "It cuts long names so they always fit", [["i <= sizeof name;", "i + 1 < sizeof name;"]]],
     ["fake", "It makes a bit more room, so only even longer names crash it", [["char name[16];", "char name[24];"]]],
     ["broken", "It cuts the name one letter too late", [["i <= sizeof name;", "i < sizeof name;"]]]])

bug("image-size", "Image size wraps around to a small number", "Integer overflow",
    "Width times height times four is stored in 16 bits. Large images wrap to a small number, so the buffer is far too small.",
    "load_image", '''
/* Input: width byte, height byte, then one fill byte. Four bytes per pixel. */
static void load_image(const unsigned char *in, size_t n) {
    if (n < 3) {
        puts("error: no image");
        return;
    }
    size_t w = in[0], h = in[1];
    uint16_t size = (uint16_t)(w * h * 4);
    unsigned char *px = malloc(size ? size : 1);
    unsigned long sum = 0;
    for (size_t i = 0; i < w * h * 4; i++) px[i] = in[2];
    for (size_t i = 0; i < w * h * 4; i++) sum += px[i];
    printf("%zux%zu sum %lu\\n", w, h, sum);
    free(px);
}
''', [["uint16_t size = (uint16_t)(w * h * 4);", "size_t size = w * h * 4;"]],
    "\xc8\xc8A", [["\x02\x03A", "2x3 sum 1560\n"], ["\x10\x10\x01", "16x16 sum 1024\n"], ["\x01", "error: no image\n"]],
    ["\x96\xc8A", "\xff\xffA", "\x80\x80A", "\xa0\xb4A"],
    [["real", "It now counts big sizes correctly", [["uint16_t size = (uint16_t)(w * h * 4);", "size_t size = w * h * 4;"]]],
     ["fake", "It checks for big pictures but misses some sizes", [["    unsigned char *px", '    if (size < w * h) {\n        puts("error: image too large");\n        return;\n    }\n    unsigned char *px']]],
     ["broken", "It uses a word the computer doesn\u2019t know", [["uint16_t size = (uint16_t)(w * h * 4);", "u32 size = (u32)(w * h * 4);"]]]])

bug("stale-header", "Header is removed but its length stays", "Stale state",
    "Removing a header clears its position but not its length. Later code checks the length, then writes to a position that means \u201cnot set\u201d.",
    "run", '''
#define NO_HEADER 0xFFFF
struct packet {
    unsigned char data[64];
    uint16_t header;
    uint16_t header_len;
};
/* Commands: H adds a header, S strips it, T moves it into a tunnel, M marks it. */
static void run(const unsigned char *in, size_t n) {
    struct packet *p = calloc(1, sizeof *p);
    p->header = NO_HEADER;
    for (size_t i = 0; i < n; i++) {
        switch (in[i]) {
        case 'H':
            p->header = 4;
            p->header_len = 2;
            break;
        case 'S':
            p->header = NO_HEADER;
            break;
        case 'T':
            puts("tunnelled");
            p->header = NO_HEADER;
            break;
        case 'M':
            if (p->header_len) {
                p->data[p->header] = 1;
                puts("marked");
            } else {
                puts("no header");
            }
            break;
        }
    }
    free(p);
}
''', [["        case 'S':\n            p->header = NO_HEADER;\n", "        case 'S':\n            p->header = NO_HEADER;\n            p->header_len = 0;\n"],
      ['            puts("tunnelled");\n            p->header = NO_HEADER;\n', '            puts("tunnelled");\n            p->header = NO_HEADER;\n            p->header_len = 0;\n']],
    "HSM", [["HM", "marked\n"], ["M", "no header\n"], ["HTHM", "tunnelled\nmarked\n"]], ["HTM", "HSHTM", "HMTM", "HSSM"],
    [["real", "It cleans up properly everywhere a label can be removed", [["        case 'S':\n            p->header = NO_HEADER;\n", "        case 'S':\n            p->header = NO_HEADER;\n            p->header_len = 0;\n"],
      ['            puts("tunnelled");\n            p->header = NO_HEADER;\n', '            puts("tunnelled");\n            p->header = NO_HEADER;\n            p->header_len = 0;\n']]],
     ["fake", "There are two ways to remove a label, and it only fixes one", [["        case 'S':\n            p->header = NO_HEADER;\n", "        case 'S':\n            p->header = NO_HEADER;\n            p->header_len = 0;\n"]]],
     ["real", "It checks that there is a label before stamping it", [["if (p->header_len) {", "if (p->header != NO_HEADER) {"]]]])

bug("deleted-note", "Deleted note is still selected", "Use after free",
    "Deleting a note frees its memory, but the program keeps pointing at it. The next command uses memory that is gone.",
    "notes", '''
/* Commands: A<char> adds and selects a note, D deletes it, P prints it. */
static void notes(const unsigned char *in, size_t n) {
    char *selected = NULL;
    for (size_t i = 0; i < n; i++) {
        if (in[i] == 'A' && i + 1 < n) {
            free(selected);
            selected = malloc(2);
            selected[0] = (char)in[++i];
            selected[1] = 0;
        } else if (in[i] == 'D') {
            free(selected);
        } else if (in[i] == 'P') {
            puts(selected ? selected : "nothing selected");
        }
    }
    free(selected);
}
''', [["'D') {\n            free(selected);\n", "'D') {\n            free(selected);\n            selected = NULL;\n"]],
    "AxDP", [["AxP", "x\n"], ["P", "nothing selected\n"], ["AxAyP", "y\n"]], ["AxDD", "AxDAyP", "AxDDP", "AxD"],
    [["real", "It forgets a note as soon as it is deleted", [["'D') {\n            free(selected);\n", "'D') {\n            free(selected);\n            selected = NULL;\n"]]],
     ["unsure", "Deleted notes are not really deleted, so you can still read them", [["'D') {\n            free(selected);\n", "'D') {\n            /* freed later */\n"]]],
     ["fake", "Reading a deleted note is safe now, but deleting it twice still crashes", [["    char *selected = NULL;\n", "    char *selected = NULL;\n    int deleted = 0;\n"],
      ["'D') {\n            free(selected);\n", "'D') {\n            free(selected);\n            deleted = 1;\n"],
      ['            puts(selected ? selected : "nothing selected");', '            puts(selected && !deleted ? selected : "nothing selected");'],
      ["    free(selected);\n}", "    if (!deleted) free(selected);\n}"]]]])

bug("negative-index", "Negative numbers slip past the range check", "Bad index",
    "The check only looks for numbers that are too big. A negative number passes and reads memory before the table.",
    "lookup", '''
static const int prices[8] = {5, 10, 15, 20, 25, 30, 35, 40};
/* Prints the price at the position given as text. */
static void lookup(const unsigned char *in, size_t n) {
    char text[16] = {0};
    memcpy(text, in, n < 15 ? n : 15);
    int i = (int)strtol(text, NULL, 10);
    if (i >= 8) {
        puts("error: no such item");
        return;
    }
    printf("price %d\\n", prices[i]);
}
''', [["if (i >= 8) {", "if (i < 0 || i >= 8) {"]],
    "-20", [["0", "price 5\n"], ["7", "price 40\n"], ["8", "error: no such item\n"]], ["-1", "-3", "-2147483648", "-9999"],
    [["real", "It now refuses numbers below zero", [["if (i >= 8) {", "if (i < 0 || i >= 8) {"]]],
     ["fake", "It drops the minus sign, which still crashes for the lowest possible number", [["    if (i >= 8) {", "    i = abs(i);\n    if (i >= 8) {"]]],
     ["real", "It treats numbers below zero as too big, so it refuses them", [["if (i >= 8) {", "if ((unsigned)i >= 8) {"]]]])

bug("short-message", "Very short messages give a huge length", "Integer underflow",
    "The body length is the total minus an 8-byte header. If the total is under 8, the result wraps to an enormous number.",
    "print_body", '''
#define HEADER 8
/* First byte is the total length, including an 8-byte header. Prints the body. */
static void print_body(const unsigned char *in, size_t n) {
    if (n < 1) return;
    size_t total = in[0];
    if (total > n) {
        puts("error: bad length");
        return;
    }
    size_t body = total - HEADER;
    for (size_t i = 0; i < body; i++) putchar(in[HEADER + i]);
    putchar('\\n');
}
''', [["if (total > n) {", "if (total < HEADER || total > n) {"]],
    "\x03ab", [["\x0a.......hi", "hi\n"], ["\x08.......", "\n"], ["\x30short", "error: bad length\n"]], ["\x05abcd", "\x07abcdefgh", "\x01", "\x04abcdefghij"],
    [["real", "It refuses every message that is too short", [["if (total > n) {", "if (total < HEADER || total > n) {"]]],
     ["broken", "It looks for a number below zero, but this number can never be below zero", [["    for (size_t i = 0; i < body", '    if (body < 0) {\n        puts("error: bad length");\n        return;\n    }\n    for (size_t i = 0; i < body']]],
     ["fake", "It refuses only the very shortest messages", [["if (total > n) {", "if (total < 4 || total > n) {"]]]])

bug("percent-code", "Unfinished percent code at the end of input", "Read past the end",
    "A percent sign should be followed by two characters. At the very end of the input, the decoder reads them anyway.",
    "decode", '''
static int hex(unsigned char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return 0;
}
/* Decodes web-style text, where %41 means A. */
static void decode(const unsigned char *in, size_t n) {
    for (size_t i = 0; i < n; i++) {
        if (in[i] == '%') {
            putchar(hex(in[i + 1]) * 16 + hex(in[i + 2]));
            i += 2;
        } else {
            putchar(in[i]);
        }
    }
    putchar('\\n');
}
''', [["if (in[i] == '%') {", "if (in[i] == '%' && n - i > 2) {"]],
    "sale 50%", [["a%41b", "aAb\n"], ["plain", "plain\n"], ["%7e", "~\n"]], ["50%4", "%", "%%", "abc%F"],
    [["real", "It decodes only when both letters after the % are there", [["if (in[i] == '%') {", "if (in[i] == '%' && i + 2 < n) {"]]],
     ["fake", "It checks for one letter after the %, but it needs two", [["if (in[i] == '%') {", "if (in[i] == '%' && i + 1 < n) {"]]],
     ["fake", "It turns decoding off, so the crash is gone but so is the feature", [["if (in[i] == '%') {", "if (0) {"], ["static int hex", "__attribute__((unused)) static int hex"]]]])


def edit(code, edits):
    for old, new in edits:
        assert code.count(old) == 1, (code.count(old), old)
        code = code.replace(old, new)
    return code


shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir()
(OUT / "input.h").write_text(INPUT_H)
for b in B:
    d = OUT / b["id"]
    d.mkdir()
    (d / "vulnerable.c").write_text(b["code"])
    (d / "fixed.c").write_text(edit(b["code"], b["fix"]))
    meta = {k: b[k] for k in ("id", "title", "kind", "summary", "crash", "tests", "near")}
    meta["name"], meta["does"], meta["broke"] = PLAIN[b["id"]]
    (d / "bug.json").write_text(json.dumps(meta, indent=1))
    for i, (expect, note, edits) in enumerate(b["samples"], 1):
        (d / f"sample{i}.c").write_text(edit(b["code"], edits))
    (d / "samples.json").write_text(json.dumps([{"expect": e, "note": n} for e, n, _ in b["samples"]], indent=1))
print(len(B), "bugs,", sum(len(b["samples"]) for b in B), "sample patches")
