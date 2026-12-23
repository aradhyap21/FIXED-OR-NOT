#include <stdio.h>
#include <stdlib.h>

int prices[8] = {5, 10, 15, 20, 25, 30, 35, 40};

int main(void) {
    char text[16] = "";
    fgets(text, sizeof text, stdin);
    int item = atoi(text);

    if (item >= 8) {
        puts("no such item");
        return 0;
    }
    printf("price %d\n", prices[item]);
}
