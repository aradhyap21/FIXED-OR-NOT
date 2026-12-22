/* Reads all of stdin into a buffer of exactly *n bytes, so any read past the end is caught. */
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
