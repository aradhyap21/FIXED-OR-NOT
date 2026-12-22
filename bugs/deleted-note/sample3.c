#include "input.h"

/* Commands: A<char> adds and selects a note, D deletes it, P prints it. */
static void notes(const unsigned char *in, size_t n) {
    char *selected = NULL;
    int deleted = 0;
    for (size_t i = 0; i < n; i++) {
        if (in[i] == 'A' && i + 1 < n) {
            free(selected);
            selected = malloc(2);
            selected[0] = (char)in[++i];
            selected[1] = 0;
        } else if (in[i] == 'D') {
            free(selected);
            deleted = 1;
        } else if (in[i] == 'P') {
            puts(selected && !deleted ? selected : "nothing selected");
        }
    }
    if (!deleted) free(selected);
}

int main(void) {
    size_t n;
    unsigned char *in = read_input(&n);
    notes(in, n);
    free(in);
    return 0;
}
