// Subconjunto didactico de C++; nao e compilacao nativa.
int add(int a, int b) {
    return a + b;
}

void on_start() {
    for (int n : {1, 2, 3}) {
        printf("add(n, 1)", add(n, 1));
    }
}
