#include "input.h"

static const int prices[8] = {5, 10, 15, 20, 25, 30, 35, 40};
/* Prints the price at the position given as text. */
static void lookup(const unsigned char *in, size_t n) {
    char text[16] = {0};
    memcpy(text, in, n < 15 ? n : 15);
    int i = (int)strtol(text, NULL, 10);
    i = abs(i);
    if (i >= 8) {
        puts("error: no such item");
        return;
    }
    printf("price %d\n", prices[i]);
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    lookup(in, n);
    free(in);
    return 0;
}
