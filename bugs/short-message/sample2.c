#include "input.h"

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
    if (body < 0) {
        puts("error: bad length");
        return;
    }
    for (size_t i = 0; i < body; i++) putchar(in[HEADER + i]);
    putchar('\n');
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    print_body(in, n);
    free(in);
    return 0;
}
