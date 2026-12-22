#include "input.h"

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
            p->header_len = 0;
            break;
        case 'T':
            puts("tunnelled");
            p->header = NO_HEADER;
            p->header_len = 0;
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

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    run(in, n);
    free(in);
    return 0;
}
