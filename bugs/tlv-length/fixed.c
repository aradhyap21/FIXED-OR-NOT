#include "input.h"

/* Records are: type byte, length byte, then the data. Prints every text record. */
static void print_text(const unsigned char *buf, size_t n) {
    size_t i = 0;
    while (i + 2 <= n) {
        unsigned char type = buf[i];
        size_t len = buf[i + 1];
        i += 2;
        if (len > n - i) {
            puts("error: truncated record");
            return;
        }
        if (type == 'T') {
            for (size_t k = 0; k < len; k++) putchar(buf[i + k]);
            putchar('\n');
        }
        i += len;
    }
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    print_text(in, n);
    free(in);
    return 0;
}
