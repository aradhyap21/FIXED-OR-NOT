#include "input.h"

/* Greets the name on the first line of input. */
static void greet(const unsigned char *in, size_t n) {
    char name[16];
    size_t i;
    for (i = 0; i < n && in[i] != '\n' && i < sizeof name - 1; i++) name[i] = (char)in[i];
    name[i] = 0;
    printf("Hello, %s\n", name);
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    greet(in, n);
    free(in);
    return 0;
}
