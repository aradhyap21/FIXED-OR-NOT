#include "input.h"

static int hex(unsigned char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return 0;
}
/* Decodes web-style text, where %41 means A. */
static void decode(const unsigned char *in, size_t n) {
    for (size_t i = 0; i < n; i++) {
        if (in[i] == '%' && i + 1 < n) {
            putchar(hex(in[i + 1]) * 16 + hex(in[i + 2]));
            i += 2;
        } else {
            putchar(in[i]);
        }
    }
    putchar('\n');
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    decode(in, n);
    free(in);
    return 0;
}
