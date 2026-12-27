-- Subconjunto didactico de Lua; nao e um runtime Lua completo.
function add(a, b)
    return a + b
end

function on_start()
    local total = 0
    for i = 1, 3 do
        total = total + i
    end
    if total == 6 then
        print("Lua didatico: loops e funcoes funcionando")
    else
        print("valor inesperado")
    end
    for n in ipairs({4, 5}) do
        print(add(n, 1))
    end
end
