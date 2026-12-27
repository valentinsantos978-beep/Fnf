# EasyScript: the same ideas with short English keywords.
# Use four spaces for each indentation level.

function add(a, b):
    return a + b

on start:
    set score = 0
    say "Score: " + str(score)
    say add(2, 3)

    for n in [1, 2, 3]:
        score = score + n
        say n

    while score < 10:
        say score
        score = score + 1
        wait 0.5

on key "space":
    say "You pressed space!"
