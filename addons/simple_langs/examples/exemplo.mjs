// MiniJavaScript: subconjunto didactico com chaves e ponto e virgula.

function dobro(valor) {
    return valor * 2;
}

on_start() {
    const nome = "Ada";
    console.log("Ola, " + nome);
    console.log(dobro(21));

    for (const i of [1, 2, 3]) {
        console.log(i);
    }

    let vida = 3;
    while (vida > 0) {
        console.log(vida);
        vida--;
        wait(0.1);
    }
}

on_key("space") {
    console.log("Voce apertou espaco!");
}
