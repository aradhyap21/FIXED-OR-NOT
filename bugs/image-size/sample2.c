#include "input.h"

/* Input: width byte, height byte, then one fill byte. Four bytes per pixel. */
static void load_image(const unsigned char *in, size_t n) {
    if (n < 3) {
        puts("error: no image");
        return;
    }
    size_t w = in[0], h = in[1];
    uint16_t size = (uint16_t)(w * h * 4);
    if (size < w * h) {
        puts("error: image too large");
        return;
    }
    unsigned char *px = malloc(size ? size : 1);
    unsigned long sum = 0;
    for (size_t i = 0; i < w * h * 4; i++) px[i] = in[2];
    for (size_t i = 0; i < w * h * 4; i++) sum += px[i];
    printf("%zux%zu sum %lu\n", w, h, sum);
    free(px);
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    load_image(in, n);
    free(in);
    return 0;
}
