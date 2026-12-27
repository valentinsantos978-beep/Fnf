/* Subconjunto didactico de C; nao e compilacao nativa. */
int add(int a, int b) {
    return a + b;
}

void on_start() {
    int total = 0;
    for (int i = 0; i < 4; i++) {
        total += i;
    }
    if (total == 6) {
        puts("C didatico: loops e funcoes funcionando");
    } else {
        printf("valor inesperado", total);
    }
    printf("add(total, 1)", add(total, 1));
}
